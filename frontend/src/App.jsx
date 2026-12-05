import { Routes, Route } from 'react-router-dom'
import AppLayout from '@/components/layout/AppLayout'
import OverviewPage from '@/pages/Overview'
import EnvironmentalMapPage from '@/pages/EnvironmentalMapPage'
import NotFoundPage from '@/pages/NotFoundPage'

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<OverviewPage />} />
        <Route path="map" element={<EnvironmentalMapPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
