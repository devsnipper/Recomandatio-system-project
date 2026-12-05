"""MovieLens download + mlxtend Apriori rule generation.

Structure alignee sur notebooks/association_practice.ipynb : les transactions
deviennent une matrice binaire (1 ligne = 1 panier, 1 colonne = 1 article),
puis apriori -> association_rules. Ici un panier = un utilisateur et un
article = un film.

Usage:
    python -m pipeline.train_apriori
    python -m pipeline.train_apriori --min-support 0.05 --top-movies 400
"""

from __future__ import annotations

import argparse
import io
import logging
import zipfile
from pathlib import Path

import pandas as pd
import requests
from mlxtend.frequent_patterns import apriori, association_rules

from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("train_apriori")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MOVIELENS_URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
DATASET_DIR = DATA_DIR / "ml-latest-small"


# --- Etape 0 : recuperer le dataset -----------------------------------
# Pas d'equivalent dans le notebook : son retail_dataset.csv est deja sur disque.
def download_movielens(force: bool = False) -> Path:
    """Download + unzip MovieLens ml-latest-small into ./data."""
    if DATASET_DIR.exists() and not force:
        logger.info("Dataset already present at %s", DATASET_DIR)
        return DATASET_DIR

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Downloading %s", MOVIELENS_URL)
    resp = requests.get(MOVIELENS_URL, timeout=120)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        zf.extractall(DATA_DIR)
    logger.info("Extracted to %s", DATASET_DIR)
    return DATASET_DIR


