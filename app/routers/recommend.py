"""Apriori recommendation endpoints."""

from fastapi import APIRouter, HTTPException, Query

from app.schemas import (
    Movie,
    RecommendRequest,
    RecommendResponse,
    Recommendation,
    Rule,
)
from app.services.recommender import recommender
from app.services.tmdb_client import tmdb_client

router = APIRouter(prefix="/recommend", tags=["recommend"])


@router.post("", response_model=RecommendResponse)
async def recommend(payload: RecommendRequest) -> RecommendResponse:
    if recommender.catalog.empty:
        raise HTTPException(
            status_code=503,
            detail="Catalog not loaded. Run `python -m pipeline.train_apriori` first.",
        )

    items, fallback_used = recommender.recommend(
        seeds=payload.movie_ids,
        top_n=payload.top_n,
        min_confidence=payload.min_confidence,
        min_lift=payload.min_lift,
    )

    if payload.with_posters and items:
        meta = await tmdb_client.get_many([i["movie"].get("tmdb_id") for i in items])
        for item in items:
            extra = meta.get(item["movie"].get("tmdb_id")) or {}
            item["movie"]["poster_url"] = extra.get("poster_url")
            item["movie"]["overview"] = extra.get("overview")

    return RecommendResponse(
        seeds=payload.movie_ids,
        count=len(items),
        fallback_used=fallback_used,
        items=[
            Recommendation(
                movie=Movie(**item["movie"]),
                score=item["score"],
                confidence=item["confidence"],
                lift=item["lift"],
                support=item["support"],
                matched_antecedent=item["matched_antecedent"],
                source=item["source"],
            )
            for item in items
        ],
    )


@router.get("/{movie_id}", response_model=RecommendResponse)
async def recommend_for_movie(
    movie_id: int,
    top_n: int = Query(10, ge=1, le=100),
    with_posters: bool = True,
) -> RecommendResponse:
    """Convenience: recommendations from a single seed movie."""
    return await recommend(
        RecommendRequest(
            movie_ids=[movie_id], top_n=top_n, with_posters=with_posters
        )
    )


@router.get("/rules/for/{movie_id}", response_model=list[Rule])
async def rules_for_movie(
    movie_id: int, limit: int = Query(20, ge=1, le=200)
) -> list[Rule]:
    """Inspect the raw rules whose antecedent contains this movie."""
    if recommender.rules.empty:
        return []
    out: list[Rule] = []
    for rule in recommender.rules.itertuples(index=False):
        if movie_id in rule.antecedents:
            out.append(
                Rule(
                    antecedents=list(rule.antecedents),
                    consequents=list(rule.consequents),
                    support=float(rule.support),
                    confidence=float(rule.confidence),
                    lift=float(rule.lift),
                )
            )
        if len(out) >= limit:
            break
    return out
