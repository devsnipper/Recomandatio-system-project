"""Les routes du catalogue : lister, chercher, consulter un film.

Ces routes ne font aucune recommandation : elles donnent au front de quoi
afficher une grille de films et un champ de recherche, afin que l'utilisateur
puisse justement choisir les films a envoyer a /recommend.
"""

from fastapi import APIRouter, HTTPException, Query

from app.schemas import CatalogPage, Movie
from app.services.recommender import recommender
from app.services.tmdb_client import tmdb_client

# prefix : toutes les routes de ce fichier commencent par /videos
# tags : le nom de la section dans la documentation /docs
router = APIRouter(prefix="/videos", tags=["videos"])


@router.get("", response_model=CatalogPage)
async def list_videos(
    page: int = Query(1, ge=1),
    # le=200 : une page plus grande signifierait 200 appels TMDB
    page_size: int = Query(50, ge=1, le=200),
    q: str | None = Query(None, description="Case-insensitive title filter"),
    # False par defaut, contrairement a /recommend : une page de 50 films
    # declencherait 50 appels TMDB alors que le front n'a souvent besoin que
    # des titres a ce stade
    with_posters: bool = False,
) -> CatalogPage:
    """Le catalogue pagine, trie par popularite decroissante.

    La page 1 contient donc les films les plus connus, ceux qu'un utilisateur
    est le plus susceptible de reconnaitre.
    """
    total, items = recommender.list_movies(page=page, page_size=page_size, q=q)
    if with_posters:
        items = await _attach_posters(items)
    return CatalogPage(
        total=total,
        page=page,
        page_size=page_size,
        # ** deballe le dictionnaire en arguments nommes du modele Pydantic
        items=[Movie(**i) for i in items],
    )


@router.get("/search", response_model=list[Movie])
async def search_videos(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    with_posters: bool = False,
) -> list[Movie]:
    """Recherche par titre, insensible a la casse (sous-chaine simple).

    Attention a l'ordre de declaration : cette route doit etre definie AVANT
    /{movie_id}, sinon "search" serait interprete comme un identifiant de film.
    """
    _, items = recommender.list_movies(page=1, page_size=limit, q=q)
    if with_posters:
        items = await _attach_posters(items)
    return [Movie(**i) for i in items]


@router.get("/{movie_id}", response_model=Movie)
async def get_video(movie_id: int, with_poster: bool = True) -> Movie:
    """Un film precis. L'affiche est demandee par defaut : un seul appel TMDB."""
    movie = recommender.movie(movie_id)
    if movie is None:
        # 404 et non une reponse vide : le front doit pouvoir distinguer
        # "film inexistant" de "film sans donnees"
        raise HTTPException(status_code=404, detail=f"Movie {movie_id} not found")
    if with_poster:
        movie = (await _attach_posters([movie]))[0]
    return Movie(**movie)


async def _attach_posters(items: list[dict]) -> list[dict]:
    """Complete une liste de films avec leur affiche et leur resume.

    get_many() lance tous les appels TMDB en parallele : le cout total est
    celui du plus lent, pas la somme. Les films sans tmdbId, et tous les films
    si la cle manque, recoivent simplement None.
    """
    meta = await tmdb_client.get_many([i.get("tmdb_id") for i in items])
    for item in items:
        # "or {}" : get_many ne renvoie rien pour un film sans tmdbId
        extra = meta.get(item.get("tmdb_id")) or {}
        item["poster_url"] = extra.get("poster_url")
        item["overview"] = extra.get("overview")
    return items
