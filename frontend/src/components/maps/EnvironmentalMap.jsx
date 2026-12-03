import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { cn } from '@/utils/cn'

const sampleMarkerIcon = L.divIcon({
  className: 'ep-sample-marker',
  html:
    '<div style="display:flex;align-items:center;justify-content:center;width:26px;height:26px;border:2px solid #fff;border-radius:50%;background:#34d399;color:#0d936e;font-weight:700;font-size:10px;box-shadow:0 2px 6px rgba(0,0,0,0.35);">EP</div>',
  iconSize: [26, 26],
  iconAnchor: [13, 13],
  popupAnchor: [0, -12],
})

const sampleMarkerLabel = L.divIcon({
  className: 'ep-sample-label',
  html:
    '<div style="font-size:10px;font-weight:600;color:#dbe7e1;background:rgba(7,12,10,0.85);border:1px solid rgba(29,44,37,0.9);padding:2px 6px;border-radius:4px;box-shadow:0 2px 6px rgba(0,0,0,0.4);white-space:nowrap;">Sample point</div>',
  iconSize: [90, 20],
  iconAnchor: [45, 18],
  popupAnchor: [0, -10],
})

export function EnvironmentalMap({
  center = [55.9533, -3.1883],
  zoom = 13,
  height = 420,
  className,
  markers = [],
  showSampleLabels = true,
}) {
  return (
    <div className={cn('relative w-full rounded-xl border border-border overflow-hidden', className)} style={{ height }}>
      <MapContainer
        center={center}
        zoom={zoom}
        style={{ height: '100%', width: '100%' }}
        aria-label="Interactive map showing sample environmental monitoring points"
        scrollWheelZoom={false}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors'
        />
        {markers.map((m) => (
          <Marker key={m.id} position={[m.lat, m.lng]} icon={sampleMarkerIcon}>
            <Popup>{m.label}</Popup>
          </Marker>
        ))}
        {showSampleLabels &&
          markers.map((m) => (
            <Marker key={`${m.id}-label`} position={[m.lat, m.lng - 0.0018]} icon={sampleMarkerLabel} />
          ))}
        {/* H3 hexagonal environmental risk overlay layer group — prepared for Phase 2 */}
      </MapContainer>
      <div className="absolute top-3 left-3 z-10 flex flex-col gap-2">
        <span className="text-[10px] text-mist bg-surface/80 backdrop-blur-sm px-2.5 py-1 rounded border border-border">
          Sample monitoring points
        </span>
      </div>
    </div>
  )
}

export default EnvironmentalMap
