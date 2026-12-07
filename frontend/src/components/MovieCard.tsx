import { Link } from 'react-router'

import { MoviePoster } from '@/components/MoviePoster'
import { PickButton } from '@/components/PickButton'
import { splitTitle } from '@/lib/format'
import { useSelection } from '@/state/selection-context'
import type { Movie } from '@/types/api'

/**
 * Le lien (vers la fiche) et le bouton (choisir) sont FRERES, pas imbriques :
 * un bouton a l'interieur d'un lien est du HTML invalide, et le clic
 * declencherait les deux actions a la fois.
 */
export function MovieCard({ movie }: { movie: Movie }) {
  const { isSelected } = useSelection()
  const picked = isSelected(movie.movie_id)
  const { name, year } = splitTitle(movie.title)

  return (
    <article className="unroll group relative">
      <Link
        to={`/movies/${movie.movie_id}`}
        className="block focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-brass"
      >
        <MoviePoster
          movie={movie}
          className={`transition-shadow ${
            picked ? 'ring-2 ring-brass' : 'ring-1 ring-white/5 group-hover:ring-brass/70'
          }`}
        />
        <h3 className="mt-3 line-clamp-2 font-medium leading-snug text-ivory">{name}</h3>
        <p className="mt-0.5 text-sm text-dust">
          {year}
          {year && movie.genres.length > 0 && ', '}
          {movie.genres.slice(0, 2).join(', ')}
        </p>
      </Link>
      <PickButton movie={movie} className="absolute right-2 top-2" />
    </article>
  )
}
