/**
 * Une fonction par route du back-end (voir le tableau "Endpoints" du README).
 *
 * Les composants importent ces fonctions et ne connaissent ni les URL ni le
 * format HTTP : si le back-end renomme une route, seul ce fichier change.
 */
import { request } from '@/api/client'
import type {
  CatalogPage,
  HealthResponse,
  Movie,
  RecommendRequest,
  RecommendResponse,
} from '@/types/api'

/** GET /health : etat du back-end (regles chargees, cle TMDB...) */
export function getHealth(signal?: AbortSignal) {
  return request<HealthResponse>('/health', { signal })
}

/** GET /videos : catalogue pagine, trie par popularite */
export function listMovies(
  params: { page?: number; pageSize?: number; q?: string; withPosters?: boolean } = {},
  signal?: AbortSignal,
) {
  return request<CatalogPage>('/videos', {
    signal,
    query: {
      page: params.page,
      page_size: params.pageSize,
      q: params.q,
      with_posters: params.withPosters,
    },
  })
}

/** GET /videos/search : recherche par titre */
export function searchMovies(q: string, limit = 20, signal?: AbortSignal) {
    return request<Movie[]>('/videos/search', { signal, query: { q, limit, with_posters: true } })
}

/** GET /videos/{id} : un film, avec son affiche */
export function getMovie(movieId: number, signal?: AbortSignal) {
  return request<Movie>(`/videos/${movieId}`, { signal })
}

/** POST /recommend : recommandations a partir de plusieurs films aimes */
export function recommend(body: RecommendRequest, signal?: AbortSignal) {
  return request<RecommendResponse>('/recommend', { method: 'POST', body, signal })
}

/** GET /recommend/{id} : recommandations a partir d'un seul film */
export function recommendForMovie(movieId: number, topN = 10, signal?: AbortSignal) {
  return request<RecommendResponse>(`/recommend/${movieId}`, { signal, query: { top_n: topN } })
}
