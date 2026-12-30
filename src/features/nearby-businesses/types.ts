import type { Category } from '@/features/search/types'

export interface Business {
  id: string
  name: string
  category: Category
  kind: string
  lat: number
  lon: number
  distance_m: number
  address: string | null
  phone: string | null
  website: string | null
  opening_hours: string | null
  source_url: string
}

export interface NearbyResponse {
  results: Business[]
  total: number
  truncated: boolean
}
