import { Link } from 'react-router'

import { recommend } from '@/api/endpoints'
import { RecommendationRow } from '@/components/RecommendationRow'
import { ErrorMessage } from '@/components/StatusMessage'
import { useAsync } from '@/hooks/useAsync'
import { splitTitle } from '@/lib/format'
import { useSelection } from '@/state/selection-context'

const TOP_N = 12

/** Les recommandations pour les films choisis (POST /recommend), chacune avec sa regle. */
export function RecommendationsPage() {
  const { selected } = useSelection()
  const ids = selected.map((m) => m.movie_id)

  // Cle stable "1,356,318" : la requete ne repart que si la selection change
  const recs = useAsync(
    (signal) =>
      ids.length > 0
        ? recommend({ movie_ids: ids, top_n: TOP_N }, signal)
        : Promise.resolve(null),
    [ids.join(',')],
  )

  if (selected.length === 0) {
    return (
      <section className="max-w-xl space-y-4">
        <h1 className="font-marquee text-4xl text-brass-light">Your recommendations</h1>
        <p className="leading-relaxed text-dust">
          You haven’t picked any films yet. Pick a few you love on the home page, and each
          recommendation here will show the films that led to it.
        </p>
        <Link
          to="/"
          className="inline-block border border-brass px-5 py-2.5 text-brass transition-colors hover:bg-brass hover:text-velvet focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brass"
        >
          Pick films
        </Link>
      </section>
    )
  }

  // Les antecedents d'une regle sont toujours parmi les films choisis :
  // la selection suffit pour afficher leurs titres, sans autre appel a l'API
  const namesById = new Map(selected.map((m) => [m.movie_id, splitTitle(m.title).name]))

  return (
    <div className="space-y-10">
      <header className="space-y-4">
        <h1 className="font-marquee text-4xl text-brass-light sm:text-5xl">Your recommendations</h1>
        <p className="text-dust">
          Based on{' '}
          {selected.map((m, i) => (
            <span key={m.movie_id}>
              {i > 0 && (i === selected.length - 1 ? ' and ' : ', ')}
              <span className="text-ivory">{namesById.get(m.movie_id)}</span>
            </span>
          ))}
          .{' '}
          <Link
            to="/"
            className="text-brass underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-brass"
          >
            Change your picks
          </Link>
        </p>
      </header>

      {recs.status === 'loading' && (
        <ol aria-busy="true" className="space-y-4">
          {Array.from({ length: 4 }, (_, i) => (
            <li key={i} className="h-32 animate-pulse rounded-sm bg-velvet-raised" />
          ))}
        </ol>
      )}

      {recs.status === 'error' && <ErrorMessage error={recs.error} />}

      {recs.status === 'success' && recs.data && (
        <>
          {recs.data.fallback_used && (
            <p className="max-w-prose border-l-2 border-brass/50 bg-velvet-raised px-5 py-4 leading-relaxed text-ivory/90">
              No association rule matches your picks: they are loved by too few of the 600
              MovieLens viewers. These suggestions come from the same genres instead. Pick
              well-known films for rule-based results.
            </p>
          )}

          {recs.data.items.length === 0 ? (
            <p className="text-dust">No recommendations came back for these picks.</p>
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

          <details className="max-w-prose border-t border-brass/15 pt-6 text-dust">
            <summary className="cursor-pointer text-ivory focus-visible:outline-2 focus-visible:outline-brass">
              How to read these numbers
            </summary>
            <dl className="mt-4 space-y-3 leading-relaxed">
              <div>
                <dt className="font-medium text-ivory">Confidence</dt>
                <dd>
                  Among viewers who loved your films, the share who also loved the suggested one.
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ivory">Lift</dt>
                <dd>
                  How much more likely that is than for any viewer. Above 1, the films are linked;
                  at 1, the link is chance.
                </dd>
              </div>
              <div>
                <dt className="font-medium text-ivory">Support</dt>
                <dd>The share of all viewers who loved every film in the rule.</dd>
              </div>
            </dl>
          </details>
        </>
      )}
    </div>
  )
}
