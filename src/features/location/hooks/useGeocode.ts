import { useQuery } from '@tanstack/react-query'
import { geocode } from '../services/geocodingApi'

export function useGeocode(query: string) {
  return useQuery({
    queryKey: ['geocode', query.toLowerCase()],
    queryFn: ({ signal }) => geocode(query, signal),
    enabled: query !== '',
  })
}
