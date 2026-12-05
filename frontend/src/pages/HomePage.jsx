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
  Loader2,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardContent } from '@/components/common/Card'
import { CheckMyAreaPanel } from '@/components/home/CheckMyAreaPanel'
import { useLocationContext } from '@/hooks/locationContext'
import { useCheckMyArea } from '@/hooks/useCheckMyArea'

const HOW_IT_WORKS_STEPS = [
  {
    step: '01',
    title: 'Observe',
    description: 'Local weather and air quality for your area.',
    icon: Eye,
  },
  {
    step: '02',
    title: 'Detect',
    description: 'Flag elevated pollutants and heat stress.',
    icon: Radar,
  },
  {
    step: '03',
    title: 'Assess',
    description: 'Combine air and heat into simple risk levels.',
    icon: Scale,
  },
  {
    step: '04',
    title: 'Explain',
    description: 'Short plain-language summary of conditions.',
    icon: MessageSquareText,
  },
  {
    step: '05',
    title: 'Act',
    description: 'Practical precautions for outdoor routines.',
    icon: CheckCircle2,
  },
]

const FEATURE_CARDS = [
  {
    to: '/monitoring',
    title: 'Location Monitoring',
    description: 'Live weather and air quality with source badges.',
    icon: Activity,
  },
  {
    to: '/risk-map',
    title: 'Neighbourhood Risk Map',
    description: 'Map of local air, heat, and stress risk zones.',
    icon: Map,
  },
  {
    to: '/csi',
    title: 'Combined Stress Index (CSI)',
    description: 'Prototype score combining air and heat risk.',
    icon: Gauge,
  },
  {
    to: '/explanation',
    title: 'AI-Powered Environmental Insights',
    description: 'Short plain-language overview of current readings.',
    icon: Sparkles,
  },
  {
    to: '/recommendations',
    title: 'Smart Recommendations',
    description: 'Rule-based precautions for outdoor conditions.',
    icon: ShieldCheck,
  },
  {
    to: '/profile',
    title: 'Personal Environmental Profile',
    description: 'Optional activity preferences for tailored guidance.',
    icon: User,
  },
]

export function HomePage({ areaCheckServices } = {}) {
  const locationContext = useLocationContext()
  const { location, selectLocation, setManualCoordinates } = locationContext
  const areaCheck = useCheckMyArea({
    locationContext,
    services: areaCheckServices,
  })

  const handleSelectManualArea = (lat, lng, meta) => {
    if (meta?.id && meta.source === 'preset') {
      selectLocation(meta.id)
    } else if (setManualCoordinates) {
      setManualCoordinates(lat, lng, meta?.name || 'Selected area', {
        district: meta?.district,
        exactAddress: meta?.exactAddress,
        source: 'manual',
      })
    }
    areaCheck.runForCoordinates(lat, lng, meta)
  }

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-border-subtle bg-surface p-6 sm:p-8 shadow-card">
        <div className="max-w-3xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-accent-light px-3 py-1 text-xs font-medium text-text-primary">
            <MapPin className="w-3.5 h-3.5 shrink-0" />
            <span>
              {location.source === 'geolocation' ? (
                <>
                  Exact location:{' '}
                  <strong>
                    {location.exactAddress ||
                      [location.name, location.district].filter(Boolean).join(', ')}
                  </strong>
                </>
              ) : (
                <>
                  Approx. location: <strong>{location.name}</strong>
                  {location.district ? ` · ${location.district}` : ''}
                </>
              )}
            </span>
          </div>

          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-text-primary">
            Understand your neighbourhood&apos;s environment
          </h1>

          <p className="text-base text-text-secondary leading-relaxed max-w-2xl">
            EcoPulse brings local weather, air quality, neighbourhood risk zones, and everyday
            precautions together in one calm view.
          </p>

          <div className="space-y-2.5 pt-2">
            <button
              type="button"
              onClick={areaCheck.checkMyAreaNow}
              disabled={areaCheck.isLoading}
              className="group inline-flex items-center justify-center gap-3.5 min-h-[60px] sm:min-h-[64px] w-full sm:w-auto rounded-2xl border-2 border-accent-light/70 bg-accent-green px-7 sm:px-8 py-3.5 text-lg font-bold tracking-tight text-on-accent shadow-panel hover:shadow-elevated hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200 disabled:opacity-70 disabled:hover:translate-y-0 cursor-pointer"
            >
              <span className="relative flex h-10 w-10 items-center justify-center rounded-full bg-background text-text-primary ring-4 ring-accent-light/50 shadow-card transition-transform duration-200 group-hover:scale-110 shrink-0">
                {!areaCheck.isLoading && (
                  <span
                    aria-hidden="true"
                    className="absolute inset-0 rounded-full bg-accent-light/60 animate-ping opacity-40"
                  />
                )}
                {areaCheck.isLoading ? (
                  <Loader2 className="relative w-5 h-5 animate-spin" />
                ) : (
                  <MapPin className="relative w-5 h-5 stroke-[2.4]" />
                )}
              </span>
              <span>Check my area now</span>
              <ArrowRight className="w-5 h-5 stroke-[2.2] shrink-0 transition-transform duration-200 group-hover:translate-x-1" />
            </button>
            <p className="text-sm text-text-secondary">
              Takes a few seconds. Uses your location if you allow it.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/monitoring"
              className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-sm font-medium text-text-primary hover:bg-accent-light transition-colors"
            >
              Open Location Monitoring
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/risk-map"
              className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-sm font-medium text-text-primary hover:bg-accent-light transition-colors"
            >
              Explore Risk Map
            </Link>
          </div>
        </div>
      </section>

      <CheckMyAreaPanel
        phase={areaCheck.phase}
        isLoading={areaCheck.isLoading}
        showPicker={areaCheck.showPicker}
        setShowPicker={areaCheck.setShowPicker}
        deniedMessage={areaCheck.deniedMessage}
        checkedLocation={areaCheck.checkedLocation}
        currentLocation={location}
        results={areaCheck.results}
        onSelectLocation={handleSelectManualArea}
        onRetry={areaCheck.retry}
      />

      <section className="space-y-4">
        <SectionTitle
          title="Explore EcoPulse"
          subtitle="Select a page below or from the menu to inspect local conditions."
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURE_CARDS.map((item) => {
            const Icon = item.icon
            return (
              <Link key={item.to} to={item.to} className="block group rounded-xl">
                <Card padded hover borderGradient className="h-full">
                  <CardContent className="flex flex-col justify-between h-full gap-4">
                    <div className="space-y-3">
                      <div className="flex items-center gap-3">
                        <div className="flex items-center justify-center w-9 h-9 rounded-lg border border-border-subtle bg-accent-light/50 text-text-primary shrink-0">
                          <Icon className="w-4 h-4" />
                        </div>
                        <h3 className="text-base font-semibold text-text-primary">
                          {item.title}
                        </h3>
                      </div>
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
          subtitle="Five steps from local observations to clear everyday actions."
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {HOW_IT_WORKS_STEPS.map((step) => {
            const Icon = step.icon
            return (
              <Card key={step.title} padded className="h-full">
                <CardContent className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="rounded-full bg-accent-light px-2.5 py-0.5 text-[11px] font-semibold text-text-primary">
                      {step.step}
                    </span>
                    <Icon className="w-4 h-4 text-accent-green" />
                  </div>
                  <h3 className="text-base font-semibold text-text-primary">{step.title}</h3>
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
