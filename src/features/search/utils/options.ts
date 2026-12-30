import {
  BedDouble,
  Coffee,
  Cross,
  Landmark,
  ShoppingBag,
  ShoppingBasket,
  Utensils,
  type LucideIcon,
} from 'lucide-react'
import type { Category, SearchFilters } from '../types'

interface CategoryStyle {
  label: string
  icon: LucideIcon
  /** Dark enough for a white icon, and shared by the list and the map. */
  color: string
}

export const CATEGORIES: Record<Category, CategoryStyle> = {
  food: { label: 'Food & drink', icon: Utensils, color: '#c2410c' },
  cafe: { label: 'Cafes & bakeries', icon: Coffee, color: '#7c4a1e' },
  grocery: { label: 'Groceries', icon: ShoppingBasket, color: '#4d7c0f' },
  health: { label: 'Health', icon: Cross, color: '#be123c' },
  services: { label: 'Services', icon: Landmark, color: '#1d4ed8' },
  lodging: { label: 'Hotels', icon: BedDouble, color: '#7e22ce' },
  shopping: { label: 'Shops', icon: ShoppingBag, color: '#0e7490' },
}

export const RADIUS_OPTIONS = [500, 1000, 2000, 5000]

export const DEFAULT_FILTERS: SearchFilters = { category: null, radius: 1000 }
