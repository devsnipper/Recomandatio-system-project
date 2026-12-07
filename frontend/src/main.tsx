import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router/dom'

import { router } from '@/router'
import { SelectionProvider } from '@/state/SelectionProvider'
import './index.css'

// Point d'entree : monte l'application React dans <div id="root"> (index.html)
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {/* Le Provider englobe tout le site : chaque page peut lire et modifier la selection */}
    <SelectionProvider>
      <RouterProvider router={router} />
    </SelectionProvider>
  </StrictMode>,
)
