import { apiGet } from '@/shared/api/client'
import type { Place } from '../types'

export async function geocode(query: string, signal?: AbortSignal): Promise<Place[]> {
  const response = await apiGet<{ results: Place[] }>('/location/geocode', { q: query }, signal)
  return response.results
}
