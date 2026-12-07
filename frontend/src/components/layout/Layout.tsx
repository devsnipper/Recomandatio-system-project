import { NavLink, Outlet, useLocation } from 'react-router'

import { ApiStatus } from '@/components/ApiStatus'
import { SelectionTray } from '@/components/SelectionTray'
import { useSelection } from '@/state/selection-context'

const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/recommendations', label: 'Recommendations' },
  { to: '/explore', label: 'Explore' },
]

/** Le cadre commun a toutes les pages : en-tete, puis la page courante (<Outlet />) */
export function Layout() {
  const { pathname } = useLocation()
  const { selected } = useSelection()
  // La barre de selection mene aux recommandations : inutile sur cette page-la
  const showTray = selected.length > 0 && pathname !== '/recommendations'

  return (
    <div className="min-h-screen bg-velvet text-ivory">
      <header className="border-b border-brass/20">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-10 gap-y-3 px-5 py-4">
          <NavLink
            to="/"
            className="font-marquee text-2xl text-brass focus-visible:outline-2 focus-visible:outline-brass"
          >
            CineLink
          </NavLink>

          <nav aria-label="Main" className="flex gap-6 text-[15px]">
            {NAV_ITEMS.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `border-b py-1 transition-colors focus-visible:outline-2 focus-visible:outline-brass ${
                    isActive
                      ? 'border-brass text-ivory'
                      : 'border-transparent text-dust hover:text-ivory'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>

          <div className="ml-auto">
            <ApiStatus />
          </div>
        </div>
      </header>

      {/* marge basse quand la barre est la, pour qu'elle ne cache pas le bas de la page */}
      <main className={`mx-auto max-w-6xl px-5 py-10 ${showTray ? 'pb-40' : ''}`}>
        <Outlet />
      </main>

      {showTray && <SelectionTray />}
    </div>
  )
}
