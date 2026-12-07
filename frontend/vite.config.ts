import { fileURLToPath } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    // "@/api/client" au lieu de "../../api/client" : les imports ne cassent
    // plus quand on deplace un fichier.
    // fileURLToPath (et pas URL.pathname) : sous Windows, pathname donne
    // "/C:/..." et l'alias ne marche plus.
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
})
