import { Link } from 'react-router'

import { MoviePoster } from '@/components/MoviePoster'
import { PickButton } from '@/components/PickButton'
import { formatList, formatPercent, splitTitle } from '@/lib/format'
import type { Recommendation } from '@/types/api'

interface RecommendationRowProps {
  rank: number
  item: Recommendation
  /** movie_id -> nom lisible, pour traduire matched_antecedent en titres */
  namesById: Map<number, string>
}

/**
 * Une recommandation et sa justification.
 * La regle Apriori {A, B} => {C} devient une phrase :
 * "Of the viewers who loved A and B, 41% also loved C, 4.4 times the usual rate."
 */
export function RecommendationRow({ rank, item, namesById }: RecommendationRowProps) {
  const { name, year } = splitTitle(item.movie.title)
  const because = item.matched_antecedent.map((id) => namesById.get(id) ?? `film #${id}`)
  // null quand la recommandation ne vient pas d'une regle (repli par genre ou popularite)
  const rule =
    item.source === 'apriori' && item.confidence !== null && item.lift !== null && because.length > 0
      ? { confidence: item.confidence, lift: item.lift }
      : null

  return (
    <li className="unroll grid grid-cols-[2.5rem_4.5rem_1fr] gap-x-4 gap-y-3 border-t border-brass/15 py-6 sm:grid-cols-[3rem_6rem_1fr_auto] sm:gap-x-6">
      <span className="font-marquee text-3xl leading-none text-brass" aria-label={`Rank ${rank}`}>
        {rank}
      </span>

      <Link
        to={`/movies/${item.movie.movie_id}`}
        tabIndex={-1}
        aria-hidden="true"
        className="block"
      >
        <MoviePoster movie={item.movie} size="sm" className="ring-1 ring-white/5" />
      </Link>

      <div className="min-w-0 space-y-2">
        <h3 className="text-xl font-medium leading-snug">
          <Link
            to={`/movies/${item.movie.movie_id}`}
            className="text-ivory hover:text-brass-light focus-visible:outline-2 focus-visible:outline-brass"
          >
            {name}
          </Link>
          {year && <span className="ml-2 text-base font-normal text-dust">{year}</span>}
        </h3>

        {rule ? (
          <>
            <p className="max-w-prose leading-relaxed text-ivory/90">
              Of the viewers who loved <strong className="font-medium text-brass-light">{formatList(because)}</strong>,{' '}
              {formatPercent(rule.confidence)} also loved {name}, {rule.lift.toFixed(1)} times the
              usual rate.
            </p>
            <ConfidenceMeter value={rule.confidence} />
            <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-dust">
              <Stat label="Confidence" value={formatPercent(rule.confidence)} />
              <Stat label="Lift" value={`${rule.lift.toFixed(2)}×`} />
              {item.support !== null && (
                <Stat label="Support" value={`${(item.support * 100).toFixed(1)}%`} />
              )}
            </dl>
          </>
        ) : (
          <p className="max-w-prose text-dust">
            {item.source === 'genre'
              ? `Same genres: ${item.movie.genres.slice(0, 3).join(', ')}.`
              : 'One of the most rated films on MovieLens.'}
          </p>
        )}
      </div>

      <div className="col-start-3 sm:col-start-4 sm:row-start-1">
        <PickButton movie={item.movie} />
      </div>
    </li>
  )
}

function ConfidenceMeter({ value }: { value: number }) {
  return (
    <div
      role="meter"
      aria-label="Confidence"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(value * 100)}
      className="h-1.5 max-w-xs overflow-hidden rounded-full bg-white/10"
    >
      <div className="h-full rounded-full bg-brass" style={{ width: `${value * 100}%` }} />
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-1.5">
      <dt>{label}</dt>
      <dd className="font-medium text-ivory">{value}</dd>
    </div>
  )
}
