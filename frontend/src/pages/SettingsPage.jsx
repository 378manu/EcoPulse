import { useState } from 'react'
import { User, Bell, Monitor, HardDrive } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'

export function SettingsPage() {
  const [units, setUnits] = useState('metric')
  const [notifications, setNotifications] = useState(true)
  const [emailAlerts, setEmailAlerts] = useState(false)
  const [saved, setSaved] = useState(false)

  const handleSave = (e) => {
    e.preventDefault()
    setSaved(true)
    setTimeout(() => setSaved(false), 2000)
  }

  return (
    <div className="max-w-2xl space-y-6">
      <SectionTitle title="Settings" subtitle="Preferences are stored locally in this prototype" />

      <Card padded borderGradient>
        <CardHeader className="flex items-center gap-2">
          <User className="w-4 h-4 text-muted" />
          <CardTitle>Profile</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-mist">Display name</label>
              <input
                type="text"
                defaultValue="Demo user"
                className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none transition-colors"
                readOnly
                aria-label="Display name"
              />
              <p className="text-[10px] text-muted-soft">No backend account connected</p>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-mist">Email</label>
              <input
                type="email"
                defaultValue="ecopulse.demo@example.test"
                className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none transition-colors"
                readOnly
                aria-label="Email address"
              />
              <p className="text-[10px] text-muted-soft">Prototype mode</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card padded borderGradient>
        <CardHeader className="flex items-center gap-2">
          <Monitor className="w-4 h-4 text-muted" />
          <CardTitle>Preferences</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-mist">Units</label>
              <p className="text-[10px] text-muted-soft">Measurement units for readings</p>
            </div>
            <select
              value={units}
              onChange={(e) => setUnits(e.target.value)}
              className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none transition-colors"
              aria-label="Units"
            >
              <option value="metric">Metric (°C, µg/m³)</option>
              <option value="imperial">Imperial (°F, AQI)</option>
            </select>
          </div>
          <div className="flex items-center justify-between pt-2">
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-mist">Theme</label>
              <p className="text-[10px] text-muted-soft">Appearance (prototype)</p>
            </div>
            <select
              value="dark"
              className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none transition-colors"
              aria-label="Theme"
              disabled
            >
              <option value="dark">Dark (environmental)</option>
            </select>
            <span className="text-[10px] text-muted-soft">Coming soon</span>
          </div>
        </CardContent>
      </Card>

      <Card padded borderGradient>
        <CardHeader className="flex items-center gap-2">
          <Bell className="w-4 h-4 text-muted" />
          <CardTitle>Notifications</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="flex items-center justify-between cursor-pointer select-none">
            <span className="flex flex-col gap-1">
              <span className="text-xs font-medium text-mist">Environmental alerts</span>
              <p className="text-[10px] text-muted-soft">Notify about new alerts for your location</p>
            </span>
            <input
              type="checkbox"
              checked={notifications}
              onChange={(e) => setNotifications(e.target.checked)}
              className="rounded border-border-soft bg-surface-3 text-emerald focus:ring-emerald"
              aria-label="Environmental alerts"
            />
          </label>
          <label className="flex items-center justify-between cursor-pointer select-none">
            <span className="flex flex-col gap-1">
              <span className="text-xs font-medium text-mist">Email digests</span>
              <p className="text-[10px] text-muted-soft">Weekly summary of neighbourhood conditions</p>
            </span>
            <input
              type="checkbox"
              checked={emailAlerts}
              onChange={(e) => setEmailAlerts(e.target.checked)}
              disabled
              className="rounded border-border-soft bg-surface-3 text-emerald focus:ring-emerald opacity-60"
              aria-label="Email digests"
            />
            <span className="text-[10px] text-muted-soft">Coming soon</span>
          </label>
        </CardContent>
      </Card>

      <Card padded borderGradient>
        <CardHeader className="flex items-center gap-2">
          <HardDrive className="w-4 h-4 text-muted" />
          <CardTitle>Data &amp; privacy</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-muted">
            All values shown in EcoPulse Phase 1 are demonstration data. No real environmental
            measurements are collected or stored. Backend integration and data persistence are
            planned for later phases.
          </p>
          <form onSubmit={handleSave} className="pt-2">
            <button
              type="submit"
              disabled={saved}
              className="inline-flex items-center gap-2 rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist hover:bg-surface-2 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {saved ? (
                <span className="text-xs text-emerald-soft">Saved locally</span>
              ) : (
                <>
                  <HardDrive className="w-3 h-3" />
                  <span>Save preferences</span>
                </>
              )}
            </button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}

export default SettingsPage
