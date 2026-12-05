"""Le point d'entree FastAPI : CORS, demarrage (lifespan), routers.

Lancement en developpement :
    uvicorn app.main:app --reload
    -> documentation interactive sur http://127.0.0.1:8000/docs

"app.main:app" se lit : dans le module app.main, prendre l'objet nomme `app`.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import recommend, videos
from app.schemas import HealthResponse
from app.services.recommender import recommender
from app.services.tmdb_client import tmdb_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ce qui se passe au demarrage et a l'extinction du serveur.

    Tout ce qui precede le `yield` tourne UNE fois, avant la premiere requete ;
    tout ce qui le suit tourne a l'extinction. C'est l'endroit ou charger les
    artifacts : les lire par requete couterait des centaines de millisecondes.

    Le chargement ne leve jamais, meme sans artifacts : l'API demarre en mode
    degrade et le dit sur /health. Un serveur qui refuse de demarrer est plus
    difficile a diagnostiquer qu'un serveur qui explique ce qui lui manque.
    """
    logger.info("Loading artifacts from %s", settings.artifacts_dir)
    recommender.load()  # lit les parquet et construit l'index inverse
    await tmdb_client.startup()  # ouvre le client HTTP reutilisable
    yield
    # --- extinction : liberer les connexions proprement
    await tmdb_client.shutdown()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Apriori-based video recommendations over the MovieLens catalog.",
    lifespan=lifespan,
)

# CORS : sans ce middleware, un front servi sur un autre port (localhost:3000
# par exemple) verrait ses requetes bloquees par le navigateur.
# allow_origins=["*"] convient en developpement ; a restreindre au domaine du
# front en production (cf. cors_origins dans app/config.py).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Chaque router porte son propre prefixe (/videos, /recommend) et ses tags, qui
# regroupent les routes par section dans /docs.
app.include_router(videos.router)
app.include_router(recommend.router)


@app.get("/", tags=["meta"])
async def root() -> dict[str, str]:
    """Page d'accueil : de quoi s'orienter sans lire le code."""
    return {"name": settings.app_name, "docs": "/docs", "health": "/health"}


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    """L'etat du service, a appeler en premier quand quelque chose ne marche pas.

    status "degraded" signifie que les artifacts manquent : lancer
    `python -m pipeline.train_apriori`.
    """
    return HealthResponse(
        status="ok" if recommender.ready else "degraded",
        rules_loaded=len(recommender.rules),
        catalog_size=len(recommender.catalog),
        tmdb_configured=tmdb_client.configured,
    )
