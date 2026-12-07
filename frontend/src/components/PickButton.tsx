import { CheckIcon, PlusIcon } from '@/components/icons'
import { splitTitle } from '@/lib/format'
import { useSelection } from '@/state/selection-context'
import type { Movie } from '@/types/api'

interface PickButtonProps {
  movie: Movie
  /** "icon" : rond sur l'affiche ; "full" : bouton avec texte (fiche du film) */
  variant?: 'icon' | 'full'
  className?: string
}

/** Ajoute ou retire un film de la selection. Le meme bouton partout = le meme comportement partout. */
export function PickButton({ movie, variant = 'icon', className = '' }: PickButtonProps) {
  const { isSelected, isFull, toggle } = useSelection()
  const picked = isSelected(movie.movie_id)
  const { name } = splitTitle(movie.title)
  const blocked = !picked && isFull

  const label = picked ? `Remove ${name} from your picks` : `Add ${name} to your picks`
  const colors = picked
    ? 'border-brass bg-brass text-velvet'
    : 'border-brass/60 bg-velvet/85 text-brass-light hover:border-brass hover:bg-velvet'
  const focus = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brass'

  if (variant === 'full') {
    return (
      <button
        type="button"
        aria-pressed={picked}
        disabled={blocked}
        title={blocked ? 'You can pick up to 10 films' : undefined}
        onClick={() => toggle(movie)}
        className={`inline-flex items-center gap-2 border px-5 py-2.5 transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${colors} ${focus} ${className}`}
      >
        {picked ? <CheckIcon /> : <PlusIcon />}
        {picked ? 'In your picks' : 'Add to your picks'}
      </button>
    )
  }

  return (
    <button
      type="button"
      aria-pressed={picked}
      aria-label={label}
      disabled={blocked}
      title={blocked ? 'You can pick up to 10 films' : label}
      onClick={() => toggle(movie)}
      className={`grid size-9 place-items-center rounded-full border transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${colors} ${focus} ${className}`}
    >
      {picked ? <CheckIcon /> : <PlusIcon />}
    </button>
  )
}
