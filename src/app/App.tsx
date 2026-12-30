import { lazy, Suspense, useState } from 'react'
import { LocationSearch } from '@/features/location/components/LocationSearch'
import type { Place } from '@/features/location/types'
import { BusinessResults } from '@/features/nearby-businesses/components/BusinessResults'
import { useNearbyBusinesses } from '@/features/nearby-businesses/hooks/useNearbyBusinesses'
import { SearchFilters } from '@/features/search/components/SearchFilters'
import { DEFAULT_FILTERS } from '@/features/search/utils/options'
import styles from './App.module.css'

const BusinessMap = lazy(() => import('@/features/map/components/BusinessMap'))

export function App() {
  const [place, setPlace] = useState<Place | null>(null)
  const [filters, setFilters] = useState(DEFAULT_FILTERS)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const nearby = useNearbyBusinesses(place, filters)

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1>Nearby Marketplace</h1>
        <p>Find shops, food and services around any place.</p>
      </header>

      <main className={styles.main}>
        <LocationSearch selected={place} onSelect={setPlace} />

        {place && (
          <>
            <SearchFilters value={filters} onChange={setFilters} />
            <h2 className={styles.place}>Near {place.label}</h2>
            <div className={styles.columns}>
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
              <section className={styles.list} aria-label="Businesses">
                <BusinessResults query={nearby} selectedId={selectedId} onSelect={setSelectedId} />
              </section>
            </div>
          </>
        )}
      </main>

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
