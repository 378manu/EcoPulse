import { Component } from 'react'
import { Routes, Route } from 'react-router-dom'
import AppLayout from '@/components/layout/AppLayout'
import OverviewPage from '@/pages/Overview'
import EnvironmentalMapPage from '@/pages/EnvironmentalMapPage'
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
            <h2 className="text-sm font-semibold text-rose">Something went wrong rendering the view</h2>
            <p className="text-xs text-muted">{this.state.error?.message || 'Unexpected render error'}</p>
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

function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<OverviewPage />} />
          <Route path="map" element={<EnvironmentalMapPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </ErrorBoundary>
  )
}

export default App
