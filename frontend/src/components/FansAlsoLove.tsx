import { recommendForMovie } from '@/api/endpoints'
import { RecommendationRow } from '@/components/RecommendationRow'
import { ErrorMessage } from '@/components/StatusMessage'
import { useAsync } from '@/hooks/useAsync'

const TOP_N = 6

interface FansAlsoLoveProps {
  movieId: number
  /** nom lisible du film, deja calcule par la page */
  name: string
}

/**
 * "People who love X also love" : les regles dont l'antecedent contient ce film
 * (GET /recommend/{id}). Composant separe : la fiche du film s'affiche tout de
 * suite, et cette section gere son propre chargement en dessous.
 */
export function FansAlsoLove({ movieId, name }: FansAlsoLoveProps) {
  const recs = useAsync((signal) => recommendForMovie(movieId, TOP_N, signal), [movieId])
  // Un seul film de depart : l'antecedent de chaque regle est ce film
  const namesById = new Map([[movieId, name]])

  return (
    <section className="space-y-6" aria-labelledby="fans-also-love">
      <h2 id="fans-also-love" className="font-marquee text-3xl text-brass">
        People who love {name} also love
      </h2>

      {recs.status === 'loading' && (
        <ol aria-busy="true" className="space-y-4">
          {Array.from({ length: 3 }, (_, i) => (
            <li key={i} className="h-32 animate-pulse rounded-sm bg-velvet-raised" />
          ))}
        </ol>
      )}

      {recs.status === 'error' && <ErrorMessage error={recs.error} />}

      {recs.status === 'success' && (
        <>
          {recs.data.fallback_used && (
            <p className="max-w-prose border-l-2 border-brass/50 bg-velvet-raised px-5 py-4 leading-relaxed text-ivory/90">
              Too few MovieLens viewers loved {name} for an association rule to form. These films
              share its genres instead.
            </p>
          )}
          {recs.data.items.length === 0 ? (
            <p className="text-dust">No related films were found for {name}.</p>
          ) : (
            <ol>
              {recs.data.items.map((item, index) => (
                <RecommendationRow
                  key={item.movie.movie_id}
                  rank={index + 1}
                  item={item}
                  namesById={namesById}
                />
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  )
}
