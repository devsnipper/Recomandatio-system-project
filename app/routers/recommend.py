"""Les routes de recommandation : la raison d'etre de l'API.

Trois routes :
    POST /recommend                    plusieurs films en entree (cas general)
    GET  /recommend/{movie_id}         un seul film (page "fiche film")
    GET  /recommend/rules/for/{id}     inspection des regles brutes
"""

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
    """La route principale : des films aimes en entree, des recommandations
    classees en sortie.

    POST et non GET car la liste de films peut etre longue : on ne veut pas
    d'une URL a 200 identifiants.
    """
    if recommender.catalog.empty:
        # 503 (service indisponible) et non 500 : ce n'est pas un bug, c'est une
        # etape d'installation manquante, et le message le dit explicitement
        raise HTTPException(
            status_code=503,
            detail="Catalog not loaded. Run `python -m pipeline.train_apriori` first.",
        )

    # Tout le travail se fait ici ; le reste de la fonction n'est que mise en
    # forme. fallback_used indique si les resultats viennent des regles ou du
    # repli par genre / popularite.
    items, fallback_used = recommender.recommend(
        seeds=payload.movie_ids,
        top_n=payload.top_n,
        min_confidence=payload.min_confidence,
        min_lift=payload.min_lift,
    )

    # Les affiches, en un seul aller-retour parallele pour toute la liste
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
                # None quand la recommandation vient du repli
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
    """Convenience: recommendations from a single seed movie.

    Le cas d'usage d'une page "fiche film" : un simple GET, cacheable par un
    navigateur ou un CDN. On delegue a la route POST pour n'avoir qu'une seule
    implementation a maintenir.
    """
    return await recommend(
        RecommendRequest(
            movie_ids=[movie_id], top_n=top_n, with_posters=with_posters
        )
    )


@router.get("/rules/for/{movie_id}", response_model=list[Rule])
async def rules_for_movie(
    movie_id: int, limit: int = Query(20, ge=1, le=200)
) -> list[Rule]:
    """Inspect the raw rules whose antecedent contains this movie.

    Route de DIAGNOSTIC, pas destinee au front : elle sert a comprendre
    pourquoi l'API recommande ce qu'elle recommande. Tres utile pour regler les
    seuils ou expliquer le projet.
    """
    if recommender.rules.empty:
        # liste vide et non 503 : l'absence de regles est une reponse valide ici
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
            break  # les regles sont deja triees par lift decroissant
    return out
