import { useMemo } from 'react'
import { LineChart } from '@/components/charts/LineChart'
import { chartTheme } from '@/lib/chartSetup'
import { DEMO_TEMPERATURE_TREND } from '@/lib/demoData'

export function TemperatureTrendChart({ className, height = 260 }) {
  const data = useMemo(
    () => ({
      labels: DEMO_TEMPERATURE_TREND.map((p) => p.time),
      datasets: [
        {
          label: 'Temperature (°C)',
          data: DEMO_TEMPERATURE_TREND.map((p) => p.temp),
          borderColor: '#818cf8',
          backgroundColor: 'rgba(129, 140, 248, 0.12)',
          pointBackgroundColor: '#818cf8',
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
          title: { display: true, text: '°C', color: '#8ba79a', font: { size: 10, weight: 600 } },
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

export default TemperatureTrendChart
