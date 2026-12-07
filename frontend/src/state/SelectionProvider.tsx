import { type ReactNode, useCallback, useEffect, useMemo, useState } from 'react'

import { MAX_SELECTION, SelectionContext, type SelectionValue } from '@/state/selection-context'
import type { Movie } from '@/types/api'

const STORAGE_KEY = 'cinelink:selection'

/** Relit la selection sauvegardee. Toute donnee illisible ou corrompue donne une liste vide. */
function loadSelection(): Movie[] {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]')
    if (!Array.isArray(parsed)) return []
    return parsed
      .filter(
        (item): item is Movie =>
          typeof item === 'object' &&
          item !== null &&
          typeof item.movie_id === 'number' &&
          typeof item.title === 'string' &&
          Array.isArray(item.genres),
      )
      .slice(0, MAX_SELECTION)
  } catch {
    return [] // stockage desactive (navigation privee) ou JSON invalide
  }
}

/**
 * Garde la liste des films choisis et la sauvegarde dans le navigateur
 * (localStorage) : un rechargement de page ne fait pas perdre la selection.
 */
export function SelectionProvider({ children }: { children: ReactNode }) {
  // useState(fonction) : loadSelection ne s'execute qu'au premier rendu
  const [selected, setSelected] = useState<Movie[]>(loadSelection)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(selected))
    } catch {
      // stockage plein ou interdit : la selection marche quand meme, sans sauvegarde
    }
  }, [selected])

  const toggle = useCallback((movie: Movie) => {
    setSelected((current) => {
      if (current.some((m) => m.movie_id === movie.movie_id)) {
        return current.filter((m) => m.movie_id !== movie.movie_id)
      }
      return current.length >= MAX_SELECTION ? current : [...current, movie]
    })
  }, [])

  const remove = useCallback((movieId: number) => {
    setSelected((current) => current.filter((m) => m.movie_id !== movieId))
  }, [])

  const clear = useCallback(() => setSelected([]), [])

  // useMemo : un nouvel objet seulement quand la selection change, sinon
  // tous les composants abonnes se re-rendraient a chaque rendu du Provider
  const value = useMemo<SelectionValue>(() => {
    const ids = new Set(selected.map((m) => m.movie_id))
    return {
      selected,
      isFull: selected.length >= MAX_SELECTION,
      isSelected: (movieId) => ids.has(movieId),
      toggle,
      remove,
      clear,
    }
  }, [selected, toggle, remove, clear])

  return <SelectionContext.Provider value={value}>{children}</SelectionContext.Provider>
}
