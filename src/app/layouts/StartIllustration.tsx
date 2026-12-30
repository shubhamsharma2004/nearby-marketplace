import type { Category } from '@/features/search/types'
import { CATEGORIES } from '@/features/search/utils/options'
import styles from './StartIllustration.module.css'

const PINS: { category: Category; left: string; top: string }[] = [
  { category: 'cafe', left: '24%', top: '24%' },
  { category: 'food', left: '62%', top: '17%' },
  { category: 'grocery', left: '80%', top: '45%' },
  { category: 'lodging', left: '18%', top: '63%' },
  { category: 'health', left: '49%', top: '47%' },
  { category: 'shopping', left: '67%', top: '76%' },
]

/** Decorative street map shown before the first search. */
export function StartIllustration() {
  return (
    <div className={styles.map} aria-hidden>
      <svg viewBox="0 0 480 480" preserveAspectRatio="xMidYMid slice">
        <path className={styles.park} d="M300 250h120v110H330q-30-40-30-110zM40 40h90v70H40z" />
        <path className={styles.water} d="M-20 400q120-70 220 10t300 40v80H-20z" />
        <g className={styles.street}>
          <path d="M-20 150h520M-20 240h520M90-20v520M200-20v400M290-20v520M400-20v520M-20 330h330" />
          <path className={styles.avenue} d="M-20 60 500 330M-20 380 330-20" />
        </g>
      </svg>
      {PINS.map(({ category, left, top }) => {
        const { icon: Icon, color } = CATEGORIES[category]
        return (
          <span key={category} className={styles.pin} style={{ left, top, background: color }}>
            <Icon size={22} />
          </span>
        )
      })}
    </div>
  )
}
