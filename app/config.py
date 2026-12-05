"""Configuration de l'application, lue dans l'environnement ou dans .env.

Un seul endroit pour tous les reglages : aucune valeur en dur ailleurs dans le
code. pydantic-settings lit .env, convertit les types (une chaine "0.03" devient
un float) et leve une erreur claire au demarrage si une valeur est invalide.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# __file__ = .../app/config.py, donc .parent.parent = la racine du projet.
# On passe par Path plutot que par des chemins relatifs car le repertoire
# courant depend de la facon dont on lance l'app (uvicorn, pytest, notebook).
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        # extra="ignore" : une variable inconnue dans .env est ignoree au lieu
        # de faire planter le demarrage. Pratique quand le front et l'API
        # partagent un meme .env.
        extra="ignore",
    )

    # --- TMDB ---
    # Vide par defaut : l'API doit fonctionner sans cle (titres sans affiches).
    # C'est la cle v3 ("API Key"), passee en parametre d'URL, pas le token v4.
    tmdb_api_key: str = ""
    tmdb_base_url: str = "https://api.themoviedb.org/3"
    # tailles possibles : w200, w500, w780, original
    tmdb_image_base: str = "https://image.tmdb.org/t/p/w500"
    tmdb_timeout: float = 10.0
    # nombre d'affiches gardees en memoire (cache LRU du client TMDB)
    tmdb_cache_size: int = 2048

    # --- Seuils Apriori ---
    # Partages par le pipeline (valeurs par defaut de ses arguments) et par
    # l'API (filtrage a la volee), pour qu'un seul reglage fasse foi.
    # min_support a 0.03 et non 0.2 comme le notebook de reference : la matrice
    # utilisateurs x films est creuse (~11 % de cases a True), aucun film n'est
    # aime par 20 % des utilisateurs.
    min_support: float = 0.03
    min_confidence: float = 0.3
    min_lift: float = 1.0  # 1.0 = on jette les correlations negatives
    top_n: int = 10  # nombre de recommandations par defaut

    # --- Artifacts ---
    artifacts_dir: Path = BASE_DIR / "artifacts"
    rules_file: str = "rules.parquet"
    catalog_file: str = "catalog.parquet"

    # --- API ---
    app_name: str = "Video Recommender API"
    # ["*"] convient en developpement. A restreindre au domaine du front avant
    # une mise en ligne.
    cors_origins: list[str] = ["*"]

    @property
    def rules_path(self) -> Path:
        """Chemin complet du fichier de regles (dossier + nom)."""
        return self.artifacts_dir / self.rules_file

    @property
    def catalog_path(self) -> Path:
        """Chemin complet du fichier catalogue."""
        return self.artifacts_dir / self.catalog_file


@lru_cache
def get_settings() -> Settings:
    """Instance unique des reglages.

    lru_cache garantit que .env n'est lu qu'une fois, et permet d'injecter des
    reglages de test via get_settings.cache_clear().
    """
    return Settings()


# Importe directement par les autres modules : `from app.config import settings`
settings = get_settings()
