import { createContext, useContext } from 'react'

import type { Movie } from '@/types/api'

/** Au-dela, l'interface devient illisible et les regles (3 films max) n'en profitent plus */
export const MAX_SELECTION = 10

export interface SelectionValue {
  selected: Movie[]
  isFull: boolean
  isSelected: (movieId: number) => boolean
  toggle: (movie: Movie) => void
  remove: (movieId: number) => void
  clear: () => void
}

/**
 * Le "Context" React : un canal qui rend la selection accessible a n'importe
 * quel composant, sans la passer de parent en enfant (le "prop drilling").
 */
export const SelectionContext = createContext<SelectionValue | null>(null)

export function useSelection(): SelectionValue {
  const value = useContext(SelectionContext)
  if (!value) {
    // Erreur de programmation : le composant n'est pas sous <SelectionProvider>
    throw new Error('useSelection must be used inside <SelectionProvider>')
  }
  return value
}
