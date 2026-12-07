/**
 * Partie "bonus data mining" : visualisations hors Apriori.
 *
 * Idees retenues (necessitent des routes back-end a ajouter) :
 *   - carte 2D des films par PCA
 *   - groupes de films par K-Means
 *   - evaluation : Apriori vs simple popularite
 */
export function ExplorePage() {
  return (
    <section className="max-w-xl space-y-4">
      <h1 className="font-marquee text-4xl text-brass-light">Explore the data</h1>
      <p className="leading-relaxed text-dust">
        A map of every film, the groups they fall into, and how well the recommendations hold up.
        This page is being built.
      </p>
    </section>
  )
}
