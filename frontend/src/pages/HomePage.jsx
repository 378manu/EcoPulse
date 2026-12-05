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
  Eye,
  Radar,
  Scale,
  MessageSquareText,
  CheckCircle2,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardContent } from '@/components/common/Card'
import { useLocationContext } from '@/hooks/locationContext'

const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Observe',
    description: 'Gather weather and air quality telemetry tied to your neighbourhood coordinates.',
    icon: Eye,
  },
  {
    step: '02',
    title: 'Detect',
    description: 'Spot elevated pollutants, heat stress flags, and incomplete sensor cells.',
    icon: Radar,
  },
  {
    step: '03',
    title: 'Assess',
    description: 'Combine air pollution and heat stress into clear, non-medical prototype indices.',
    icon: Scale,
  },
  {
    step: '04',
    title: 'Explain',
    description: 'Translate current backend measurements into plain-language environmental context.',
    icon: MessageSquareText,
  },
  {
    step: '05',
    title: 'Act',
    description: 'Follow practical outdoor precautions matched to your activity and saved preferences.',
    icon: CheckCircle2,
  },
]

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
    <div className="space-y-8">
      <section className="rounded-2xl border border-border-subtle bg-surface p-6 sm:p-8 shadow-card">
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-accent-light px-3 py-1 text-xs font-medium text-text-primary">
            <MapPin className="w-3.5 h-3.5 shrink-0" />
            <span>
              Active location: <strong>{location.name}</strong> ({location.lat.toFixed(4)},{' '}
              {location.lng.toFixed(4)})
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-text-primary">
            Understand your neighbourhood&apos;s environment
          </h1>

          <p className="text-sm text-text-secondary leading-relaxed max-w-2xl">
            EcoPulse 2.0 brings together hyper-local weather observations, modelled air quality,
            neighbourhood H3 risk cells, and calm everyday precautions in one clear view.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/monitoring"
              className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg bg-accent-green px-4 py-2 text-xs font-semibold text-text-primary hover:opacity-90 transition-opacity"
            >
              Open Location Monitoring
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/risk-map"
              className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors"
            >
              Explore Risk Map
            </Link>
          </div>
        </div>
      </section>

      <section className="space-y-4">
        <SectionTitle
          title="Explore EcoPulse 2.0 Features"
          subtitle="Select a feature page below or from the navigation menu to inspect live location conditions."
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURE_CARDS.map((item) => {
            const Icon = item.icon
            return (
              <Link key={item.to} to={item.to} className="block group rounded-xl">
                <Card padded hover borderGradient className="h-full">
                  <CardContent className="flex flex-col justify-between h-full gap-4">
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-semibold text-text-primary uppercase tracking-wider">
                          {item.feature}
                        </span>
                        <div className="flex items-center justify-center w-9 h-9 rounded-lg border border-border-subtle bg-accent-light/40 text-text-primary">
                          <Icon className="w-4 h-4" />
                        </div>
                      </div>
                      <h3 className="text-sm font-semibold text-text-primary">
                        {item.title}
                      </h3>
                      <p className="text-xs text-text-secondary leading-relaxed">{item.description}</p>
                    </div>
                    <div className="flex items-center gap-1.5 min-h-[44px] sm:min-h-0 text-xs font-semibold text-text-primary">
                      <span>Open page</span>
                      <ArrowRight className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" />
                    </div>
                  </CardContent>
                </Card>
              </Link>
            )
          })}
        </div>
      </section>

      <section className="space-y-4">
        <SectionTitle
          title="How it works"
          subtitle="Five transparent steps from local measurements to clear everyday guidance."
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {HOW_IT_WORKS_STEPS.map((step) => {
            const Icon = step.icon
            return (
              <Card key={step.title} padded className="h-full">
                <CardContent className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="rounded-full bg-accent-light px-2.5 py-0.5 text-[11px] font-semibold text-text-primary">
                      {step.step}
                    </span>
                    <Icon className="w-4 h-4 text-accent-green" />
                  </div>
                  <h3 className="text-sm font-semibold text-text-primary">{step.title}</h3>
                  <p className="text-xs text-text-secondary leading-relaxed">{step.description}</p>
                </CardContent>
              </Card>
            )
          })}
        </div>
      </section>
    </div>
  )
}

export default HomePage
