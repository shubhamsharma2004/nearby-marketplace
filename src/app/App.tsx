import { MapPinned } from 'lucide-react'
import { lazy, Suspense, useState } from 'react'
import { StartIllustration } from '@/app/layouts/StartIllustration'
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
    <div className={styles.page} data-view={place ? 'results' : 'start'}>
      <header className={styles.header}>
        <h1 className={styles.brand}>
          <MapPinned size={26} aria-hidden />
          Nearby Marketplace
        </h1>
        {!place && (
          <div className={styles.intro}>
            <h2>See what’s around any place</h2>
            <p>Shops, food, health and services on one map, from live OpenStreetMap data.</p>
          </div>
        )}
        <div className={styles.search}>
          <LocationSearch selected={place} onSelect={setPlace} />
        </div>
      </header>

      {place ? (
        <main className={styles.results}>
          <SearchFilters value={filters} onChange={setFilters} />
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
