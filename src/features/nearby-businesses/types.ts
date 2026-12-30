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

/** How the backend understood a plain-language request. */
export interface Interpretation {
  label: string | null
  text: string | null
  ignored: string[]
  relaxed: boolean
}

export interface NearbyResponse {
  results: Business[]
  total: number
  truncated: boolean
  interpretation: Interpretation | null
}
