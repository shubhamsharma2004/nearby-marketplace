import type { SearchFilters } from '@/features/search/types'
import { apiGet } from '@/shared/api/client'
import type { NearbyResponse } from '../types'

export function searchNearby(
  point: { lat: number; lon: number },
  filters: SearchFilters,
  what: string,
  signal?: AbortSignal,
): Promise<NearbyResponse> {
  return apiGet<NearbyResponse>(
    '/nearby/search',
    {
      lat: point.lat,
      lon: point.lon,
      radius: filters.radius,
      category: filters.category ?? undefined,
      q: what || undefined,
    },
    signal,
  )
}
