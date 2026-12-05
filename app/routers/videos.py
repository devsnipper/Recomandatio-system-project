"""Catalog & search endpoints."""

from fastapi import APIRouter, HTTPException, Query

from app.schemas import CatalogPage, Movie
from app.services.recommender import recommender
from app.services.tmdb_client import tmdb_client

router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=CatalogPage)
async def list_videos(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    q: str | None = Query(None, description="Case-insensitive title filter"),
    with_posters: bool = False,
) -> CatalogPage:
    total, items = recommender.list_movies(page=page, page_size=page_size, q=q)
    if with_posters:
        items = await _attach_posters(items)
    return CatalogPage(
        total=total,
        page=page,
        page_size=page_size,
        items=[Movie(**i) for i in items],
    )


@router.get("/search", response_model=list[Movie])
async def search_videos(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    with_posters: bool = False,
) -> list[Movie]:
    _, items = recommender.list_movies(page=1, page_size=limit, q=q)
    if with_posters:
        items = await _attach_posters(items)
    return [Movie(**i) for i in items]


@router.get("/{movie_id}", response_model=Movie)
async def get_video(movie_id: int, with_poster: bool = True) -> Movie:
    movie = recommender.movie(movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail=f"Movie {movie_id} not found")
    if with_poster:
        movie = (await _attach_posters([movie]))[0]
    return Movie(**movie)


async def _attach_posters(items: list[dict]) -> list[dict]:
    meta = await tmdb_client.get_many([i.get("tmdb_id") for i in items])
    for item in items:
        extra = meta.get(item.get("tmdb_id")) or {}
        item["poster_url"] = extra.get("poster_url")
        item["overview"] = extra.get("overview")
    return items
