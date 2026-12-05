"""Pydantic request/response models."""

from pydantic import BaseModel, Field


class Movie(BaseModel):
    movie_id: int = Field(..., description="MovieLens movieId")
    title: str
    genres: list[str] = []
    tmdb_id: int | None = None
    poster_url: str | None = None
    overview: str | None = None


class CatalogPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[Movie]


class RecommendRequest(BaseModel):
    movie_ids: list[int] = Field(
        ..., min_length=1, description="Movies the user already liked/watched"
    )
    top_n: int | None = Field(None, ge=1, le=100)
    min_confidence: float | None = Field(None, ge=0.0, le=1.0)
    min_lift: float | None = Field(None, ge=0.0)
    with_posters: bool = True


class Recommendation(BaseModel):
    movie: Movie
    score: float = Field(..., description="Blended rule score used for ranking")
    confidence: float | None = None
    lift: float | None = None
    support: float | None = None
    matched_antecedent: list[int] = []
    source: str = Field("apriori", description="apriori | popular | genre")


class RecommendResponse(BaseModel):
    seeds: list[int]
    count: int
    fallback_used: bool = False
    items: list[Recommendation]


class Rule(BaseModel):
    antecedents: list[int]
    consequents: list[int]
    support: float
    confidence: float
    lift: float


class HealthResponse(BaseModel):
    status: str
    rules_loaded: int
    catalog_size: int
    tmdb_configured: bool
