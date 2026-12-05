import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { User, Lock, ShieldCheck, Trash2, ArrowRight, CheckCircle2, AlertCircle } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { SkeletonLoader } from '@/components/common/SkeletonLoader'
import { ErrorState } from '@/components/common/ErrorState'
import { useProfileContext } from '@/hooks/profileContext'
import { PRIVACY_NOTICE } from '@/lib/profileService'

const AGE_GROUPS = [
  { value: '', label: 'Prefer not to say' },
  { value: 'under_18', label: 'Under 18' },
  { value: '18_to_34', label: '18 to 34' },
  { value: '35_to_54', label: '35 to 54' },
  { value: '55_to_64', label: '55 to 64' },
  { value: '65_plus', label: '65 or over' },
]

const ACTIVITY_LEVELS = [
  { value: '', label: 'Prefer not to say' },
  { value: 'low', label: 'Low' },
  { value: 'moderate', label: 'Moderate' },
  { value: 'high', label: 'High' },
]

const OUTDOOR_TIME_BANDS = [
  { value: '', label: 'Prefer not to say' },
  { value: 'under_1_hour', label: 'Under 1 hour' },
  { value: '1_to_3_hours', label: '1 to 3 hours' },
  { value: 'over_3_hours', label: 'Over 3 hours' },
]

const TRAVEL_MODES = [
  { value: '', label: 'Prefer not to say' },
  { value: 'walking', label: 'Walking' },
  { value: 'cycling', label: 'Cycling' },
  { value: 'public_transport', label: 'Public transport' },
  { value: 'vehicle', label: 'Vehicle' },
]

function parseCommaList(text) {
  if (!text || !text.trim()) return []
  return text
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
}

function formatListInput(arr) {
  return Array.isArray(arr) && arr.length > 0 ? arr.join(', ') : ''
}

const EMPTY_FORM = {
  nickname: '',
  age: '',
  age_group: '',
  outdoor_activity_level: '',
  outdoor_time_band: '',
  travel_mode: '',
  sensitive_data_consent: false,
  health_conditions: '',
  environmental_sensitivities: '',
  reported_symptoms: '',
  medications: '',
}

function profileToForm(profile) {
  if (!profile) return { ...EMPTY_FORM }
  return {
    nickname: profile.nickname || '',
    age: profile.age != null ? String(profile.age) : '',
    age_group: profile.age_group || '',
    outdoor_activity_level: profile.outdoor_activity_level || '',
    outdoor_time_band: profile.outdoor_time_band || '',
    travel_mode: profile.travel_mode || '',
    sensitive_data_consent: Boolean(profile.sensitive_data_consent),
    health_conditions: formatListInput(profile.health_conditions),
    environmental_sensitivities: formatListInput(profile.environmental_sensitivities),
    reported_symptoms: formatListInput(profile.reported_symptoms),
    medications: formatListInput(profile.medications),
  }
}

