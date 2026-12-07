import { useEffect, useState } from 'react'

/**
 * Renvoie `value`, mais seulement apres `delayMs` sans changement.
 * Taper "matrix" lance 1 requete au lieu de 6 (une par lettre).
 */
export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value)

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs)
    return () => clearTimeout(timer) // une nouvelle frappe annule l'attente en cours
  }, [value, delayMs])

  return debounced
}
