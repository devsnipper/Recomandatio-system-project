import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <section className="space-y-4 py-20 text-center">
      <h1 className="font-marquee text-6xl text-brass">404</h1>
      <p className="text-dust">This page doesn’t exist.</p>
      <Link
        to="/"
        className="inline-block text-ivory underline decoration-brass underline-offset-4 focus-visible:outline-2 focus-visible:outline-brass"
      >
        Back to home
      </Link>
    </section>
  )
}
