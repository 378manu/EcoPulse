import { useMemo } from 'react'
import { BarChart } from '@/components/charts/BarChart'
import { chartTheme } from '@/lib/chartSetup'
import { DEMO_RISK_COMPARISON } from '@/lib/demoData'

export function RiskComparisonChart({ className, height = 260 }) {
  const data = useMemo(
    () => ({
      labels: DEMO_RISK_COMPARISON.map((d) => d.domain),
      datasets: [
        {
          label: 'Risk score',
          data: DEMO_RISK_COMPARISON.map((d) => d.score),
          backgroundColor: DEMO_RISK_COMPARISON.map((d) => {
            const key = d.label.toLowerCase()
            return key === 'low'
              ? 'rgba(52, 211, 153, 0.85)'
              : key === 'moderate'
              ? 'rgba(245, 158, 11, 0.85)'
              : 'rgba(244, 63, 94, 0.85)'
          }),
          borderWidth: 0,
          borderRadius: 6,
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
          max: 100,
          title: { display: true, text: 'Score (0–100)', color: '#8ba79a', font: { size: 10, weight: 600 } },
        },
      },
    }),
    []
  )

  return (
    <div className={className}>
      <BarChart data={data} options={options} height={height} />
      <p className="mt-2 text-[10px] text-muted italic">
        Demonstration data — not live measurements
      </p>
    </div>
  )
}

export default RiskComparisonChart
