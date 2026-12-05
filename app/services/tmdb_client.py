"""Client TMDB asynchrone : affiches et resumes, avec cache en memoire.

Le catalogue fournit un tmdbId ; ce module le transforme en URL d'affiche :

    tmdbId 862  ->  GET api.themoviedb.org/3/movie/862?api_key=...
                ->  poster_path = "/uXDfjJ...jpg"
                ->  https://image.tmdb.org/t/p/w500/uXDfjJ...jpg

L'API ne renvoie que cette URL, jamais les octets de l'image : c'est le
navigateur qui la charge depuis le CDN de TMDB. La cle, elle, ne quitte jamais
le serveur.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict
from typing import Any

import httpx

from app.config import settings


class TMDBClient:
    """Thin async wrapper around the TMDB v3 API.

    Safe to use without an API key: every call degrades to ``None`` instead of
    raising, so the recommender still works with titles only.

    C'est une decision de conception, pas une facilite : une API de
    recommandation ne doit pas tomber parce qu'un service d'images tiers est
    indisponible. Sans cle, ou si TMDB repond 500, le front recoit
    poster_url: null et affiche ses propres images de remplacement.
    """

    def __init__(self, api_key: str | None = None) -> None:
        # api_key injectable pour les tests ; sinon on prend celle de la config
        self.api_key = api_key if api_key is not None else settings.tmdb_api_key
        self._client: httpx.AsyncClient | None = None
        # OrderedDict et non dict : il sait deplacer une cle a la fin, ce qui
        # permet d'implementer une eviction LRU (least recently used)
        self._cache: OrderedDict[int, dict[str, Any] | None] = OrderedDict()
        self._lock = asyncio.Lock()

    # --- lifecycle -----------------------------------------------------
    async def startup(self) -> None:
        """Ouvre le client HTTP. Appele par le lifespan de app/main.py.

        Un AsyncClient reutilise ses connexions TCP (keep-alive) : creer un
        client par appel couterait une poignee de main TLS a chaque affiche.
        """
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=settings.tmdb_base_url,
                timeout=settings.tmdb_timeout,
            )

    async def shutdown(self) -> None:
        """Ferme les connexions a l'extinction du serveur."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @property
    def configured(self) -> bool:
        """False quand TMDB_API_KEY est vide (cf. /health)."""
        return bool(self.api_key)

    # --- cache ---------------------------------------------------------
    def _cache_has(self, tmdb_id: int) -> bool:
        """Presence en cache, en marquant l'entree comme recemment utilisee."""
        if tmdb_id in self._cache:
            self._cache.move_to_end(tmdb_id)
            return True
        return False

    def _cache_put(self, tmdb_id: int, value: dict[str, Any] | None) -> None:
        """Ajoute au cache et evince les entrees les plus anciennes."""
        self._cache[tmdb_id] = value
        self._cache.move_to_end(tmdb_id)
        # last=False retire le PREMIER element, soit le moins recemment utilise
        while len(self._cache) > settings.tmdb_cache_size:
            self._cache.popitem(last=False)

    # --- api -----------------------------------------------------------
    async def get_movie(self, tmdb_id: int | None) -> dict[str, Any] | None:
        """Return ``{poster_url, overview, ...}`` for a TMDB id, or None.

        Une affiche de film ne change jamais : le cache evite de redemander
        Toy Story a chaque requete.
        """
        # sans id ou sans cle, inutile d'appeler quoi que ce soit
        if not tmdb_id or not self.configured:
            return None

        if self._cache_has(tmdb_id):
            return self._cache[tmdb_id]

        # filet de securite : si le lifespan n'a pas tourne (tests, notebook),
        # on ouvre le client a la demande
        await self.startup()
        assert self._client is not None

        try:
            resp = await self._client.get(
                f"/movie/{tmdb_id}", params={"api_key": self.api_key}
            )
            if resp.status_code != 200:
                # on met None en cache : un 404 ne changera pas au prochain
                # appel, autant ne pas le redemander
                self._cache_put(tmdb_id, None)
                return None
            data = resp.json()
        except httpx.HTTPError:
            # panne reseau ou timeout : on ne met PAS en cache, l'erreur est
            # probablement temporaire et un retry plus tard a du sens
            return None

        poster_path = data.get("poster_path")
        result = {
            "tmdb_id": tmdb_id,
            # TMDB renvoie un chemin relatif ("/abc.jpg") : c'est au client de
            # le prefixer par la base d'images et la taille voulue
            "poster_url": (
                f"{settings.tmdb_image_base}{poster_path}" if poster_path else None
            ),
            # "or None" : TMDB renvoie une chaine vide quand le resume manque
            "overview": data.get("overview") or None,
            "release_date": data.get("release_date") or None,
            "vote_average": data.get("vote_average"),
        }
        self._cache_put(tmdb_id, result)
        return result

    async def get_many(
        self, tmdb_ids: list[int | None]
    ) -> dict[int, dict[str, Any] | None]:
        """Fetch several movies concurrently, keyed by tmdb_id.

        Une page de catalogue, c'est 20 a 50 films. En sequentiel ce serait 20 a
        50 fois la latence TMDB ; gather() lance tous les appels en parallele et
        attend le plus lent.
        """
        ids = [i for i in tmdb_ids if i]  # on retire les None et les 0
        if not ids:
            return {}
        results = await asyncio.gather(*(self.get_movie(i) for i in ids))
        # gather preserve l'ordre des arguments : zip() est donc fiable
        return {i: r for i, r in zip(ids, results)}


# Instance unique partagee, comme le recommender : elle porte le cache et le
# client HTTP, qui n'ont de sens que mutualises.
tmdb_client = TMDBClient()
