import { useMemo } from 'react'
import { LineChart } from '@/components/charts/LineChart'
import { chartTheme } from '@/lib/chartSetup'
import { DEMO_AIR_QUALITY_TREND } from '@/lib/demoData'

export function AirQualityTrendChart({ className, height = 260 }) {
  const data = useMemo(
    () => ({
      labels: DEMO_AIR_QUALITY_TREND.map((p) => p.time),
      datasets: [
        {
          label: 'Air Quality Index',
          data: DEMO_AIR_QUALITY_TREND.map((p) => p.aqi),
          borderColor: '#34d399',
          backgroundColor: 'rgba(52, 211, 153, 0.12)',
          pointBackgroundColor: '#34d399',
          pointBorderColor: '#070c0a',
          pointBorderWidth: 2,
          pointRadius: 3,
          pointHoverRadius: 5,
          fill: true,
          tension: 0.35,
          borderWidth: 2,
        },
      ],
    }),
    []
  )

  const options = useMemo(
    () => ({
      scales: {
        ...chartTheme.scales,
        y: {
          ...chartTheme.scales.y,
          min: 0,
          max: 120,
          title: { display: true, text: 'AQI', color: '#8ba79a', font: { size: 10, weight: 600 } },
        },
      },
    }),
    []
  )

  return (
    <div className={className}>
      <LineChart data={data} options={options} height={height} />
      <p className="mt-2 text-[10px] text-muted italic">
        Demonstration data — not live measurements
      </p>
    </div>
  )
}

export default AirQualityTrendChart
