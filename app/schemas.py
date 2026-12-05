"""Les modeles Pydantic : le contrat d'interface avec le front.

Ces classes ne sont pas de la decoration. FastAPI s'en sert pour :
  - valider les requetes entrantes (un movie_ids vide est rejete en 422)
  - serialiser les reponses (un champ absent du modele ne sort pas)
  - generer la documentation /docs automatiquement

Convention : le code interne manipule des movieId (MovieLens), l'API expose des
movie_id (snake_case), et la conversion se fait dans Recommender.movie().
"""

from pydantic import BaseModel, Field


class Movie(BaseModel):
    """Un film tel que le front le recoit."""

    movie_id: int = Field(..., description="MovieLens movieId")
    title: str
    genres: list[str] = []
    # None quand MovieLens n'a pas de correspondance TMDB pour ce film
    tmdb_id: int | None = None
    # None quand la cle TMDB est absente ou que l'appel a echoue : le front
    # doit prevoir une image de remplacement
    poster_url: str | None = None
    overview: str | None = None


class CatalogPage(BaseModel):
    """Une page du catalogue. `total` est le nombre AVANT pagination, pour que
    le front puisse calculer le nombre de pages."""

    total: int
    page: int
    page_size: int
    items: list[Movie]


class RecommendRequest(BaseModel):
    """Le corps de POST /recommend."""

    movie_ids: list[int] = Field(
        # "..." signifie obligatoire ; min_length=1 rejette une liste vide,
        # qui ne pourrait produire aucune recommandation
        ..., min_length=1, description="Movies the user already liked/watched"
    )
    # None = utiliser la valeur de app/config.py. Les bornes (ge/le) evitent
    # qu'un client demande 10 000 recommandations.
    top_n: int | None = Field(None, ge=1, le=100)
    min_confidence: float | None = Field(None, ge=0.0, le=1.0)
    min_lift: float | None = Field(None, ge=0.0)
    # True par defaut ici car la liste est courte (top_n films) : le cout en
    # appels TMDB reste raisonnable, contrairement au catalogue pagine.
    with_posters: bool = True


class Recommendation(BaseModel):
    """Un film recommande, avec la justification qui va avec.

    On expose volontairement les metriques brutes : elles permettent au front
    d'afficher "97 % des fans de X aiment aussi" et de debugger sans acceder
    aux parquet.
    """

    movie: Movie
    score: float = Field(..., description="Blended rule score used for ranking")
    # None quand la recommandation vient du repli : ces metriques n'auraient
    # aucun sens (aucune regle n'est impliquee)
    confidence: float | None = None
    lift: float | None = None
    support: float | None = None
    # les films de l'utilisateur qui ont declenche la regle : de quoi ecrire
    # "parce que vous avez aime Toy Story et Forrest Gump"
    matched_antecedent: list[int] = []
    source: str = Field("apriori", description="apriori | popular | genre")


class RecommendResponse(BaseModel):
    """La reponse complete de /recommend."""

    seeds: list[int]
    count: int
    # True = aucune regle n'a repondu, les resultats viennent du genre ou de la
    # popularite. Le front devrait alors changer son titre de section.
    fallback_used: bool = False
    items: list[Recommendation]


class Rule(BaseModel):
    """Une regle d'association brute, pour la route d'inspection."""

    antecedents: list[int]
    consequents: list[int]
    support: float
    confidence: float
    lift: float


class HealthResponse(BaseModel):
    """L'etat du service. La premiere route a appeler quand rien ne marche."""

    # "ok" si les deux artifacts sont charges, "degraded" sinon
    status: str
    rules_loaded: int
    catalog_size: int
    # False = les poster_url seront tous None (cle TMDB absente)
    tmdb_configured: bool
