/** Mirrors the Category enum in backend/features/nearby_search/domain.py. */
export type Category =
  | 'food'
  | 'cafe'
  | 'grocery'
  | 'health'
  | 'services'
  | 'lodging'
  | 'shopping'

export interface SearchFilters {
  category: Category | null
  radius: number
}
