import 'leaflet/dist/leaflet.css'
import { Circle, CircleMarker, MapContainer, TileLayer, Tooltip } from 'react-leaflet'
import { env } from '@/config/env'
import type { Place } from '@/features/location/types'
import type { Business } from '@/features/nearby-businesses/types'
import { useFitArea } from '../hooks/useFitArea'
import styles from './BusinessMap.module.css'

const ACCENT = '#b4431f'
const ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'

interface BusinessMapProps {
  place: Place
  radius: number
  businesses: Business[]
  selectedId: string | null
  onSelect: (id: string) => void
}

function SearchArea({ place, radius }: Pick<BusinessMapProps, 'place' | 'radius'>) {
  useFitArea(place.lat, place.lon, radius)
  return (
    <Circle
      center={[place.lat, place.lon]}
      radius={radius}
      interactive={false}
      pathOptions={{ color: ACCENT, weight: 1, fillOpacity: 0.05 }}
    />
  )
}

export default function BusinessMap(props: BusinessMapProps) {
  const { place, radius, businesses, selectedId, onSelect } = props
  return (
    <MapContainer center={[place.lat, place.lon]} zoom={15} className={styles.map}>
      <TileLayer url={env.tileUrl} attribution={ATTRIBUTION} maxZoom={19} />
      <SearchArea place={place} radius={radius} />
      {businesses.map((business) => {
        const isSelected = business.id === selectedId
        return (
          <CircleMarker
            // Remounting the selected marker draws it above its neighbours.
            key={`${business.id}:${isSelected}`}
            center={[business.lat, business.lon]}
            radius={isSelected ? 11 : 7}
            pathOptions={{
              color: '#ffffff',
              weight: 2,
              fillColor: isSelected ? '#1d1a16' : ACCENT,
              fillOpacity: 1,
            }}
            eventHandlers={{ click: () => onSelect(business.id) }}
          >
            <Tooltip permanent={isSelected} direction="top" offset={[0, -8]}>
              {business.name}
            </Tooltip>
          </CircleMarker>
        )
      })}
    </MapContainer>
  )
}
