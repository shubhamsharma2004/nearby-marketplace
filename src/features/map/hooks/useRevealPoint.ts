import { useEffect } from 'react'
import { useMap } from 'react-leaflet'

/** Pans to a point only when it is outside the visible part of the map. */
export function useRevealPoint(point: { lat: number; lon: number } | undefined) {
  const map = useMap()
  const lat = point?.lat
  const lon = point?.lon
  useEffect(() => {
    if (lat === undefined || lon === undefined) return
    if (!map.getBounds().pad(-0.1).contains([lat, lon])) map.panTo([lat, lon])
  }, [map, lat, lon])
}
