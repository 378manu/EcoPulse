import { Routes, Route } from 'react-router-dom'
import AppLayout from '@/components/layout/AppLayout'
import OverviewPage from '@/pages/Overview'
import EnvironmentalMapPage from '@/pages/EnvironmentalMapPage'
import AirQualityPage from '@/pages/AirQualityPage'
import HeatClimatePage from '@/pages/HeatClimatePage'
import AnalyticsPage from '@/pages/AnalyticsPage'
import DigitalTwinPage from '@/pages/DigitalTwinPage'
import CommunityReportsPage from '@/pages/CommunityReportsPage'
import SettingsPage from '@/pages/SettingsPage'
import NotFoundPage from '@/pages/NotFoundPage'

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<OverviewPage />} />
        <Route path="map" element={<EnvironmentalMapPage />} />
        <Route path="air-quality" element={<AirQualityPage />} />
        <Route path="heat-climate" element={<HeatClimatePage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="digital-twin" element={<DigitalTwinPage />} />
        <Route path="community" element={<CommunityReportsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export default App
