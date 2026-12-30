import { formatDistance } from '@/shared/utils/formatDistance'
import type { Category, SearchFilters as Filters } from '../types'
import { CATEGORY_LABELS, RADIUS_OPTIONS } from '../utils/options'
import styles from './SearchFilters.module.css'

const CATEGORIES: [Category | null, string][] = [
  [null, 'Everything'],
  ...(Object.entries(CATEGORY_LABELS) as [Category, string][]),
]

interface SearchFiltersProps {
  value: Filters
  onChange: (filters: Filters) => void
}

export function SearchFilters({ value, onChange }: SearchFiltersProps) {
  return (
    <div className={styles.filters}>
      <div className={styles.chips} role="group" aria-label="Category">
        {CATEGORIES.map(([category, label]) => (
          <button
            key={label}
            type="button"
            className={styles.chip}
            aria-pressed={value.category === category}
            onClick={() => onChange({ ...value, category })}
          >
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
