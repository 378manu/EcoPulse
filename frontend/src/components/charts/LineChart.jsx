import { Line } from 'react-chartjs-2'
import { cn } from '@/utils/cn'
import { chartTheme } from '@/lib/chartSetup'

export function LineChart({
  data,
  options = {},
  height = 260,
  className,
  ...props
}) {
  const mergedOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: 'nearest', axis: 'x', intersect: false },
    ...chartTheme,
    ...options,
    scales: {
      ...chartTheme.scales,
      ...options.scales,
    },
  }

  return (
    <div className={cn('relative', className)} style={{ height }}>
      <Line
        data={data}
        options={mergedOptions}
        plugins={[]}
        role="img"
        aria-label={`${data.datasets.map((dataset) => dataset.label).join(', ')} line chart`}
        {...props}
      />
    </div>
  )
}

export default LineChart
