"""FastAPI entrypoint: CORS, lifespan startup, routers."""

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
    logger.info("Loading artifacts from %s", settings.artifacts_dir)
    recommender.load()
    await tmdb_client.startup()
    yield
    await tmdb_client.shutdown()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Apriori-based video recommendations over the MovieLens catalog.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(videos.router)
app.include_router(recommend.router)


@app.get("/", tags=["meta"])
async def root() -> dict[str, str]:
    return {"name": settings.app_name, "docs": "/docs", "health": "/health"}


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok" if recommender.ready else "degraded",
        rules_loaded=len(recommender.rules),
        catalog_size=len(recommender.catalog),
        tmdb_configured=tmdb_client.configured,
    )
