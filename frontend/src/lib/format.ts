/**
 * Separe le titre et l'annee, et remet l'article a sa place.
 * MovieLens range les titres comme une bibliotheque :
 *   "Matrix, The (1999)" -> { name: "The Matrix", year: "1999" }
 */
export function splitTitle(title: string): { name: string; year: string | null } {
  const match = /^(.*)\s\((\d{4})\)\s*$/.exec(title)
  const raw = match ? match[1] : title
  const year = match ? match[2] : null

  const article = /^(.*), (The|A|An)$/.exec(raw)
  const name = article ? `${article[2]} ${article[1]}` : raw
  return { name, year }
}

const listFormat = new Intl.ListFormat('en', { style: 'long', type: 'conjunction' })

/** ["A", "B", "C"] -> "A, B, and C" (regles de l'anglais gerees par le navigateur) */
export function formatList(items: string[]): string {
  return listFormat.format(items)
}

/** 0.4129 -> "41%" */
export function formatPercent(value: number): string {
  return `${Math.round(value * 100)}%`
}

/**
 * Prepare une recherche pour l'API. MovieLens ecrit "Matrix, The" : chercher
 * "The Matrix" ne trouverait rien. On retire donc l'article de debut.
 *   "The Matrix" -> "Matrix"
 */
export function toSearchQuery(input: string): string {
  return input.trim().replace(/^(the|a|an)\s+/i, '')
}
