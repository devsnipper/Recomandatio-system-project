import { Link, useParams } from 'react-router'

import { getMovie } from '@/api/endpoints'
import { FansAlsoLove } from '@/components/FansAlsoLove'
import { MoviePoster } from '@/components/MoviePoster'
import { PickButton } from '@/components/PickButton'
import { ErrorMessage } from '@/components/StatusMessage'
import { useAsync } from '@/hooks/useAsync'
import { splitTitle } from '@/lib/format'

/** Fiche d'un film (/movies/:movieId) : ses infos, puis les films que ses fans aiment aussi. */
export function MovieDetailPage() {
  // useParams lit la partie variable de l'URL : /movies/1 -> { movieId: "1" }
  const movieId = Number(useParams().movieId)
  const validId = Number.isInteger(movieId) && movieId > 0
  const movie = useAsync(
    (signal) => (validId ? getMovie(movieId, signal) : Promise.reject(new Error('This film ID is not valid.'))),
    [movieId],
  )

  if (movie.status === 'loading') {
    return <div className="h-96 animate-pulse rounded-sm bg-velvet-raised" aria-busy="true" />
  }
  if (movie.status === 'error') {
    return <ErrorMessage error={movie.error} />
  }

  const { name, year } = splitTitle(movie.data.title)
  return (
    <div className="space-y-16">
      <article className="grid gap-10 sm:grid-cols-[240px_1fr]">
        <MoviePoster movie={movie.data} />
        <div className="space-y-5">
          <Link
            to="/"
            className="text-sm text-dust hover:text-ivory focus-visible:outline-2 focus-visible:outline-brass"
          >
            Back to home
          </Link>
          <h1 className="font-marquee text-4xl leading-tight text-brass-light">{name}</h1>
          <p className="text-dust">
            {year && <span className="text-ivory">{year}</span>}
            {year && movie.data.genres.length > 0 && ', '}
            {movie.data.genres.join(', ')}
          </p>
          <PickButton movie={movie.data} variant="full" />
          {movie.data.overview && (
            <p className="max-w-prose leading-relaxed text-ivory/90">{movie.data.overview}</p>
          )}
        </div>
      </article>

      {/* key : en passant d'un film a un autre, la section repart de zero */}
      <FansAlsoLove key={movieId} movieId={movieId} name={name} />
    </div>
  )
}
