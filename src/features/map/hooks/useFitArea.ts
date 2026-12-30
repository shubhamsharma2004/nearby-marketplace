import { latLng } from 'leaflet'
import { useEffect } from 'react'
import { useMap } from 'react-leaflet'

/** Moves the map to show the whole search area whenever it changes. */
export function useFitArea(lat: number, lon: number, radius: number) {
  const map = useMap()
  useEffect(() => {
    map.fitBounds(latLng(lat, lon).toBounds(radius * 2))
  }, [map, lat, lon, radius])
}
