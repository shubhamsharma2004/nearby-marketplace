import { MapPinned } from 'lucide-react'
import { lazy, Suspense, useCallback, useState } from 'react'
import { StartIllustration } from '@/app/layouts/StartIllustration'
import type { Place } from '@/features/location/types'
import { BusinessResults } from '@/features/nearby-businesses/components/BusinessResults'
import { useNearbyBusinesses } from '@/features/nearby-businesses/hooks/useNearbyBusinesses'
import { SearchForm } from '@/features/search/components/SearchForm'
import { SearchFilters } from '@/features/search/components/SearchFilters'
import type { SearchFilters as Filters } from '@/features/search/types'
import { DEFAULT_FILTERS } from '@/features/search/utils/options'
import styles from './App.module.css'

const BusinessMap = lazy(() => import('@/features/map/components/BusinessMap'))

export function App() {
  const [place, setPlace] = useState<Place | null>(null)
  const [what, setWhat] = useState('')
  const [filters, setFilters] = useState(DEFAULT_FILTERS)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const nearby = useNearbyBusinesses(place, filters, what)

  const search = useCallback((nextPlace: Place, nextWhat: string) => {
    setPlace(nextPlace)
    setWhat(nextWhat)
    if (nextWhat) setFilters((current) => ({ ...current, category: null }))
  }, [])

  // A category and a typed request answer the same question, so one replaces the other.
  function changeFilters(next: Filters) {
    if (next.category !== filters.category || next.radius === filters.radius) setWhat('')
    setFilters(next)
  }

  return (
    <div className={styles.page} data-view={place ? 'results' : 'start'}>
      <header className={styles.header}>
        <h1 className={styles.brand}>
          <MapPinned size={26} aria-hidden />
          Nearby Marketplace
        </h1>
        {!place && (
          <div className={styles.intro}>
            <h2>Find what you need nearby</h2>
            <p>Ask in plain words, near you or anywhere. Results are live from OpenStreetMap.</p>
          </div>
        )}
        <div className={styles.search}>
          <SearchForm place={place} what={what} onSearch={search} />
        </div>
      </header>

      {place ? (
        <main className={styles.results}>
          <SearchFilters value={filters} isTyped={what !== ''} onChange={changeFilters} />
          <div className={styles.columns}>
            <section className={styles.list} aria-label="Businesses">
              <h2 className={styles.place}>Near {place.label}</h2>
              <BusinessResults query={nearby} selectedId={selectedId} onSelect={setSelectedId} />
            </section>
            <section className={styles.map} aria-label="Map">
              <Suspense fallback={null}>
                <BusinessMap
                  place={place}
                  radius={filters.radius}
                  businesses={nearby.data?.results ?? []}
                  selectedId={selectedId}
                  onSelect={setSelectedId}
                />
              </Suspense>
            </section>
          </div>
        </main>
      ) : (
        <StartIllustration />
      )}

      <footer className={styles.footer}>
        Data ©{' '}
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">
          OpenStreetMap contributors
        </a>
        , available under ODbL.{' '}
        <a href="https://www.openstreetmap.org/fixthemap" target="_blank" rel="noopener noreferrer">
          Report a map issue
        </a>
      </footer>
    </div>
  )
}