export function ProfilePage() {
  const navigate = useNavigate()
  const {
    profileId,
    profile,
    loading,
    error,
    refreshProfile,
    saveProfile,
    editProfile,
    loadSensitiveForEdit,
    removeProfile,
  } = useProfileContext()

  const [form, setForm] = useState(EMPTY_FORM)
  const [editOverride, setEditOverride] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [formError, setFormError] = useState(null)
  const [statusMessage, setStatusMessage] = useState(null)

  const isEditing = editOverride !== null ? editOverride : !profileId && !profile

  const handleField = (name, value) => {
    setForm((prev) => ({ ...prev, [name]: value }))
    setFormError(null)
    setStatusMessage(null)
  }

  const handleConsentToggle = (checked) => {
    setForm((prev) => ({
      ...prev,
      sensitive_data_consent: checked,
      ...(checked
        ? {}
        : {
            health_conditions: '',
            environmental_sensitivities: '',
            reported_symptoms: '',
            medications: '',
          }),
    }))
    setFormError(null)
  }

  const handleStartEdit = useCallback(async () => {
    setFormError(null)
    setStatusMessage(null)
    let source = profile
    if (profile?.sensitive_data_consent && profile?.has_sensitive_data) {
      try {
        const detailed = await loadSensitiveForEdit()
        if (detailed) source = detailed
      } catch {
        // Fall back to already loaded non-sensitive profile cleanly
      }
    }
    setForm(profileToForm(source))
    setEditOverride(true)
  }, [profile, loadSensitiveForEdit])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setFormError(null)
    setStatusMessage(null)

    const trimmedAge = form.age.trim()
    let parsedAge = null
    if (trimmedAge !== '') {
      const n = Number(trimmedAge)
      if (!Number.isInteger(n) || n < 0 || n > 120) {
        setFormError('Age must be a whole number between 0 and 120, or left blank.')
        return
      }
      parsedAge = n
    }

    const hc = parseCommaList(form.health_conditions)
    const es = parseCommaList(form.environmental_sensitivities)
    const rs = parseCommaList(form.reported_symptoms)
    const meds = parseCommaList(form.medications)
    const hasSensitiveInput = hc.length > 0 || es.length > 0 || rs.length > 0 || meds.length > 0

    if (hasSensitiveInput && !form.sensitive_data_consent) {
      setFormError(
        'Explicit consent is required before saving any optional health-related information.'
      )
      return
    }

    const payload = {
      nickname: form.nickname.trim() || null,
      age: parsedAge,
      age_group: form.age_group || null,
      outdoor_activity_level: form.outdoor_activity_level || null,
      outdoor_time_band: form.outdoor_time_band || null,
      travel_mode: form.travel_mode || null,
      sensitive_data_consent: Boolean(form.sensitive_data_consent),
      health_conditions: form.sensitive_data_consent ? (hc.length ? hc : null) : null,
      environmental_sensitivities: form.sensitive_data_consent ? (es.length ? es : null) : null,
      reported_symptoms: form.sensitive_data_consent ? (rs.length ? rs : null) : null,
      medications: form.sensitive_data_consent ? (meds.length ? meds : null) : null,
    }

    setSubmitting(true)
    try {
      if (profileId) {
        await editProfile(payload)
        setStatusMessage('Profile updated. Only your profile ID is stored in this browser.')
      } else {
        await saveProfile(payload)
        setStatusMessage('Profile saved. Only your profile ID is stored in this browser.')
      }
      setEditOverride(false)
    } catch (err) {
      const detail = err?.response?.data?.error || err?.response?.data?.detail || err?.message
      setFormError(detail || 'Unable to save profile.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async () => {
    setFormError(null)
    setStatusMessage(null)
    setDeleting(true)
    try {
      await removeProfile()
      setForm(EMPTY_FORM)
      setEditOverride(true)
      setStatusMessage('Your profile has been permanently deleted and cleared from this browser.')
    } catch (err) {
      const detail = err?.response?.data?.error || err?.response?.data?.detail || err?.message
      setFormError(detail || 'Unable to delete profile.')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Personal Environmental Profile (Optional)"
        subtitle="Feature 2 · Optional preferences for tailoring general non-medical environmental guidance"
        action={
          <button
            type="button"
            onClick={() => navigate('/recommendations')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs font-medium text-mist hover:bg-surface-2 transition-colors"
          >
            Skip profile
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        }
      />

      <Card padded className="border-amber-soft/60 bg-surface-2">
        <div className="flex items-start gap-2.5 text-xs text-mist">
          <Lock className="w-4 h-4 text-amber shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold text-amber">Privacy &amp; Optional Consent Notice</p>
            <p className="text-muted leading-relaxed">{PRIVACY_NOTICE}</p>
            <p className="text-[11px] text-muted-soft">
              Only an anonymous profile UUID is kept in browser storage (never health fields).
              No account or login is required.
            </p>
          </div>
        </div>
      </Card>

      {statusMessage && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-subtle bg-emerald-subtle px-4 py-3 text-xs text-emerald-soft">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {(formError || error) && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-soft bg-rose-soft px-4 py-3 text-xs text-rose">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{formError || error}</span>
        </div>
      )}

      {loading ? (
        <SkeletonLoader rows={3} />
      ) : error && !profile ? (
        <Card padded>
          <ErrorState
            title="Could not load saved profile"
            description={error}
            onRetry={() => refreshProfile()}
          />
        </Card>
      ) : profile && !isEditing ? (
        <Card padded borderGradient>
          <CardHeader className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <User className="w-4 h-4 text-emerald-soft" />
              <CardTitle>Saved Profile Summary</CardTitle>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleStartEdit}
                className="rounded-lg border border-emerald-subtle bg-emerald-subtle px-3 py-1.5 text-xs font-medium text-emerald-soft hover:bg-surface-3 transition-colors"
              >
                Edit profile
              </button>
              <button
                type="button"
                onClick={handleDelete}
                disabled={deleting}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-soft bg-rose-soft px-3 py-1.5 text-xs font-medium text-rose hover:opacity-90 transition-opacity disabled:opacity-60"
              >
                <Trash2 className="w-3.5 h-3.5" />
                {deleting ? 'Deleting…' : 'Delete my profile'}
              </button>
            </div>
          </CardHeader>

          <CardContent className="space-y-4 text-xs">
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Display name</span>
                <span className="font-semibold text-mist">{profile.nickname || 'Not provided'}</span>
              </div>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Age / Age group</span>
                <span className="font-semibold text-mist">
                  {profile.age != null
                    ? `${profile.age}`
                    : AGE_GROUPS.find((a) => a.value === profile.age_group)?.label || 'Not provided'}
                </span>
              </div>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Outdoor activity</span>
                <span className="font-semibold text-mist capitalize">
                  {profile.outdoor_activity_level || 'Not provided'}
                </span>
              </div>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Typical outdoor time</span>
                <span className="font-semibold text-mist">
                  {OUTDOOR_TIME_BANDS.find((t) => t.value === profile.outdoor_time_band)?.label ||
                    'Not provided'}
                </span>
              </div>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Usual travel mode</span>
                <span className="font-semibold text-mist">
                  {TRAVEL_MODES.find((m) => m.value === profile.travel_mode)?.label || 'Not provided'}
                </span>
              </div>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3">
                <span className="block text-[10px] text-muted-soft">Sensitive health info</span>
                <span className="font-semibold text-mist">
                  {profile.has_sensitive_data
                    ? 'Encrypted on server (hidden by default)'
                    : 'None stored'}
                </span>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-border-soft">
              <span className="text-[11px] text-muted-soft">
                Profile UUID: <code className="font-mono text-mist">{profile.id}</code>
              </span>
              <button
                type="button"
                onClick={() => navigate('/recommendations')}
                className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-soft hover:underline"
              >
                View tailored guidance on Recommendations
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </CardContent>
        </Card>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Section A: Basic Information */}
          <Card padded>
            <CardHeader className="mb-4">
              <CardTitle className="flex items-center gap-2 text-sm">
                <User className="w-4 h-4 text-emerald-soft" />
                A. Basic Information (All Optional)
              </CardTitle>
              <p className="text-xs text-muted">
                Leave any field blank. EcoPulse does not require your name or age.
              </p>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-3 text-xs">
              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Nickname or display name</span>
                <input
                  type="text"
                  maxLength={80}
                  value={form.nickname}
                  onChange={(e) => handleField('nickname', e.target.value)}
                  placeholder="Optional nickname"
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                />
              </label>

              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Age (0–120)</span>
                <input
                  type="number"
                  min={0}
                  max={120}
                  value={form.age}
                  onChange={(e) => handleField('age', e.target.value)}
                  placeholder="Optional"
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                />
              </label>

              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Age group</span>
                <select
                  value={form.age_group}
                  onChange={(e) => handleField('age_group', e.target.value)}
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                >
                  {AGE_GROUPS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
            </CardContent>
          </Card>

          {/* Section B: Outdoor Activity Preferences */}
          <Card padded>
            <CardHeader className="mb-4">
              <CardTitle className="flex items-center gap-2 text-sm">
                <ShieldCheck className="w-4 h-4 text-emerald-soft" />
                B. Outdoor Activity &amp; Travel Preferences (All Optional)
              </CardTitle>
              <p className="text-xs text-muted">
                Used only to tailor wording and ordering of general environmental guidance.
              </p>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-3 text-xs">
              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Outdoor activity level</span>
                <select
                  value={form.outdoor_activity_level}
                  onChange={(e) => handleField('outdoor_activity_level', e.target.value)}
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                >
                  {ACTIVITY_LEVELS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Typical outdoor time</span>
                <select
                  value={form.outdoor_time_band}
                  onChange={(e) => handleField('outdoor_time_band', e.target.value)}
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                >
                  {OUTDOOR_TIME_BANDS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="space-y-1.5">
                <span className="block font-medium text-mist">Usual travel mode</span>
                <select
                  value={form.travel_mode}
                  onChange={(e) => handleField('travel_mode', e.target.value)}
                  className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald"
                >
                  {TRAVEL_MODES.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
            </CardContent>
          </Card>

          {/* Section C: Sensitive Health-Related Information */}
          <Card padded className="border-amber-soft/50">
            <CardHeader className="mb-4">
              <CardTitle className="flex items-center gap-2 text-sm text-amber">
                <Lock className="w-4 h-4" />
                C. Optional Health-Related Information (Sensitive)
              </CardTitle>
              <p className="text-xs text-muted leading-relaxed">
                Completely optional and never required. Collected only with your explicit consent,
                stored encrypted on the backend, never sent to an external AI model, never stored in
                browser localStorage, and never used to diagnose or predict illness.
              </p>
            </CardHeader>

            <CardContent className="space-y-4 text-xs">
              <label className="flex items-start gap-2.5 rounded-lg border border-border-soft bg-surface-2 p-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.sensitive_data_consent}
                  onChange={(e) => handleConsentToggle(e.target.checked)}
                  className="mt-0.5 rounded border-border-soft accent-emerald-500"
                />
                <span className="text-mist leading-relaxed">
                  <strong>Explicit Consent:</strong> I choose to share optional health-related
                  details below. I understand why each field is collected and that EcoPulse never
                  provides medical advice or diagnoses. (Unchecking clears these fields.)
                </span>
              </label>

              <div className="grid gap-4 sm:grid-cols-2">
                <label className="space-y-1.5">
                  <span className="block font-medium text-mist">
                    User-declared health conditions
                  </span>
                  <span className="block text-[11px] text-muted-soft">
                    Why collected: Optional user context only (never used for clinical risk or AI).
                  </span>
                  <input
                    type="text"
                    disabled={!form.sensitive_data_consent}
                    value={form.health_conditions}
                    onChange={(e) => handleField('health_conditions', e.target.value)}
                    placeholder="Comma-separated (optional)"
                    className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist disabled:opacity-50 focus:outline-none focus:ring-1 focus:ring-emerald"
                  />
                </label>

                <label className="space-y-1.5">
                  <span className="block font-medium text-mist">
                    Environmental sensitivities
                  </span>
                  <span className="block text-[11px] text-muted-soft">
                    Why collected: Note sensitivities such as dust, smoke, or heat (optional).
                  </span>
                  <input
                    type="text"
                    disabled={!form.sensitive_data_consent}
                    value={form.environmental_sensitivities}
                    onChange={(e) => handleField('environmental_sensitivities', e.target.value)}
                    placeholder="Comma-separated (optional)"
                    className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist disabled:opacity-50 focus:outline-none focus:ring-1 focus:ring-emerald"
                  />
                </label>

                <label className="space-y-1.5">
                  <span className="block font-medium text-mist">User-reported symptoms</span>
                  <span className="block text-[11px] text-muted-soft">
                    Why collected: Optional self-notes only; never inferred into conditions.
                  </span>
                  <input
                    type="text"
                    disabled={!form.sensitive_data_consent}
                    value={form.reported_symptoms}
                    onChange={(e) => handleField('reported_symptoms', e.target.value)}
                    placeholder="Comma-separated (optional)"
                    className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist disabled:opacity-50 focus:outline-none focus:ring-1 focus:ring-emerald"
                  />
                </label>

                <label className="space-y-1.5">
                  <span className="block font-medium text-mist">Medications currently taken</span>
                  <span className="block text-[11px] text-muted-soft">
                    Why collected: Optional user record only; EcoPulse never gives medication advice.
                  </span>
                  <input
                    type="text"
                    disabled={!form.sensitive_data_consent}
                    value={form.medications}
                    onChange={(e) => handleField('medications', e.target.value)}
                    placeholder="Comma-separated (optional)"
                    className="w-full rounded-lg border border-border-soft bg-surface-2 px-3 py-2 text-xs text-mist disabled:opacity-50 focus:outline-none focus:ring-1 focus:ring-emerald"
                  />
                </label>
              </div>
            </CardContent>
          </Card>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg border border-emerald-subtle bg-emerald-subtle px-4 py-2 text-xs font-semibold text-emerald-soft hover:bg-surface-3 transition-colors disabled:opacity-60"
              >
                {submitting ? 'Saving…' : profileId ? 'Save profile changes' : 'Save profile'}
              </button>
              <button
                type="button"
                onClick={() => navigate('/recommendations')}
                className="rounded-lg border border-border-soft bg-surface-3 px-4 py-2 text-xs font-medium text-mist hover:bg-surface-2 transition-colors"
              >
                Skip profile
              </button>
              {profileId && (
                <button
                  type="button"
                  onClick={() => {
                    setForm(profileToForm(profile))
                    setEditOverride(false)
                  }}
                  className="rounded-lg border border-border-soft px-3 py-2 text-xs text-muted hover:text-mist"
                >
                  Cancel
                </button>
              )}
            </div>

            {profileId && (
              <button
                type="button"
                onClick={handleDelete}
                disabled={deleting}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-soft bg-rose-soft px-3.5 py-2 text-xs font-medium text-rose hover:opacity-90 transition-opacity disabled:opacity-60"
              >
                <Trash2 className="w-3.5 h-3.5" />
                {deleting ? 'Deleting…' : 'Delete my profile'}
              </button>
            )}
          </div>
        </form>
      )}
    </div>
  )
}

export default ProfilePage
