"""Async TMDB client: poster + metadata lookup with an in-memory cache."""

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
    """

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.tmdb_api_key
        self._client: httpx.AsyncClient | None = None
        self._cache: OrderedDict[int, dict[str, Any] | None] = OrderedDict()
        self._lock = asyncio.Lock()

    # --- lifecycle -----------------------------------------------------
    async def startup(self) -> None:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=settings.tmdb_base_url,
                timeout=settings.tmdb_timeout,
            )

    async def shutdown(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    # --- cache ---------------------------------------------------------
    def _cache_has(self, tmdb_id: int) -> bool:
        if tmdb_id in self._cache:
            self._cache.move_to_end(tmdb_id)
            return True
        return False

    def _cache_put(self, tmdb_id: int, value: dict[str, Any] | None) -> None:
        self._cache[tmdb_id] = value
        self._cache.move_to_end(tmdb_id)
        while len(self._cache) > settings.tmdb_cache_size:
            self._cache.popitem(last=False)

    # --- api -----------------------------------------------------------
    async def get_movie(self, tmdb_id: int | None) -> dict[str, Any] | None:
        """Return ``{poster_url, overview, ...}`` for a TMDB id, or None."""
        if not tmdb_id or not self.configured:
            return None

        if self._cache_has(tmdb_id):
            return self._cache[tmdb_id]

        await self.startup()
        assert self._client is not None

        try:
            resp = await self._client.get(
                f"/movie/{tmdb_id}", params={"api_key": self.api_key}
            )
            if resp.status_code != 200:
                self._cache_put(tmdb_id, None)
                return None
            data = resp.json()
        except httpx.HTTPError:
            return None

        poster_path = data.get("poster_path")
        result = {
            "tmdb_id": tmdb_id,
            "poster_url": (
                f"{settings.tmdb_image_base}{poster_path}" if poster_path else None
            ),
            "overview": data.get("overview") or None,
            "release_date": data.get("release_date") or None,
            "vote_average": data.get("vote_average"),
        }
        self._cache_put(tmdb_id, result)
        return result

    async def get_many(
        self, tmdb_ids: list[int | None]
    ) -> dict[int, dict[str, Any] | None]:
        """Fetch several movies concurrently, keyed by tmdb_id."""
        ids = [i for i in tmdb_ids if i]
        if not ids:
            return {}
        results = await asyncio.gather(*(self.get_movie(i) for i in ids))
        return {i: r for i, r in zip(ids, results)}


tmdb_client = TMDBClient()
