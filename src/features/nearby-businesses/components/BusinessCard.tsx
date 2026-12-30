import { useEffect, useRef } from 'react'
import { formatDistance } from '@/shared/utils/formatDistance'
import type { Business } from '../types'
import styles from './BusinessCard.module.css'

interface BusinessCardProps {
  business: Business
  isSelected: boolean
  onSelect: (id: string) => void
}

export function BusinessCard({ business, isSelected, onSelect }: BusinessCardProps) {
  const ref = useRef<HTMLLIElement>(null)

  // Keeps the list in step when a business is picked on the map.
  useEffect(() => {
    if (isSelected) ref.current?.scrollIntoView({ block: 'nearest' })
  }, [isSelected])

  return (
    <li ref={ref} className={styles.card} data-selected={isSelected}>
      <button
        type="button"
        className={styles.main}
        aria-pressed={isSelected}
        onClick={() => onSelect(business.id)}
      >
        <span className={styles.name}>{business.name}</span>
        <span className={styles.distance}>{formatDistance(business.distance_m)}</span>
        <span className={styles.kind}>{business.kind}</span>
      </button>
      {business.address && <p>{business.address}</p>}
      {business.opening_hours && <p>Hours: {business.opening_hours}</p>}
      <p className={styles.links}>
        {business.phone && <a href={`tel:${business.phone.split(';')[0]}`}>{business.phone}</a>}
        {business.website && (
          <a href={business.website} target="_blank" rel="noopener noreferrer nofollow">
            Website
          </a>
        )}
        <a href={business.source_url} target="_blank" rel="noopener noreferrer">
          OpenStreetMap
        </a>
      </p>
    </li>
  )
}
