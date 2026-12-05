"""Rule matching, scoring and fallback logic for Apriori recommendations."""

from __future__ import annotations

import ast
import logging
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd

from app.config import settings

logger = logging.getLogger(__name__)


def _to_id_list(value: Any) -> list[int]:
    """Normalise an antecedent/consequent cell into a list of movie ids.

    Handles every shape the column can arrive in: frozensets straight from
    mlxtend, numpy arrays after a parquet round-trip, and strings when the
    rules came from a CSV.
    """
    if value is None:
        return []
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return [
                int(tok)
                for tok in value.replace(",", " ").split()
                if tok.strip().isdigit()
            ]
        return _to_id_list(parsed)
    if isinstance(value, np.ndarray):
        return [int(v) for v in value.tolist()]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [int(v) for v in value]
    if isinstance(value, Iterable):
        return [int(v) for v in value]
    return [int(value)]


def _to_genre_list(value: Any) -> list[str]:
    """Normalise a genres cell into a list of strings.

    parquet gives back a numpy array; a raw MovieLens CSV gives the
    pipe-separated string "Comedy|Drama".
    """
    if value is None:
        return []
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if isinstance(value, (list, tuple, set)):
        return [str(g) for g in value if g and str(g) != "(no genres listed)"]
    return [
        g for g in str(value).split("|") if g and g != "(no genres listed)"
    ]