# --- Etape 1 : charger les transactions -------------------------------
# Notebook cellule 2 : df = pd.read_csv('data/retail_dataset.csv')
# Difference : retail_dataset.csv est au format LARGE (1 ligne = 1 panier,
# colonnes 0..6 = noms d'articles). MovieLens est au format LONG
# (userId, movieId, rating), donc on charge 3 tables et on pivote a l'etape 2.
def load_transactions(
    dataset_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ratings = pd.read_csv(dataset_dir / "ratings.csv")
    movies = pd.read_csv(dataset_dir / "movies.csv")
    links_path = dataset_dir / "links.csv"
    links = (
        pd.read_csv(links_path)
        if links_path.exists()
        else pd.DataFrame(columns=["movieId", "imdbId", "tmdbId"])
    )
    logger.info(
        "Loaded %d ratings, %d movies, %d links",
        len(ratings),
        len(movies),
        len(links),
    )
    return ratings, movies, links


# --- Etape 2 : inventaire des articles + one-hot ----------------------
# Notebook cellule 3  : items = set(...)         -> inventaire des articles
# Notebook cellules 5-7 : boucle iterrows()      -> 0/1 par article, puis DataFrame
# Notebook cellule 9  : print(df.shape), print(ohe_df.shape)
#
# Ici pivot_table remplace la boucle iterrows() : meme resultat (1 ligne par
# panier, 1 colonne par article, True/False dans les cellules) mais sans boucler
# sur 100 836 lignes. On garde des bool et non des 0/1 : mlxtend 0.25 avertit
# quand on lui passe des entiers.
#
# Deux filtres absents du notebook, indispensables ici : le notebook a 9
# articles, MovieLens en a 9 742, et apriori explose en combinatoire avec le
# nombre de colonnes.
#   - like_threshold : ne garder que les films reellement AIMES (note >= 4)
#   - top_movies     : ne garder que les N films les plus notes
def build_one_hot(
    ratings: pd.DataFrame, like_threshold: float, top_movies: int
) -> pd.DataFrame:
    """One transaction per user, one boolean column per movie."""
    liked = ratings[ratings["rating"] >= like_threshold]
    logger.info(
        "Kept %d/%d ratings with rating >= %s",
        len(liked),
        len(ratings),
        like_threshold,
    )

    # inventaire des articles = les films les plus populaires (cf. cellule 3)
    items = liked["movieId"].value_counts().head(top_movies).index
    liked = liked[liked["movieId"].isin(items)]

    # comme le notebook on remplit des 0/1 (cellules 5-7), puis on convertit en
    # bool : mlxtend 0.25 avertit quand on lui passe des entiers.
    ohe_df = (
        liked.assign(flag=1)
        .pivot_table(
            index="userId",
            columns="movieId",
            values="flag",
            aggfunc="max",
            fill_value=0,
        )
        .astype(bool)
    )
    # cf. cellule 9 : controle de forme
    logger.info("One-hot matrix: %d paniers x %d articles", *ohe_df.shape)
    return ohe_df


# --- Etape 3 : itemsets frequents -------------------------------------
# Notebook cellule 10 :
#   freq_items = apriori(ohe_df, min_support=0.2, use_colnames=True, verbose=1)
# max_len n'est pas dans le notebook (9 articles seulement) ; ici il borne la
# taille des itemsets pour que le minage reste rapide.
def find_frequent_itemsets(
    ohe_df: pd.DataFrame, min_support: float, max_len: int = 3
) -> pd.DataFrame:
    itemsets = apriori(
        ohe_df,
        min_support=min_support,
        use_colnames=True,
        max_len=max_len,
        verbose=1,
    )
    logger.info("Frequent itemsets: %d", len(itemsets))
    if itemsets.empty:
        raise SystemExit("No frequent itemsets - lower --min-support.")
    return itemsets


# --- Etape 4 : regles d'association -----------------------------------
# Notebook cellule 11 :
#   rules = association_rules(freq_items, metric="confidence", min_threshold=0.6)
# ATTENTION mlxtend 0.25 : la signature est
#   association_rules(df, num_itemsets=1, df_orig=None, null_values=False,
#                     metric=..., min_threshold=...)
# le 2e parametre POSITIONNEL n'est plus metric -> toujours passer par mots-cles.
#
# Ajouts par rapport au notebook : filtre sur le lift, tri, et conversion des
# frozenset en list[int] pour que parquet puisse les serialiser.
def generate_rules(
    itemsets: pd.DataFrame, min_confidence: float, min_lift: float
) -> pd.DataFrame:
    rules = association_rules(
        itemsets, metric="confidence", min_threshold=min_confidence
    )
    rules = rules[rules["lift"] >= min_lift]
    rules = rules.sort_values(["lift", "confidence"], ascending=False)
    logger.info("Rules kept: %d", len(rules))

    out = rules[["antecedents", "consequents", "support", "confidence", "lift"]].copy()
    out["antecedents"] = out["antecedents"].apply(lambda s: [int(i) for i in s])
    out["consequents"] = out["consequents"].apply(lambda s: [int(i) for i in s])
    return out.reset_index(drop=True)


# --- Etape 5 : catalogue ----------------------------------------------
# Pas d'equivalent dans le notebook : les articles y sont deja lisibles
# ("Bread", "Wine"). Ici une regle porte des movieId, il faut donc une table
# de correspondance movieId -> titre / genres / tmdbId pour l'API.
def build_catalog(
    movies: pd.DataFrame, links: pd.DataFrame, ratings: pd.DataFrame
) -> pd.DataFrame:
    counts = ratings.groupby("movieId").agg(
        popularity=("rating", "size"), mean_rating=("rating", "mean")
    )
    catalog = movies.merge(links[["movieId", "tmdbId"]], on="movieId", how="left")
    catalog = catalog.merge(counts, on="movieId", how="left")
    catalog["popularity"] = catalog["popularity"].fillna(0).astype(int)
    catalog["mean_rating"] = catalog["mean_rating"].fillna(0.0)
    catalog["genres"] = catalog["genres"].fillna("").apply(
        lambda g: [s for s in g.split("|") if s and s != "(no genres listed)"]
    )
    catalog["tmdbId"] = catalog["tmdbId"].astype("Float64")
    return catalog.sort_values("popularity", ascending=False).reset_index(drop=True)


# --- main --------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-support", type=float, default=settings.min_support)
    parser.add_argument("--min-confidence", type=float, default=settings.min_confidence)
    parser.add_argument("--min-lift", type=float, default=settings.min_lift)
    parser.add_argument("--like-threshold", type=float, default=4.0)
    parser.add_argument("--top-movies", type=int, default=300)
    parser.add_argument("--max-len", type=int, default=3)
    parser.add_argument("--force-download", action="store_true")
    args = parser.parse_args()

    dataset_dir = download_movielens(force=args.force_download)          # etape 0
    ratings, movies, links = load_transactions(dataset_dir)             # etape 1
    ohe_df = build_one_hot(ratings, args.like_threshold, args.top_movies)  # etape 2
    itemsets = find_frequent_itemsets(ohe_df, args.min_support, args.max_len)  # etape 3
    rules = generate_rules(itemsets, args.min_confidence, args.min_lift)      # etape 4
    catalog = build_catalog(movies, links, ratings)                     # etape 5

    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    rules.to_parquet(settings.rules_path, index=False)
    catalog.to_parquet(settings.catalog_path, index=False)
    logger.info("Wrote %s (%d rules)", settings.rules_path, len(rules))
    logger.info("Wrote %s (%d movies)", settings.catalog_path, len(catalog))


if __name__ == "__main__":
    main()
