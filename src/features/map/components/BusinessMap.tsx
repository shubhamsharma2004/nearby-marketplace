import 'leaflet/dist/leaflet.css'
import { Circle, CircleMarker, MapContainer, TileLayer, Tooltip } from 'react-leaflet'
import { env } from '@/config/env'
import type { Place } from '@/features/location/types'
import type { Business } from '@/features/nearby-businesses/types'
import { CATEGORIES } from '@/features/search/utils/options'
import { useFitArea } from '../hooks/useFitArea'
import { useRevealPoint } from '../hooks/useRevealPoint'
import styles from './BusinessMap.module.css'

const AREA_COLOR = '#0b6b4a'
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
      pathOptions={{ color: AREA_COLOR, weight: 1.5, fillOpacity: 0.06 }}
    />
  )
}

function SelectedPoint({ business }: { business: Business | undefined }) {
  useRevealPoint(business)
  return null
}

export default function BusinessMap(props: BusinessMapProps) {
  const { place, radius, businesses, selectedId, onSelect } = props
  return (
    <MapContainer center={[place.lat, place.lon]} zoom={15} className={styles.map}>
      <TileLayer url={env.tileUrl} attribution={ATTRIBUTION} maxZoom={19} />
      <SearchArea place={place} radius={radius} />
      <SelectedPoint business={businesses.find((business) => business.id === selectedId)} />
      {businesses.map((business) => {
        const isSelected = business.id === selectedId
        return (
          <CircleMarker
            // Remounting the selected marker draws it above its neighbours.
            key={`${business.id}:${isSelected}`}
            center={[business.lat, business.lon]}
            radius={isSelected ? 13 : 8}
            pathOptions={{
              color: '#ffffff',
              weight: isSelected ? 4 : 2,
              fillColor: CATEGORIES[business.category].color,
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
