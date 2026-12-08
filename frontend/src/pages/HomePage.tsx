import { useState } from 'react'

import { listMovies, searchMovies } from '@/api/endpoints'
import { MovieCard } from '@/components/MovieCard'
import { SearchBar } from '@/components/SearchBar'
import { ErrorMessage, MovieGridSkeleton } from '@/components/StatusMessage'
import { useAsync } from '@/hooks/useAsync'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { toSearchQuery } from '@/lib/format'
import type { Movie } from '@/types/api'

/** En dessous, la recherche rendrait presque tout le catalogue : on garde les films populaires */
const MIN_QUERY_LENGTH = 2

/**
 * Accueil : l'utilisateur cherche et choisit les films qu'il aime.
 * Sans recherche : les films les plus notes. Avec recherche : les resultats.
 */
export function HomePage() {
  const [query, setQuery] = useState('')
  const debouncedQuery = useDebouncedValue(query.trim(), 300)
  const apiQuery = toSearchQuery(debouncedQuery)
  const isSearching = apiQuery.length >= MIN_QUERY_LENGTH

  const movies = useAsync<Movie[]>(
    (signal) =>
      isSearching
        ? searchMovies(apiQuery, 24, signal)
        : listMovies({ pageSize: 24, withPosters: true }, signal).then((page) => page.items),
    [isSearching ? apiQuery : ''],
  )

  return (
    <div className="space-y-16">
      <section className="space-y-6">
        <div className="marquee p-[22px]">
          <div className="bg-velvet px-6 py-12 text-center sm:py-16">
            <h1 className="font-marquee text-4xl leading-tight text-brass-light sm:text-6xl">
              Films that go together
            </h1>
          </div>
        </div>
        <p className="mx-auto max-w-xl text-center text-lg leading-relaxed text-dust">
          CineLink studies 100,000 ratings to find the films the same people love, then shows you
          the rule behind every suggestion.
        </p>
      </section>

      <section className="space-y-8">
        <div className="space-y-3">
          <h2 className="font-marquee text-3xl text-brass">Pick the films you love</h2>
          <p className="max-w-xl text-dust">
            Choose a few with the + button. CineLink then looks for the films their fans also love.
          </p>
        </div>

        <SearchBar value={query} onChange={setQuery} />

        <div className="space-y-6">
          <h3 className="text-lg text-ivory">
            {isSearching ? `Titles matching “${debouncedQuery}”` : 'Most rated films'}
          </h3>

          {movies.status === 'loading' && <MovieGridSkeleton count={12} />}
          {movies.status === 'error' && <ErrorMessage error={movies.error} />}
          {movies.status === 'success' && movies.data.length === 0 && (
            <p className="text-dust">
              No title contains “{debouncedQuery}”. Titles are in English, as on MovieLens: try
              “Amelie” or “The Lion King”.
            </p>
          )}
          {movies.status === 'success' && movies.data.length > 0 && (
            <div className="grid grid-cols-2 gap-x-5 gap-y-8 sm:grid-cols-4 lg:grid-cols-6">
              {movies.data.map((movie) => (
                <MovieCard key={movie.movie_id} movie={movie} />
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
