import { Link } from 'react-router'

import { CloseIcon } from '@/components/icons'
import { splitTitle } from '@/lib/format'
import { MAX_SELECTION, useSelection } from '@/state/selection-context'

/**
 * Barre fixee en bas de l'ecran : ce que l'utilisateur a choisi, et l'action suivante.
 * Layout ne l'affiche que s'il y a au moins un film choisi.
 */
export function SelectionTray() {
  const { selected, remove, clear } = useSelection()

  return (
    <aside
      aria-label="Your picks"
      className="tray fixed inset-x-0 bottom-0 z-20 border-t border-brass/30 bg-velvet-raised/95 backdrop-blur"
    >
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-3 px-5 py-4">
        <p className="shrink-0 text-sm text-dust">
          <span className="font-medium text-ivory">
            {selected.length} {selected.length === 1 ? 'film' : 'films'}
          </span>{' '}
          picked (up to {MAX_SELECTION})
        </p>

        <ul className="flex min-w-0 flex-1 gap-2 overflow-x-auto">
          {selected.map((movie) => {
            const { name } = splitTitle(movie.title)
            return (
              <li key={movie.movie_id} className="shrink-0">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-brass/40 py-1 pl-3 pr-1 text-sm">
                  {name}
                  <button
                    type="button"
                    onClick={() => remove(movie.movie_id)}
                    aria-label={`Remove ${name}`}
                    className="grid size-6 place-items-center rounded-full text-dust hover:bg-white/10 hover:text-ivory focus-visible:outline-2 focus-visible:outline-brass"
                  >
                    <CloseIcon />
                  </button>
                </span>
              </li>
            )
          })}
        </ul>

        <div className="flex shrink-0 items-center gap-4">
          <button
            type="button"
            onClick={clear}
            className="text-sm text-dust underline-offset-4 hover:text-ivory hover:underline focus-visible:outline-2 focus-visible:outline-brass"
          >
            Clear
          </button>
          <Link
            to="/recommendations"
            className="bg-brass px-5 py-2.5 font-medium text-velvet transition-colors hover:bg-brass-light focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brass"
          >
            Get recommendations
          </Link>
        </div>
      </div>
    </aside>
  )
}
