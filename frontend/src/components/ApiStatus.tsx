import { getHealth } from '@/api/endpoints'
import { useAsync } from '@/hooks/useAsync'

/** Voyant dans l'en-tete : le premier reflexe quand "rien ne s'affiche" */
export function ApiStatus() {
  const health = useAsync((signal) => getHealth(signal), [])

  let color = 'bg-dust'
  let label = 'Connecting…'
  let title = ''

  if (health.status === 'error') {
    color = 'bg-red-500'
    label = 'API offline'
    title = health.error.message
  } else if (health.status === 'success') {
    const { status, rules_loaded, catalog_size } = health.data
    color = status === 'ok' ? 'bg-emerald-400' : 'bg-amber-400'
    label = status === 'ok' ? 'API connected' : 'API degraded'
    title = `${rules_loaded.toLocaleString('en-US')} rules, ${catalog_size.toLocaleString('en-US')} films`
  }

  return (
    <span className="flex items-center gap-2 text-sm text-dust" title={title}>
      <span className={`size-2 rounded-full ${color}`} aria-hidden="true" />
      {label}
    </span>
  )
}
