import { useState } from 'react'
import type { Place } from '../types'

const MESSAGES: Record<number, string> = {
  1: 'Location access is blocked. Allow it in your browser, or search for a place instead.',
  2: 'Your location is not available right now. Search for a place instead.',
  3: 'Finding your location took too long. Try again, or search for a place.',
}

/** Asks the browser for a position, only when `locate` is called. */
export function useDeviceLocation(onFound: (place: Place) => void) {
  const [isLocating, setIsLocating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function locate() {
    if (!('geolocation' in navigator)) {
      setError('This browser cannot share your location. Search for a place instead.')
      return
    }
    setIsLocating(true)
    setError(null)
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setIsLocating(false)
        // Rounded to about 11 m so the exact position never leaves the device.
        const lat = Number(coords.latitude.toFixed(4))
        const lon = Number(coords.longitude.toFixed(4))
        onFound({ id: `device:${lat},${lon}`, label: 'your location', lat, lon })
      },
      (failure) => {
        setIsLocating(false)
        setError(MESSAGES[failure.code] ?? MESSAGES[2]!)
      },
      { timeout: 10_000, maximumAge: 60_000 },
    )
  }

  return { locate, isLocating, error, clearError: () => setError(null) }
}
