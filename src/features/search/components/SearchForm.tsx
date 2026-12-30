import { ArrowRight, ChevronDown, LocateFixed, MapPin, Search } from 'lucide-react'
import { useEffect, useRef, useState, type SubmitEvent } from 'react'
import { useDeviceLocation } from '@/features/location/hooks/useDeviceLocation'
import { useGeocode } from '@/features/location/hooks/useGeocode'
import type { Place } from '@/features/location/types'
import { Notice } from '@/shared/components/Notice'
import { parseRequest } from '../utils/parseRequest'
import styles from './SearchForm.module.css'

const EXAMPLES = [
  { what: 'pharmacies', where: 'Adelaide, SA' },
  { what: 'coffee', where: 'Shibuya, Tokyo' },
  { what: 'italian restaurants', where: 'Connaught Place, New Delhi' },
]

interface SearchFormProps {
  place: Place | null
  what: string
  onSearch: (place: Place, what: string) => void
}

export function SearchForm({ place, what, onSearch }: SearchFormProps) {
  const [whatText, setWhatText] = useState(what)
  const [whereText, setWhereText] = useState('')
  const [submitted, setSubmitted] = useState({ what: '', where: '' })
  const { data: places, error, isFetching, refetch } = useGeocode(submitted.where)
  // Read when the position arrives, which can be long after the request was typed.
  const wanted = useRef('')
  const device = useDeviceLocation((found) => {
    setWhereText('')
    setSubmitted({ what: '', where: '' })
    onSearch(found, wanted.current)
  })

  // Follows changes made elsewhere, such as picking a category.
  const [lastWhat, setLastWhat] = useState(what)
  if (what !== lastWhat) {
    setLastWhat(what)
    setWhatText(what)
  }

  // The best match is used straight away; the others stay available below.
  useEffect(() => {
    if (places?.[0]) onSearch(places[0], submitted.what)
  }, [places, submitted, onSearch])

  function locate(request: string) {
    wanted.current = request
    device.locate()
  }

  function search(whatInput: string, whereInput: string) {
    const request = parseRequest(whatInput)
    const where = request.where ?? whereInput.trim()
    device.clearError()
    setWhatText(request.what)
    setWhereText(where)

    if (where && where === submitted.where && place && !request.where) {
      onSearch(place, request.what) // same place, possibly another match the user picked
    } else if (where) {
      setSubmitted({ what: request.what, where })
    } else if (place && (place.id.startsWith('device:') || !request.nearMe)) {
      onSearch(place, request.what)
    } else {
      locate(request.what)
    }
  }

  // Submit-only on purpose: Nominatim's usage policy forbids search-as-you-type.
  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    search(whatText, whereText)
  }

  const isUsingDevice = place?.id.startsWith('device:') && !whereText
  return (
    <div className={styles.wrapper}>
      <form className={styles.form} role="search" onSubmit={handleSubmit}>
        <div className={styles.field}>
          <Search className={styles.icon} size={19} aria-hidden />
          <label className="visually-hidden" htmlFor="what">
            What are you looking for?
          </label>
          <input
            id="what"
            value={whatText}
            onChange={(event) => setWhatText(event.target.value)}
            placeholder="Pharmacies near me"
            maxLength={100}
          />
        </div>
        <div className={styles.field}>
          <MapPin className={styles.icon} size={19} aria-hidden />
          <label className="visually-hidden" htmlFor="place">
            Place or address
          </label>
          <input
            id="place"
            value={whereText}
            onChange={(event) => setWhereText(event.target.value)}
            placeholder={isUsingDevice ? 'Your location' : 'Place or address'}
            minLength={2}
            maxLength={200}
          />
          <button
            type="button"
            className={styles.locate}
            title="Use my location"
            aria-label="Use my location"
            onClick={() => locate(parseRequest(whatText).what)}
            disabled={device.isLocating}
          >
            <LocateFixed size={19} aria-hidden />
          </button>
        </div>
        <button
          type="submit"
          data-variant="primary"
          className={styles.submit}
          disabled={isFetching || device.isLocating}
        >
          {device.isLocating ? 'Locating…' : isFetching ? 'Searching…' : 'Search'}
        </button>
      </form>

      {device.error && <Notice tone="error" title={device.error} />}
      {error && !isFetching && (
        <Notice tone="error" title={error.message} onRetry={() => void refetch()} />
      )}
      {places?.length === 0 && (
        <Notice title={`No place found for “${submitted.where}”`}>
          Check the spelling, or add a city or country.
        </Notice>
      )}

      {!place && !submitted.where && (
        <ul className={styles.examples} aria-label="Example searches">
          {EXAMPLES.map((example) => (
            <li key={example.where}>
              <button type="button" onClick={() => search(example.what, example.where)}>
                <span>
                  <strong>{example.what}</strong> near {example.where}
                </span>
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
            {places.map((match) => (
              <li key={match.id}>
                <button
                  type="button"
                  aria-pressed={match.id === place?.id}
                  onClick={(event) => {
                    event.currentTarget.closest('details')?.removeAttribute('open')
                    onSearch(match, what)
                  }}
                >
                  {match.label}
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}
