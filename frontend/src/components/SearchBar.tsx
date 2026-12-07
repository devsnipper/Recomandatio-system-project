import { useId } from 'react'

import { CloseIcon } from '@/components/icons'

interface SearchBarProps {
  value: string
  onChange: (value: string) => void
}

/** Composant "controle" : il n'a pas d'etat propre, la page lui donne la valeur et recoit les changements */
export function SearchBar({ value, onChange }: SearchBarProps) {
  const inputId = useId()

  return (
    <div className="relative max-w-xl">
      <label htmlFor={inputId} className="sr-only">
        Search for a film by title
      </label>
      <input
        id={inputId}
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Search a title, like Toy Story"
        autoComplete="off"
        className="w-full border-b-2 border-brass/40 bg-transparent py-3 pr-10 text-xl text-ivory placeholder:text-dust/70 focus:border-brass focus:outline-none [&::-webkit-search-cancel-button]:hidden"
      />
      {value && (
        <button
          type="button"
          onClick={() => onChange('')}
          aria-label="Clear the search"
          className="absolute right-1 top-1/2 grid size-8 -translate-y-1/2 place-items-center text-dust hover:text-ivory focus-visible:outline-2 focus-visible:outline-brass"
        >
          <CloseIcon className="size-4" />
        </button>
      )}
    </div>
  )
}