class Recommender:
    """Holds the precomputed rules + catalog and serves recommendations."""

    def __init__(self) -> None:
        self.rules: pd.DataFrame = pd.DataFrame(
            columns=["antecedents", "consequents", "support", "confidence", "lift"]
        )
        self.catalog: pd.DataFrame = pd.DataFrame(
            columns=["movieId", "title", "genres", "tmdbId", "popularity"]
        )
        self._by_id: dict[int, dict[str, Any]] = {}
        # regles pretes a consommer : (antecedents, consequents, sup, conf, lift)
        self._rule_rows: list[tuple[frozenset[int], list[int], float, float, float]] = []
        # index inverse movieId -> indices des regles dont il est antecedent
        self._rules_by_movie: dict[int, list[int]] = {}

    # --- loading -------------------------------------------------------
    def load(
        self, rules_path: Path | None = None, catalog_path: Path | None = None
    ) -> None:
        rules_path = rules_path or settings.rules_path
        catalog_path = catalog_path or settings.catalog_path

        if catalog_path.exists():
            self.catalog = pd.read_parquet(catalog_path)
            if "genres" in self.catalog.columns:
                self.catalog["genres"] = self.catalog["genres"].apply(_to_genre_list)
            if "popularity" not in self.catalog.columns:
                self.catalog["popularity"] = 0.0
            self._by_id = {
                int(row["movieId"]): row for row in self.catalog.to_dict("records")
            }
            logger.info("Loaded catalog: %d movies", len(self.catalog))
        else:
            logger.warning("Catalog not found at %s", catalog_path)

        if rules_path.exists():
            rules = pd.read_parquet(rules_path)
            rules["antecedents"] = rules["antecedents"].apply(_to_id_list)
            rules["consequents"] = rules["consequents"].apply(_to_id_list)
            self.rules = rules
            self._build_rule_index()
            logger.info(
                "Loaded rules: %d (index: %d movies)",
                len(self.rules),
                len(self._rules_by_movie),
            )
        else:
            logger.warning("Rules not found at %s", rules_path)

    def _build_rule_index(self) -> None:
        """Flatten the rules once and index them by antecedent movie.

        A rule only fires when its antecedent is a subset of the seeds, so a
        rule can only ever be a candidate if one of the seeds appears in its
        antecedent. Scanning the union of those short lists beats rescanning
        every rule on every request.
        """
        self._rule_rows = []
        self._rules_by_movie = {}
        for row in self.rules.itertuples(index=False):
            antecedents = frozenset(int(i) for i in row.antecedents)
            if not antecedents:
                continue
            idx = len(self._rule_rows)
            self._rule_rows.append(
                (
                    antecedents,
                    [int(i) for i in row.consequents],
                    float(row.support),
                    float(row.confidence),
                    float(row.lift),
                )
            )
            for mid in antecedents:
                self._rules_by_movie.setdefault(mid, []).append(idx)

    @property
    def ready(self) -> bool:
        return not self.rules.empty and not self.catalog.empty

    # --- lookups -------------------------------------------------------
    def movie(self, movie_id: int) -> dict[str, Any] | None:
        row = self._by_id.get(int(movie_id))
        if row is None:
            return None
        return {
            "movie_id": int(row["movieId"]),
            "title": str(row.get("title", "")),
            "genres": list(row.get("genres") or []),
            "tmdb_id": int(row["tmdbId"]) if pd.notna(row.get("tmdbId")) else None,
        }

    def list_movies(self, page: int = 1, page_size: int = 50, q: str | None = None):
        df = self.catalog
        if q:
            df = df[df["title"].str.contains(q, case=False, na=False)]
        total = len(df)
        start = (page - 1) * page_size
        rows = df.iloc[start : start + page_size]
        items = [self.movie(int(mid)) for mid in rows["movieId"]]
        return total, [i for i in items if i]

    # --- scoring -------------------------------------------------------
    @staticmethod
    def _score(confidence: float, lift: float, support: float, overlap: int) -> float:
        """Blend rule quality with how much of the antecedent the user matched."""
        return float(confidence) * float(lift) * (1.0 + 0.1 * overlap) + float(support)

    def recommend(
        self,
        seeds: Iterable[int],
        top_n: int | None = None,
        min_confidence: float | None = None,
        min_lift: float | None = None,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Return ``(recommendations, fallback_used)``."""
        seed_set = {int(s) for s in seeds}
        top_n = top_n or settings.top_n
        min_confidence = (
            settings.min_confidence if min_confidence is None else min_confidence
        )
        min_lift = settings.min_lift if min_lift is None else min_lift

        best: dict[int, dict[str, Any]] = {}

        if self._rule_rows:
            # seules les regles citant au moins une seed peuvent se declencher
            candidates: set[int] = set()
            for seed in seed_set:
                candidates.update(self._rules_by_movie.get(seed, ()))

            for idx in candidates:
                antecedents, consequents, support, confidence, lift = self._rule_rows[idx]
                if not antecedents.issubset(seed_set):
                    continue
                if confidence < min_confidence or lift < min_lift:
                    continue
                score = self._score(confidence, lift, support, len(antecedents))
                for mid in consequents:
                    mid = int(mid)
                    if mid in seed_set:
                        continue
                    current = best.get(mid)
                    if current is None or score > current["score"]:
                        movie = self.movie(mid)
                        if movie is None:
                            continue
                        best[mid] = {
                            "movie": movie,
                            "score": score,
                            "confidence": confidence,
                            "lift": lift,
                            "support": support,
                            "matched_antecedent": sorted(antecedents),
                            "source": "apriori",
                        }

        items = sorted(best.values(), key=lambda r: r["score"], reverse=True)[:top_n]
        if items:
            return items, False

        return self._fallback(seed_set, top_n), True

    # --- fallback ------------------------------------------------------
    def _fallback(self, seed_set: set[int], top_n: int) -> list[dict[str, Any]]:
        """No rule matched: recommend by shared genre, then by popularity."""
        if self.catalog.empty:
            return []

        seed_genres: set[str] = set()
        for mid in seed_set:
            movie = self.movie(mid)
            if movie:
                seed_genres.update(movie["genres"])

        df = self.catalog[~self.catalog["movieId"].isin(seed_set)]
        if seed_genres:
            mask = df["genres"].apply(
                lambda gs: bool(seed_genres.intersection(gs or []))
            )
            genre_df = df[mask]
            if not genre_df.empty:
                df = genre_df

        df = df.sort_values("popularity", ascending=False).head(top_n)

        out: list[dict[str, Any]] = []
        for mid in df["movieId"]:
            movie = self.movie(int(mid))
            if movie is None:
                continue
            out.append(
                {
                    "movie": movie,
                    "score": 0.0,
                    "confidence": None,
                    "lift": None,
                    "support": None,
                    "matched_antecedent": [],
                    "source": "genre" if seed_genres else "popular",
                }
            )
        return out


recommender = Recommender()
