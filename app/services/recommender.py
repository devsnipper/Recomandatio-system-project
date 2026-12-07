"""Le moteur de recommandation : appariement des regles, score et repli.

Ce module est le coeur de l'API. Il ne calcule AUCUNE regle : Apriori est
exponentiel, il tourne une seule fois dans pipeline/train_apriori.py. Ici on se
contente de lire ses resultats (artifacts/*.parquet) et de les exploiter en
quelques millisecondes par requete.

Explique pas a pas dans notebooks/02_pipeline_expliquee.ipynb, parties 8 a 11.

Le vocabulaire, repris du notebook de reference sur les tickets de caisse :
    panier    -> un utilisateur
    article   -> un film
    regle     -> "qui a aime {Toy Story, Forrest Gump} aime aussi {Toy Story 2}"
    antecedent-> la partie gauche de la regle (ce que l'utilisateur a deja aime)
    consequent-> la partie droite (ce qu'on va lui recommander)
"""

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

    Pourquoi cette fonction existe : au premier demarrage, l'API plantait avec
    "TypeError: only 0-dimensional arrays can be converted to Python scalars".
    La cause est que pyarrow ne rend PAS une list Python quand il relit une
    colonne de listes, mais un numpy.ndarray. On traite donc explicitement les
    quatre formes possibles, par ordre de probabilite.
    """
    if value is None:
        return []
    # cas d'une colonne venue d'un CSV : "[1, 356]" sous forme de texte
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)  # plus sur que eval()
        except (ValueError, SyntaxError):
            # dernier recours : on recupere tous les nombres de la chaine
            return [
                int(tok)
                for tok in value.replace(",", " ").split()
                if tok.strip().isdigit()
            ]
        return _to_id_list(parsed)  # recursion sur l'objet reellement obtenu
    # cas le plus courant en production : relecture depuis parquet
    if isinstance(value, np.ndarray):
        return [int(v) for v in value.tolist()]
    # cas des frozenset sortant directement de mlxtend (sans passer par parquet)
    if isinstance(value, (list, tuple, set, frozenset)):
        return [int(v) for v in value]
    # filet de securite pour tout autre iterable (pandas Series, pyarrow...)
    if isinstance(value, Iterable):
        return [int(v) for v in value]
    # valeur scalaire isolee : on la met dans une liste d'un element
    return [int(value)]


def _to_genre_list(value: Any) -> list[str]:
    """Normalise a genres cell into a list of strings.

    parquet gives back a numpy array; a raw MovieLens CSV gives the
    pipe-separated string "Comedy|Drama".

    Meme cause que _to_id_list : sans ce traitement, les genres s'affichaient
    dans l'API sous la forme ["['Comedy' 'Drama']"], soit une liste contenant
    la representation texte d'un tableau numpy.
    """
    if value is None:
        return []
    if isinstance(value, np.ndarray):
        value = value.tolist()
    if isinstance(value, (list, tuple, set)):
        # "(no genres listed)" est la valeur que MovieLens utilise pour "aucun"
        return [str(g) for g in value if g and str(g) != "(no genres listed)"]
    # forme brute du CSV MovieLens : "Adventure|Animation|Children"
    return [
        g for g in str(value).split("|") if g and g != "(no genres listed)"
    ]


class Recommender:
    """Holds the precomputed rules + catalog and serves recommendations.

    Une SEULE instance existe (l'objet `recommender` tout en bas du fichier) et
    elle est partagee par toutes les requetes. C'est voulu : les regles pesent
    plusieurs centaines de Mo en memoire, les charger par requete serait absurde.
    L'objet n'est jamais modifie apres load(), donc ce partage est sans risque.
    """

    def __init__(self) -> None:
        # DataFrames vides par defaut : l'API doit pouvoir demarrer meme sans
        # artifacts (elle repondra "degraded" sur /health et 503 sur /recommend
        # plutot que de refuser de demarrer).
        self.rules: pd.DataFrame = pd.DataFrame(
            columns=["antecedents", "consequents", "support", "confidence", "lift"]
        )
        self.catalog: pd.DataFrame = pd.DataFrame(
            columns=["movieId", "title", "genres", "tmdbId", "popularity"]
        )
        # movieId -> ligne du catalogue, pour une traduction id->titre instantanee
        self._by_id: dict[int, dict[str, Any]] = {}
        # regles pretes a consommer : (antecedents, consequents, sup, conf, lift)
        self._rule_rows: list[tuple[frozenset[int], list[int], float, float, float]] = []
        # index inverse movieId -> indices des regles dont il est antecedent
        self._rules_by_movie: dict[int, list[int]] = {}

    # --- loading -------------------------------------------------------
    def load(
        self, rules_path: Path | None = None, catalog_path: Path | None = None
    ) -> None:
        """Lit les deux parquet et prepare les structures de recherche.

        Appelee une fois au demarrage de FastAPI, dans le lifespan de
        app/main.py. Les chemins sont injectables pour faciliter les tests.
        """
        rules_path = rules_path or settings.rules_path
        catalog_path = catalog_path or settings.catalog_path

        # --- le catalogue : movieId -> titre, genres, tmdbId, popularite
        if catalog_path.exists():
            self.catalog = pd.read_parquet(catalog_path)
            if "genres" in self.catalog.columns:
                self.catalog["genres"] = self.catalog["genres"].apply(_to_genre_list)
            if "popularity" not in self.catalog.columns:
                # tolerance : un catalogue produit par une version anterieure du
                # pipeline n'a pas cette colonne, dont le fallback a besoin
                self.catalog["popularity"] = 0.0
            # to_dict("records") + dict comprehension : un lookup O(1) par id,
            # la ou un catalog[catalog.movieId == x] relirait tout le DataFrame
            self._by_id = {
                int(row["movieId"]): row for row in self.catalog.to_dict("records")
            }
            logger.info("Loaded catalog: %d movies", len(self.catalog))
        else:
            # on previent sans lever : /health signalera l'etat "degraded"
            logger.warning("Catalog not found at %s", catalog_path)

        # --- les regles d'association produites par Apriori
        if rules_path.exists():
            rules = pd.read_parquet(rules_path)
            rules["antecedents"] = rules["antecedents"].apply(_to_id_list)
            rules["consequents"] = rules["consequents"].apply(_to_id_list)
            self.rules = rules
            self._build_rule_index()  # la structure qui rend les requetes rapides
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

        Mesure sur ml-latest-small (272 470 regles) : sans index, 235 ms par
        requete ; avec index, 6 a 12 ms. Soit environ 25x, pour un dictionnaire
        construit une seule fois au demarrage.

        Deux structures sont produites :
          _rule_rows      : les regles aplaties en tuples Python purs. Iterer un
                            DataFrame par requete coute cher ; un tuple ne coute
                            rien. Le frozenset permet un issubset() immediat.
          _rules_by_movie : movieId -> indices dans _rule_rows.

        Seules les regles a UN SEUL film en conclusion sont indexees, et ce
        n'est pas une optimisation : c'est une question d'exactitude. Voir le
        commentaire du filtre ci-dessous.
        """
        self._rule_rows = []
        self._rules_by_movie = {}
        for row in self.rules.itertuples(index=False):
            antecedents = frozenset(int(i) for i in row.antecedents)
            if not antecedents:
                continue  # une regle sans antecedent ne peut jamais se declencher

            consequents = [int(i) for i in row.consequents]
            # Les metriques d'une regle decrivent la conclusion ENTIERE, pas
            # chacun de ses films. Pour "A Bug's Life => {Toy Story 2, Star
            # Wars}", confidence=0.487 et lift=7.72 signifient "48,7 % de ceux
            # qui aiment A Bug's Life aiment LES DEUX". Attribuer ces chiffres
            # a Star Wars seul est faux : sa vraie regle donne 0.641 et un lift
            # de 1.92. Star Wars heritait donc du lift de Toy Story 2 et passait
            # devant des films reellement lies.
            #
            # Comme Apriori genere tous les decoupages d'un itemset frequent,
            # la regle a un seul film existe deja presque toujours a cote de la
            # paire : mesure sur ml-latest-small, 222 540 regles sur 272 470
            # sont conservees, et seules 6 paires (antecedent -> film) sur
            # 222 546 disparaissent -- celles dont la regle unitaire tombait
            # sous le seuil de lift, c'est-a-dire les associations qui
            # n'existaient pas vraiment.
            if len(consequents) != 1:
                continue
            idx = len(self._rule_rows)  # position de la regle qu'on ajoute
            self._rule_rows.append(
                (
                    antecedents,
                    consequents,
                    float(row.support),
                    float(row.confidence),
                    float(row.lift),
                )
            )
            # la meme regle est indexee sous chacun de ses films antecedents
            for mid in antecedents:
                self._rules_by_movie.setdefault(mid, []).append(idx)

    @property
    def ready(self) -> bool:
        """True seulement si les DEUX artifacts sont charges (cf. /health)."""
        return not self.rules.empty and not self.catalog.empty

    # --- lookups -------------------------------------------------------
    def movie(self, movie_id: int) -> dict[str, Any] | None:
        """movieId -> dictionnaire pret pour le schema Movie, ou None si inconnu.

        C'est l'etape que le notebook de reference n'avait pas besoin de faire :
        ses articles s'appelaient deja "Bread" et "Wine", les notres sont des
        nombres.
        """
        row = self._by_id.get(int(movie_id))
        if row is None:
            return None
        return {
            "movie_id": int(row["movieId"]),
            "title": str(row.get("title", "")),
            "genres": list(row.get("genres") or []),
            # tmdbId est un Float64 nullable : tous les films n'ont pas de
            # correspondance TMDB, et donc pas d'affiche possible
            "tmdb_id": int(row["tmdbId"]) if pd.notna(row.get("tmdbId")) else None,
        }

    def list_movies(self, page: int = 1, page_size: int = 50, q: str | None = None):
        """Catalogue pagine, avec filtre optionnel sur le titre.

        Retourne (total, items) : le total AVANT pagination, pour que le front
        puisse afficher le nombre de pages.
        """
        df = self.catalog
        if q:
            # regex=False est OBLIGATOIRE ici, et ce n'est pas un detail de
            # performance. Par defaut, str.contains interprete q comme une
            # expression reguliere, ce qui donnait deux bugs :
            #   - q="(" levait re.error -> HTTP 500 non gere. Or tous les
            #     titres MovieLens finissent par "(1995)", donc un utilisateur
            #     qui tape "Toy Story (" dans une recherche a la frappe faisait
            #     tomber la route.
            #   - q="Toy Story (1995)" renvoyait 0 resultat : les parentheses
            #     formaient un groupe de capture, la regex cherchait donc
            #     "Toy Story 1995" sans parentheses, introuvable.
            # Une recherche de titres n'a aucun besoin de regex.
            # na=False : les titres manquants ne doivent pas lever, juste sortir
            df = df[df["title"].str.contains(q, case=False, na=False, regex=False)]
        total = len(df)
        start = (page - 1) * page_size
        # le catalogue est deja trie par popularite decroissante par le pipeline,
        # donc la page 1 contient les films les plus connus
        rows = df.iloc[start : start + page_size]
        items = [self.movie(int(mid)) for mid in rows["movieId"]]
        return total, [i for i in items if i]  # on filtre les None par securite

    # --- scoring -------------------------------------------------------
    @staticmethod
    def _score(confidence: float, lift: float, support: float, overlap: int) -> float:
        """Blend rule quality with how much of the antecedent the user matched.

        Plusieurs regles peuvent recommander le meme film : il faut un nombre
        unique pour les classer. Chaque terme a une raison precise.

        confidence * lift
            Le PRODUIT, pas l'un ou l'autre. La confidence seule remonte les
            blockbusters : un film aime par 80 % des gens donne une confidence
            de 0.8 a n'importe quelle regle qui pointe vers lui, alors que son
            lift reste a ~1.0 (la regle n'apprend rien). Le lift seul remonte
            des associations rares et fragiles. Exiger les deux filtre les deux
            travers.

        (1 + 0.1 * overlap)
            overlap = taille de l'antecedent. Une regle qui a reconnu 3 films
            chez l'utilisateur en sait plus sur lui qu'une regle basee sur 1
            seul film : +10 % par film reconnu.

        + support
            Simple critere de departage entre deux regles autrement
            equivalentes, en faveur de la plus repandue.
        """
        return float(confidence) * float(lift) * (1.0 + 0.1 * overlap) + float(support)

    def recommend(
        self,
        seeds: Iterable[int],
        top_n: int | None = None,
        min_confidence: float | None = None,
        min_lift: float | None = None,
    ) -> tuple[list[dict[str, Any]], bool]:
        """Return ``(recommendations, fallback_used)``.

        seeds = les films que l'utilisateur a deja aimes ("graines").

        Les sept etapes, dans l'ordre :
          1. candidats       : union des listes de l'index, pour chaque seed
          2. inclusion       : antecedent entierement inclus dans les seeds
          3. qualite         : confidence et lift au-dessus des seuils
          4. score           : la MEILLEURE regle par film recommande
          5. exclusion       : on ne recommande pas un film deja fourni
          6. tri et coupe    : score decroissant, top_n premiers
          7. repli           : liste vide -> _fallback()
        """
        seed_set = {int(s) for s in seeds}
        # None signifie "prends la valeur par defaut de la config". On ne peut
        # pas utiliser `or` pour les seuils : 0.0 est une valeur legitime que
        # `or` remplacerait silencieusement par le defaut.
        top_n = top_n or settings.top_n
        min_confidence = (
            settings.min_confidence if min_confidence is None else min_confidence
        )
        min_lift = settings.min_lift if min_lift is None else min_lift

        # movieId recommande -> la meilleure recommandation trouvee pour lui.
        # Un dictionnaire et non une liste : un film peut etre atteint par des
        # dizaines de regles, et il ne doit apparaitre qu'une fois.
        best: dict[int, dict[str, Any]] = {}

        if self._rule_rows:
            # --- etape 1 : seules les regles citant au moins une seed peuvent
            # se declencher. set() et non list() : une regle citant 2 seeds
            # serait sinon examinee deux fois.
            candidates: set[int] = set()
            for seed in seed_set:
                candidates.update(self._rules_by_movie.get(seed, ()))

            for idx in candidates:
                antecedents, consequents, support, confidence, lift = self._rule_rows[idx]
                # --- etape 2 : "qui aime A ET B" ne s'applique pas a qui n'aime
                # que A. L'inclusion est stricte, c'est la definition d'une regle.
                if not antecedents.issubset(seed_set):
                    continue
                # --- etape 3 : les seuils de qualite
                if confidence < min_confidence or lift < min_lift:
                    continue
                score = self._score(confidence, lift, support, len(antecedents))
                for mid in consequents:
                    mid = int(mid)
                    # --- etape 5 : ne jamais recommander un film deja aime
                    if mid in seed_set:
                        continue
                    # --- etape 4 : garder la meilleure regle pour ce film
                    current = best.get(mid)
                    if current is None or score > current["score"]:
                        movie = self.movie(mid)
                        if movie is None:
                            continue  # regle pointant vers un film hors catalogue
                        best[mid] = {
                            "movie": movie,
                            "score": score,
                            "confidence": confidence,
                            "lift": lift,
                            "support": support,
                            # on renvoie l'antecedent : c'est lui qui permet au
                            # front d'ecrire "parce que vous avez aime X et Y"
                            "matched_antecedent": sorted(antecedents),
                            "source": "apriori",
                        }

        # --- etape 6 : tri et coupe
        items = sorted(best.values(), key=lambda r: r["score"], reverse=True)[:top_n]
        if items:
            return items, False

        # --- etape 7 : aucune regle n'a repondu
        return self._fallback(seed_set, top_n), True

    # --- fallback ------------------------------------------------------
    def _fallback(self, seed_set: set[int], top_n: int) -> list[dict[str, Any]]:
        """No rule matched: recommend by shared genre, then by popularity.

        Apriori a un angle mort structurel : il ne connait que les N films les
        plus notes (top_movies dans le pipeline). Un film obscur en entree, ou
        un film jamais implique dans une regle, donnerait une liste vide.

        Une page blanche est le pire resultat possible pour une interface, d'ou
        ces deux niveaux de repli. Le champ "source" ("genre" ou "popular") et
        le drapeau fallback_used de la reponse permettent au front d'adapter son
        titre de section : "Parce que vous avez aime..." ou "Populaire en ce
        moment".
        """
        if self.catalog.empty:
            return []  # rien a proposer, meme pas de la popularite

        # niveau 1 : les genres des films fournis
        seed_genres: set[str] = set()
        for mid in seed_set:
            movie = self.movie(mid)
            if movie:
                seed_genres.update(movie["genres"])

        # on exclut d'emblee les films fournis
        df = self.catalog[~self.catalog["movieId"].isin(seed_set)]
        if seed_genres:
            # au moins un genre en commun (intersection non vide)
            mask = df["genres"].apply(
                lambda gs: bool(seed_genres.intersection(gs or []))
            )
            genre_df = df[mask]
            # si le filtre par genre ne rend rien, on garde df intact et on
            # retombe sur la popularite pure : niveau 2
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
                    # None et non 0.0 : ces metriques n'ont AUCUN sens ici, et
                    # un 0.0 laisserait croire a une regle de qualite nulle
                    "confidence": None,
                    "lift": None,
                    "support": None,
                    "matched_antecedent": [],
                    "source": "genre" if seed_genres else "popular",
                }
            )
        return out


# L'instance unique partagee par toute l'application. Importee telle quelle par
# les routers et par app/main.py, qui appelle load() au demarrage.
recommender = Recommender()
