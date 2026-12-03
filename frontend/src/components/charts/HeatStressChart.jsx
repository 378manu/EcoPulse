import { useMemo } from 'react'
import { BarChart } from '@/components/charts/BarChart'
import { chartTheme } from '@/lib/chartSetup'
import { DEMO_HEAT_STRESS } from '@/lib/demoData'

export function HeatStressChart({ className, height = 260 }) {
  const data = useMemo(
    () => ({
      labels: DEMO_HEAT_STRESS.map((p) => `${p.hour}:00`),
      datasets: [
        {
          label: 'Heat stress index',
          data: DEMO_HEAT_STRESS.map((p) => p.stress),
          backgroundColor: '#f59e0b',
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
          max: 50,
          title: { display: true, text: 'Index', color: '#8ba79a', font: { size: 10, weight: 600 } },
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

export default HeatStressChart
