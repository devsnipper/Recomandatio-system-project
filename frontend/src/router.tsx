import { createBrowserRouter } from 'react-router'

import { Layout } from '@/components/layout/Layout'
import { ExplorePage } from '@/pages/ExplorePage'
import { HomePage } from '@/pages/HomePage'
import { MovieDetailPage } from '@/pages/MovieDetailPage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { RecommendationsPage } from '@/pages/RecommendationsPage'

/**
 * La carte du site : quelle URL affiche quelle page.
 * Toutes les pages sont "enfants" de Layout, qui les affiche dans son <Outlet />.
 */
export const router = createBrowserRouter([
  {
    path: '/',
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'recommendations', element: <RecommendationsPage /> },
      { path: 'movies/:movieId', element: <MovieDetailPage /> },
      { path: 'explore', element: <ExplorePage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
