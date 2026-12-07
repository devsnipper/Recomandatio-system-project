/**
 * Le seul endroit du front qui parle HTTP.
 *
 * Les composants n'appellent jamais fetch() directement : ils passent par les
 * fonctions de endpoints.ts, qui passent par request(). Changer d'URL, ajouter
 * un en-tete ou gerer une erreur se fait donc ici, une seule fois.
 */

// import.meta.env : les variables VITE_* de .env, injectees par Vite au build.
// Seules celles prefixees par VITE_ sont visibles cote navigateur.
const API_URL = (import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')

/** Une erreur HTTP qui garde le code (404, 503...) pour que l'UI puisse reagir. */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type QueryValue = string | number | boolean | undefined

interface RequestOptions {
  method?: 'GET' | 'POST'
  query?: Record<string, QueryValue>
  body?: unknown
  signal?: AbortSignal
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', query, body, signal } = options

  const url = new URL(API_URL + path)
  // URLSearchParams encode les caracteres speciaux ("Toy Story (" -> "Toy+Story+%28")
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined) url.searchParams.set(key, String(value))
  }

  let response: Response
  try {
    response = await fetch(url, {
      method,
      signal,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (error) {
    // Une annulation volontaire (AbortController) n'est pas une panne : on la laisse remonter telle quelle
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    // fetch ne leve que si le serveur est injoignable (API eteinte, mauvais port, CORS)
    throw new ApiError(0, `Can't reach the API at ${API_URL}.`)
  }

  if (!response.ok) {
    // FastAPI renvoie {"detail": "..."} ; on le recupere si possible
    const detail = await response
      .json()
      .then((data: { detail?: unknown }) =>
        typeof data.detail === 'string' ? data.detail : undefined,
      )
      .catch(() => undefined)
    throw new ApiError(response.status, detail ?? `The API answered with HTTP ${response.status}.`)
  }

  return (await response.json()) as T
}
