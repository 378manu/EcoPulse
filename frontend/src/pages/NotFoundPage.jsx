import { AlertTriangle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { SectionTitle } from '@/components/common/SectionTitle'

export function NotFoundPage() {
  return (
    <div className="flex flex-col items-center justify-center text-center py-20">
      <div className="flex items-center justify-center w-16 h-16 rounded-full border border-border-soft bg-surface-2 text-rose-soft mb-4">
        <AlertTriangle className="w-8 h-8" />
      </div>
      <SectionTitle title="Page not found" subtitle="The requested route doesn't exist yet" />
      <p className="text-xs text-muted max-w-xs">
        Check the URL or return to the overview dashboard.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex items-center gap-2 rounded-lg border border-border-soft bg-surface-3 px-4 py-2 text-xs text-mist hover:bg-surface-2 transition-colors"
      >
        <span className="w-3 h-3 text-muted-soft">←</span> Back to overview
      </Link>
    </div>
  )
}

export default NotFoundPage
