import { Clock, Globe, MapPin, Navigation, Phone } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { CATEGORIES } from '@/features/search/utils/options'
import { formatDistance } from '@/shared/utils/formatDistance'
import type { Business } from '../types'
import styles from './BusinessCard.module.css'

interface BusinessCardProps {
  business: Business
  isSelected: boolean
  onSelect: (id: string) => void
}

const EXTERNAL = { target: '_blank', rel: 'noopener noreferrer nofollow' }

export function BusinessCard({ business, isSelected, onSelect }: BusinessCardProps) {
  const ref = useRef<HTMLLIElement>(null)
  const { icon: Icon, color } = CATEGORIES[business.category]
  const phone = business.phone?.split(';')[0]

  // Keeps the list in step when a business is picked on the map.
  useEffect(() => {
    if (isSelected) ref.current?.scrollIntoView({ block: 'nearest' })
  }, [isSelected])

  return (
    <li ref={ref} className={styles.card} data-selected={isSelected}>
      <span className={styles.badge} style={{ background: color }}>
        <Icon size={20} aria-hidden />
      </span>
      <div className={styles.body}>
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
        {business.address && (
          <p className={styles.fact}>
            <MapPin size={15} aria-hidden />
            {business.address}
          </p>
        )}
        {business.opening_hours && (
          <p className={styles.fact}>
            <Clock size={15} aria-label="Opening hours" />
            {business.opening_hours}
          </p>
        )}
        <p className={styles.links}>
          <a
            href={`https://www.google.com/maps/dir/?api=1&destination=${business.lat},${business.lon}`}
            {...EXTERNAL}
          >
            <Navigation size={15} aria-hidden />
            Directions
          </a>
          {phone && (
            <a href={`tel:${phone.replace(/[^\d+]/g, '')}`} title={phone}>
              <Phone size={15} aria-hidden />
              Call
            </a>
          )}
          {business.website && (
            <a href={business.website} {...EXTERNAL}>
              <Globe size={15} aria-hidden />
              Website
            </a>
          )}
          <a className={styles.source} href={business.source_url} {...EXTERNAL}>
            Map data
          </a>
        </p>
      </div>
    </li>
  )
}
