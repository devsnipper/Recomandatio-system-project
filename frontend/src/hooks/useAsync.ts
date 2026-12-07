import { useEffect, useRef, useState } from 'react'

/**
 * Les trois etats possibles d'un appel a l'API.
 * Union "discriminee" : TypeScript sait que `data` n'existe que si
 * status === 'success', et refuse qu'on l'utilise avant.
 */
export type AsyncState<T> =
  | { status: 'loading' }
  | { status: 'error'; error: Error }
  | { status: 'success'; data: T }

const LOADING = { status: 'loading' } as const

/**
 * Lance `fn` au montage du composant et a chaque changement de `deps`.
 *
 * - `deps` ne doit contenir que des valeurs simples (nombres, textes, booleens) :
 *   elles servent de cle pour savoir quand relancer la requete.
 * - L'AbortController annule la requete precedente quand deps change ou quand
 *   le composant disparait : sans lui, une reponse lente pourrait ecraser une
 *   reponse plus recente (classique avec une recherche "a chaque frappe").
 * - L'etat "loading" est DEDUIT (le resultat stocke appartient-il a la cle
 *   courante ?) plutot que remis a zero dans l'effet : on evite ainsi un
 *   rendu supplementaire a chaque changement.
 */
export function useAsync<T>(
  fn: (signal: AbortSignal) => Promise<T>,
  deps: ReadonlyArray<string | number | boolean | null | undefined>,
): AsyncState<T> {
  const key = JSON.stringify(deps)
  const [result, setResult] = useState<{ key: string; state: AsyncState<T> } | null>(null)

  // Toujours la derniere version de fn, sans en faire une dependance de l'effet
  const fnRef = useRef(fn)
  useEffect(() => {
    fnRef.current = fn
  })

  useEffect(() => {
    const controller = new AbortController()

    fnRef.current(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ key, state: { status: 'success', data } })
      },
      (error: unknown) => {
        if (controller.signal.aborted) return // annulation volontaire, pas une erreur
        const err = error instanceof Error ? error : new Error(String(error))
        setResult({ key, state: { status: 'error', error: err } })
      },
    )

    return () => controller.abort()
  }, [key])

  return result?.key === key ? result.state : LOADING
}
