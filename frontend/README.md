# Front-end — CineLink

Interface React du système de recommandation Apriori. Elle consomme l'API
FastAPI décrite dans le `README.md` à la racine du dépôt.

## Stack

| Outil | Rôle |
| --- | --- |
| Vite | serveur de développement et build |
| React 19 + TypeScript | interface et typage du contrat d'API |
| React Router | navigation entre les pages |
| Tailwind CSS v4 | styles (couleurs et polices dans `src/index.css`) |
| Fontsource | polices Limelight et Jost, hébergées avec le site |

## Lancer en local

Le back-end doit tourner (voir le README racine) :

```bash
# terminal 1, à la racine du dépôt
uvicorn app.main:app --reload

# terminal 2
cd frontend
npm install
npm run dev          # http://localhost:5173
```

L'URL de l'API se règle dans `.env.local` (copier `.env.example`).

## Structure

```
src/
  main.tsx              point d'entrée : monte React dans index.html
  router.tsx            la carte URL -> page
  types/api.ts          miroir TypeScript de app/schemas.py
  api/
    client.ts           le seul fichier qui fait du HTTP (fetch + erreurs)
    endpoints.ts        une fonction par route du back-end
  hooks/useAsync.ts     chargement / erreur / succès + annulation des requêtes
  lib/format.ts         petites fonctions de mise en forme
  components/           briques réutilisables (affiche, carte de film, statut API)
    layout/Layout.tsx   en-tête + zone de page commune
  pages/                une page = une route
```

## Scripts

| Commande | Effet |
| --- | --- |
| `npm run dev` | serveur de développement avec rechargement à chaud |
| `npm run build` | vérification TypeScript puis build de production dans `dist/` |
| `npm run lint` | analyse statique (oxlint) |
| `npm run preview` | sert le build de production en local |
