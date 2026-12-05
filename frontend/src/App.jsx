import { Component } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import AppLayout from '@/components/layout/AppLayout'
import HomePage from '@/pages/HomePage'
import MonitoringPage from '@/pages/MonitoringPage'
import RecommendationsPage from '@/pages/RecommendationsPage'
import RiskMapPage from '@/pages/RiskMapPage'
import CSIPage from '@/pages/CSIPage'
import ExplanationPage from '@/pages/ExplanationPage'
import ProfilePage from '@/pages/ProfilePage'
import NotFoundPage from '@/pages/NotFoundPage'

class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-canvas text-mist flex items-center justify-center p-6">
          <div className="max-w-md rounded-xl border border-rose-soft bg-surface p-6 space-y-3">
            <h2 className="text-sm font-semibold text-rose">
              Something went wrong rendering the view
            </h2>
            <p className="text-xs text-muted">
              {this.state.error?.message || 'Unexpected render error'}
            </p>
            <button
              type="button"
              onClick={() => this.setState({ error: null })}
              className="rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs text-mist hover:bg-surface-2"
            >
              Try again
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

export function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<HomePage />} />
          <Route path="monitoring" element={<MonitoringPage />} />
          <Route path="recommendations" element={<RecommendationsPage />} />
          <Route path="risk-map" element={<RiskMapPage />} />
          <Route path="csi" element={<CSIPage />} />
          <Route path="explanation" element={<ExplanationPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="map" element={<Navigate to="/risk-map" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </ErrorBoundary>
  )
}

export default App
