/**
 * Le contrat d'interface avec le back-end.
 *
 * Chaque type est le miroir exact d'un modele Pydantic de app/schemas.py.
 * Si le back-end change un champ, c'est ICI qu'on le reporte, et TypeScript
 * signale alors tous les endroits du front qui doivent suivre.
 */

/** app/schemas.py -> Movie */
export interface Movie {
  movie_id: number
  title: string
  genres: string[]
  tmdb_id: number | null
  /** null sans cle TMDB : le front affiche une image de remplacement */
  poster_url: string | null
  overview: string | null
}

/** app/schemas.py -> CatalogPage */
export interface CatalogPage {
  /** nombre total de films AVANT pagination */
  total: number
  page: number
  page_size: number
  items: Movie[]
}

/** app/schemas.py -> RecommendRequest (corps de POST /recommend) */
export interface RecommendRequest {
  movie_ids: number[]
  top_n?: number
  min_confidence?: number
  min_lift?: number
  with_posters?: boolean
}

/** D'ou vient une recommandation : une regle Apriori ou le repli */
export type RecommendationSource = 'apriori' | 'genre' | 'popular'

/** app/schemas.py -> Recommendation */
export interface Recommendation {
  movie: Movie
  score: number
  /** null quand source !== 'apriori' (aucune regle impliquee) */
  confidence: number | null
  lift: number | null
  support: number | null
  /** les films de l'utilisateur qui ont declenche la regle : le "parce que" */
  matched_antecedent: number[]
  source: RecommendationSource
}

/** app/schemas.py -> RecommendResponse */
export interface RecommendResponse {
  seeds: number[]
  count: number
  /** true = aucune regle n'a repondu, resultats par genre ou popularite */
  fallback_used: boolean
  items: Recommendation[]
}

/** app/schemas.py -> HealthResponse */
export interface HealthResponse {
  status: 'ok' | 'degraded'
  rules_loaded: number
  catalog_size: number
  tmdb_configured: boolean
}
