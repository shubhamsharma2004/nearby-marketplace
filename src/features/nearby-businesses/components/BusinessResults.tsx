import type { UseQueryResult } from '@tanstack/react-query'
import { useState } from 'react'
import { Notice } from '@/shared/components/Notice'
import type { NearbyResponse } from '../types'
import { BusinessCard } from './BusinessCard'
import styles from './BusinessResults.module.css'

interface BusinessResultsProps {
  query: UseQueryResult<NearbyResponse>
  selectedId: string | null
  onSelect: (id: string) => void
}

export function BusinessResults({ query, selectedId, onSelect }: BusinessResultsProps) {
  const [name, setName] = useState('')
  const { data, error, isFetching, refetch } = query

  if (isFetching && !data) {
    return (
      <div role="status">
        <span className="visually-hidden">Loading nearby businesses</span>
        {Array.from({ length: 6 }, (_, index) => (
          <div key={index} className={styles.skeleton} />
        ))}
      </div>
    )
  }
  if (error) {
    return <Notice tone="error" title={error.message} onRetry={() => void refetch()} />
  }
  if (!data) return null
  if (data.results.length === 0) {
    return (
      <Notice title="Nothing listed here">
        Try a wider distance or another category. OpenStreetMap coverage varies by area.
      </Notice>
    )
  }

  const needle = name.trim().toLowerCase()
  const visible = data.results.filter((business) => business.name.toLowerCase().includes(needle))
  const summary = data.truncated
    ? `Nearest ${data.results.length} of ${data.total} businesses`
    : `${data.total} ${data.total === 1 ? 'business' : 'businesses'}`

  return (
    <div className={styles.results}>
      <div className={styles.toolbar}>
        <p role="status" className={styles.summary}>{summary}</p>
        <label className="visually-hidden" htmlFor="name-filter">
          Filter these results by name
        </label>
        <input
          id="name-filter"
          type="search"
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="Filter these results by name"
        />
      </div>
      {visible.length === 0 && <Notice title={`No result named “${name.trim()}”`} />}
      <ul className={styles.list}>
        {visible.map((business) => (
          <BusinessCard
            key={business.id}
            business={business}
            isSelected={business.id === selectedId}
            onSelect={onSelect}
          />
        ))}
      </ul>
    </div>
  )
}
