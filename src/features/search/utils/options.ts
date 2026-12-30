import type { Category, SearchFilters } from '../types'

export const CATEGORY_LABELS: Record<Category, string> = {
  food: 'Food & drink',
  cafe: 'Cafes & bakeries',
  grocery: 'Groceries',
  health: 'Health',
  services: 'Services',
  lodging: 'Hotels',
  shopping: 'Shops',
}

export const RADIUS_OPTIONS = [500, 1000, 2000, 5000]

export const DEFAULT_FILTERS: SearchFilters = { category: null, radius: 1000 }
