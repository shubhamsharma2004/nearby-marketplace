import { LayoutGrid } from 'lucide-react'
import { formatDistance } from '@/shared/utils/formatDistance'
import type { Category, SearchFilters as Filters } from '../types'
import { CATEGORIES, RADIUS_OPTIONS } from '../utils/options'
import styles from './SearchFilters.module.css'

const CHOICES = [
  { category: null, label: 'Everything', icon: LayoutGrid, color: 'var(--accent)' },
  ...Object.entries(CATEGORIES).map(([category, style]) => ({
    category: category as Category,
    ...style,
  })),
]

interface SearchFiltersProps {
  value: Filters
  /** True while a typed request is active, when no category applies. */
  isTyped: boolean
  onChange: (filters: Filters) => void
}

export function SearchFilters({ value, isTyped, onChange }: SearchFiltersProps) {
  return (
    <div className={styles.filters}>
      <div className={styles.chips} role="group" aria-label="Category">
        {CHOICES.map(({ category, label, icon: Icon, color }) => (
          <button
            key={label}
            type="button"
            className={styles.chip}
            style={{ '--chip': color }}
            aria-pressed={!isTyped && value.category === category}
            onClick={() => onChange({ ...value, category })}
          >
            <Icon size={17} aria-hidden />
            {label}
          </button>
        ))}
      </div>
      <label className={styles.radius}>
        Within
        <select
          value={value.radius}
          onChange={(event) => onChange({ ...value, radius: Number(event.target.value) })}
        >
          {RADIUS_OPTIONS.map((radius) => (
            <option key={radius} value={radius}>
              {formatDistance(radius)}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
