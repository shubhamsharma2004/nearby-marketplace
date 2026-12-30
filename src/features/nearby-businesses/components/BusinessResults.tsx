import type { UseQueryResult } from '@tanstack/react-query'
import { useState } from 'react'
import { Notice } from '@/shared/components/Notice'
import type { Interpretation, NearbyResponse } from '../types'
import { BusinessCard } from './BusinessCard'
import styles from './BusinessResults.module.css'

interface BusinessResultsProps {
  query: UseQueryResult<NearbyResponse>
  selectedId: string | null
  onSelect: (id: string) => void
}

function describe(wanted: Interpretation | null): string | null {
  if (!wanted) return null
  if (!wanted.label) return wanted.text && `“${wanted.text}”`
  return wanted.text && !wanted.relaxed ? `${wanted.label} (${wanted.text})` : wanted.label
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
      <Notice title={`${describe(data.interpretation) ?? 'Businesses'}: nothing listed here`}>
        Try a wider distance or different words. OpenStreetMap coverage varies by area.
      </Notice>
    )
  }

  const needle = name.trim().toLowerCase()
  const visible = data.results.filter((business) => business.name.toLowerCase().includes(needle))
  const noun = data.total === 1 ? 'result' : 'results'
  const summary = data.truncated
    ? `Nearest ${data.results.length} of ${data.total} results`
    : `${data.total} ${noun}`
  const wanted = data.interpretation

  return (
    <div className={styles.results}>
      <div className={styles.toolbar}>
        <p role="status" className={styles.summary}>{[describe(wanted), summary].filter(Boolean).join(': ')}</p>
        {wanted?.relaxed && (
          <p>
            None mention “{wanted.text}”. Showing all: {wanted.label}.
          </p>
        )}
        {wanted && wanted.ignored.length > 0 && (
          <p>The map data can’t filter by “{wanted.ignored.join(' ')}”, so check before you go.</p>
        )}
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
