import { ArrowRight, ChevronDown, LocateFixed, Search } from 'lucide-react'
import { useEffect, useState, type SubmitEvent } from 'react'
import { Notice } from '@/shared/components/Notice'
import { useDeviceLocation } from '../hooks/useDeviceLocation'
import { useGeocode } from '../hooks/useGeocode'
import type { Place } from '../types'
import styles from './LocationSearch.module.css'

const EXAMPLES = ['Connaught Place, New Delhi', 'Shibuya, Tokyo', 'Covent Garden, London']

interface LocationSearchProps {
  selected: Place | null
  onSelect: (place: Place) => void
}

export function LocationSearch({ selected, onSelect }: LocationSearchProps) {
  const [text, setText] = useState('')
  const [submitted, setSubmitted] = useState('')
  const { data: places, error, isFetching, refetch } = useGeocode(submitted)
  const device = useDeviceLocation((place) => {
    setSubmitted('')
    setText('')
    onSelect(place)
  })

  // The best match is used straight away; the others stay available below.
  useEffect(() => {
    if (places?.[0]) onSelect(places[0])
  }, [places, onSelect])

  function search(query: string) {
    device.clearError()
    setText(query)
    setSubmitted(query)
  }

  // Submit-only on purpose: Nominatim's usage policy forbids search-as-you-type.
  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = text.trim()
    if (query.length >= 2) search(query)
  }

  return (
    <div className={styles.wrapper}>
      <form className={styles.form} role="search" onSubmit={handleSubmit}>
        <label className="visually-hidden" htmlFor="place">
          Place or address
        </label>
        <Search className={styles.icon} size={20} aria-hidden />
        <input
          id="place"
          className={styles.input}
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Place or address"
          minLength={2}
          maxLength={200}
          required
        />
        <button
          type="button"
          className={styles.locate}
          onClick={device.locate}
          disabled={device.isLocating}
        >
          <LocateFixed size={18} aria-hidden />
          <span>{device.isLocating ? 'Locating…' : 'Use my location'}</span>
        </button>
        <button type="submit" data-variant="primary" disabled={isFetching}>
          {isFetching ? 'Searching…' : 'Search'}
        </button>
      </form>

      {device.error && <Notice tone="error" title={device.error} />}
      {error && !isFetching && (
        <Notice tone="error" title={error.message} onRetry={() => void refetch()} />
      )}
      {places?.length === 0 && (
        <Notice title={`No place found for “${submitted}”`}>
          Check the spelling, or add a city or country.
        </Notice>
      )}

      {!selected && !submitted && (
        <ul className={styles.examples} aria-label="Example places">
          {EXAMPLES.map((example) => (
            <li key={example}>
              <button type="button" onClick={() => search(example)}>
                {example}
                <ArrowRight size={16} aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}

      {places && places.length > 1 && (
        <details className={styles.matches}>
          <summary>
            Not the right place? See other matches
            <ChevronDown size={16} aria-hidden />
          </summary>
          <ul>
            {places.map((place) => (
              <li key={place.id}>
                <button
                  type="button"
                  aria-pressed={place.id === selected?.id}
                  onClick={(event) => {
                    event.currentTarget.closest('details')?.removeAttribute('open')
                    onSelect(place)
                  }}
                >
                  {place.label}
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
