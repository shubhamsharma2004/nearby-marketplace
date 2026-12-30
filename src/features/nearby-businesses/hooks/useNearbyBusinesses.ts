import { skipToken, useQuery } from '@tanstack/react-query'
import type { Place } from '@/features/location/types'
import type { SearchFilters } from '@/features/search/types'
import { searchNearby } from '../services/nearbyApi'

export function useNearbyBusinesses(place: Place | null, filters: SearchFilters) {
  return useQuery({
    queryKey: ['nearby', place?.lat, place?.lon, filters.category, filters.radius],
    queryFn: place ? ({ signal }) => searchNearby(place, filters, signal) : skipToken,
  })
}
