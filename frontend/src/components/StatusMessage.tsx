import { ApiError } from '@/api/client'

/** Grille "squelette" affichee pendant le chargement, a la place d'un spinner */
export function MovieGridSkeleton({ count = 12 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-x-5 gap-y-8 sm:grid-cols-4 lg:grid-cols-6" aria-busy="true">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="aspect-[2/3] animate-pulse rounded-sm bg-velvet-raised" />
      ))}
    </div>
  )
}

/** Message d'erreur lisible, avec la marche a suivre selon le code HTTP */
export function ErrorMessage({ error }: { error: Error }) {
  let hint = ''
  if (error instanceof ApiError) {
    if (error.status === 0) hint = 'Start the back-end: uvicorn app.main:app --reload'
    if (error.status === 503) hint = 'Generate the rules: python -m pipeline.train_apriori'
  }

  return (
    <div role="alert" className="border-l-2 border-red-400 bg-red-950/40 px-5 py-4">
      <p className="font-medium text-red-100">{error.message}</p>
      {hint && <p className="mt-1 text-sm text-red-200/80">{hint}</p>}
    </div>
  )
}
