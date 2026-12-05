# Video Recommender API

Apriori (association-rule) video recommendations over the MovieLens catalog,
served by FastAPI, with TMDB posters and metadata.

## Structure

```
app/
  main.py              FastAPI entrypoint, CORS, startup lifespan
  config.py            Settings from env/.env (TMDB_API_KEY, thresholds)
  schemas.py           Pydantic request/response models
  services/
    recommender.py     Rule matching, scoring & fallback logic
    tmdb_client.py     Async TMDB poster/metadata fetcher + LRU cache
  routers/
    videos.py          Catalog & search endpoints
    recommend.py       Apriori recommendation endpoints
pipeline/
  train_apriori.py     MovieLens download + mlxtend rule generation
artifacts/             rules.parquet / catalog.parquet (generated)
notebooks/
  01_association_practice.ipynb  reference notebook (course material)
  02_pipeline_expliquee.ipynb    the project explained function by function
```

The app and pipeline code is commented in French, step by step, and cross-refers
to the notebook cells it mirrors. Start with `notebooks/README.md` for the
guided tour.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
cp .env.example .env            # then set TMDB_API_KEY
```

## Generate artifacts

```bash
python -m pipeline.train_apriori                      # defaults
python -m pipeline.train_apriori --min-support 0.05 --top-movies 400
```

Downloads `ml-latest-small` into `./data`, mines rules with mlxtend, and writes
`artifacts/rules.parquet` + `artifacts/catalog.parquet`.

The pipeline follows the step order of `notebooks/association_practice.ipynb`
(the project's reference notebook) — each function names the notebook cell it
mirrors:

| Step | Function | Notebook cell |
| --- | --- | --- |
| 0 | `download_movielens` | — |
| 1 | `load_transactions` | 2 (`read_csv`) |
| 2 | `build_one_hot` | 3, 5–7, 9 (items set, 0/1 encoding, shape) |
| 3 | `find_frequent_itemsets` | 10 (`apriori`) |
| 4 | `generate_rules` | 11 (`association_rules`) |
| 5 | `build_catalog` | — |

## Run

```bash
uvicorn app.main:app --reload
```

Docs at http://127.0.0.1:8000/docs, health at `/health`.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Rules/catalog loaded, TMDB configured |
| GET | `/videos` | Paginated catalog (`page`, `page_size`, `q`, `with_posters`) |
| GET | `/videos/search` | Title search |
| GET | `/videos/{movie_id}` | Single movie + poster |
| POST | `/recommend` | Recommendations from a list of seed movie ids |
| GET | `/recommend/{movie_id}` | Recommendations from one seed |
| GET | `/recommend/rules/for/{movie_id}` | Raw rules containing the movie |

Scoring: `confidence × lift × (1 + 0.1 × |antecedent|) + support`.
If no rule matches the seeds, it falls back to shared-genre, then popularity,
and flags `fallback_used: true`.
