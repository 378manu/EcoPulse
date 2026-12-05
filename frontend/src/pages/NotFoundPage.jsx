import { AlertTriangle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { SectionTitle } from '@/components/common/SectionTitle'

export function NotFoundPage() {
  return (
    <div className="flex flex-col items-center justify-center text-center py-20">
      <div className="flex items-center justify-center w-16 h-16 rounded-full border border-border-subtle bg-risk-very-high-tint text-risk-very-high mb-4">
        <AlertTriangle className="w-8 h-8" />
      </div>
      <SectionTitle title="Page not found" subtitle="The requested route doesn't exist yet" />
      <p className="text-xs text-text-secondary max-w-xs mt-1">
        Check the URL or return to the overview dashboard.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors"
      >
        <span className="w-3 h-3 text-text-primary">←</span> Back to overview
      </Link>
    </div>
  )
}

export default NotFoundPage
