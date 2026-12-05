import { Link } from 'react-router-dom'
import {
  Activity,
  ShieldCheck,
  Map,
  Gauge,
  Sparkles,
  User,
  ArrowRight,
  MapPin,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardContent } from '@/components/common/Card'
import { useLocationContext } from '@/hooks/locationContext'

const FEATURE_CARDS = [
  {
    to: '/monitoring',
    feature: 'Feature 1',
    title: 'Location Monitoring',
    description:
      'View current weather and model-based air quality readings for your location with source, timestamp, and measurement type badges.',
    icon: Activity,
  },
  {
    to: '/risk-map',
    feature: 'Feature 3',
    title: 'Neighbourhood H3 Risk Map',
    description:
      'Explore H3 resolution 7 hexagons on a Leaflet map with Air Risk, Heat Risk, and CSI layers plus cell readiness details.',
    icon: Map,
  },
  {
    to: '/csi',
    feature: 'Feature 4',
    title: 'Combined Stress Index (CSI)',
    description:
      'Inspect the backend-calculated prototype CSI score, Air/Heat breakdown, methodology version, and missing input notices.',
    icon: Gauge,
  },
  {
    to: '/explanation',
    feature: 'Feature 5',
    title: 'AI Risk Explanation',
    description:
      'Request a validated plain-language explanation of current backend readings, or view structured values if AI is unavailable.',
    icon: Sparkles,
  },
  {
    to: '/recommendations',
    feature: 'Feature 7',
    title: 'Smart Recommendations',
    description:
      'See one coordinated list of deterministic rule-based actions with the exact rule ID and threshold that triggered each card.',
    icon: ShieldCheck,
  },
  {
    to: '/profile',
    feature: 'Feature 2',
    title: 'Personal Environmental Profile',
    description:
      'Optionally save your outdoor activity level, travel mode, and consent-guarded preferences to tailor general guidance.',
    icon: User,
  },
]

export function HomePage() {
  const { location } = useLocationContext()

  return (
    <div className="space-y-6">
      <SectionTitle
        title="EcoPulse 2.0 Environmental Intelligence"
        subtitle="Select a feature page below or from the navigation menu to inspect live location conditions."
      />

      <Card padded>
        <CardContent className="flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 text-mist">
            <MapPin className="w-4 h-4 text-emerald-soft" />
            <span>
              Active location: <strong>{location.name}</strong> ({location.lat.toFixed(4)},{' '}
              {location.lng.toFixed(4)})
            </span>
          </div>
          <Link
            to="/monitoring"
            className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-subtle bg-emerald-subtle px-3 py-1.5 font-medium text-emerald-soft hover:bg-surface-3 transition-colors"
          >
            Open Location Monitoring
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURE_CARDS.map((item) => {
          const Icon = item.icon
          return (
            <Link key={item.to} to={item.to} className="block group">
              <Card padded hover borderGradient className="h-full">
                <CardContent className="flex flex-col justify-between h-full gap-4">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="rounded-full border border-emerald-subtle bg-emerald-subtle px-2 py-0.5 text-[10px] font-semibold text-emerald-soft uppercase tracking-wider">
                        {item.feature}
                      </span>
                      <div className="flex items-center justify-center w-9 h-9 rounded-lg border border-border-soft bg-surface-2 text-muted group-hover:text-emerald-soft transition-colors">
                        <Icon className="w-4 h-4" />
                      </div>
                    </div>
                    <h3 className="text-sm font-semibold text-mist group-hover:text-emerald-soft transition-colors">
                      {item.title}
                    </h3>
                    <p className="text-xs text-muted leading-relaxed">{item.description}</p>
                  </div>
                  <div className="flex items-center gap-1 text-xs font-medium text-emerald-soft">
                    <span>Open page</span>
                    <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
                  </div>
                </CardContent>
              </Card>
            </Link>
          )
        })}
      </div>
    </div>
  )
}

export default HomePage
