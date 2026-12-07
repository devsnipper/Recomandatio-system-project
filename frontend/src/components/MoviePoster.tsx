import { splitTitle } from '@/lib/format'
import type { Movie } from '@/types/api'

interface MoviePosterProps {
  movie: Pick<Movie, 'title' | 'poster_url'>
  className?: string
  /** "sm" pour les petites affiches (liste de recommandations) : titre plus petit */
  size?: 'sm' | 'md'
}

/**
 * Affiche du film. Sans cle TMDB (poster_url === null), on dessine une affiche
 * "programme de cinema" : fond velours, filet dore, titre en lettres d'enseigne.
 */
export function MoviePoster({ movie, className = '', size = 'md' }: MoviePosterProps) {
  const base = `aspect-[2/3] w-full rounded-sm ${className}`

  if (movie.poster_url) {
    return (
      <img
        src={movie.poster_url}
        alt={`Poster for ${movie.title}`}
        loading="lazy"
        className={`${base} object-cover`}
      />
    )
  }

  const { name, year } = splitTitle(movie.title)
  return (
    <div
      role="img"
      aria-label={`No poster available for ${movie.title}`}
      className={`${base} bg-gradient-to-b from-velvet-raised to-curtain/60 p-2`}
    >
      <div className={`flex h-full flex-col items-center justify-center border border-brass/40 text-center ${size === 'sm' ? 'gap-1.5 px-1.5' : 'gap-3 px-3'}`}>
        {/* overflow-wrap: anywhere = un mot trop long passe a la ligne au lieu de deborder */}
        <span
          className={`line-clamp-4 font-marquee leading-tight text-brass-light [overflow-wrap:anywhere] ${size === 'sm' ? 'text-xs' : 'text-lg'}`}
        >
          {name}
        </span>
        {year && size === 'md' && <span className="text-xs tracking-widest text-dust">{year}</span>}
      </div>
    </div>
  )
}
