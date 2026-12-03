/**
 * Registers the Chart.js controllers, elements, scales and plugins required
 * by EcoPulse chart components. Imported once for its side effect.
 */

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Filler,
  Tooltip,
  Legend,
  Title,
} from 'chart.js';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Filler,
  Tooltip,
  Legend,
  Title
);

/**
 * EcoPulse chart theme shared across Chart.js instances.
 */
export const chartTheme = {
  color: '#dbe7e1',
  borderColor: '#1d2c25',
  font: {
    family:
      'ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif',
    size: 11,
    color: '#8ba79a',
  },
  plugins: {
    legend: {
      labels: {
        color: '#8ba79a',
        font: { size: 11, weight: '500' },
        boxWidth: 10,
        padding: 16,
      },
    },
    tooltip: {
      backgroundColor: '#111e19',
      titleColor: '#dbe7e1',
      bodyColor: '#b8cbc1',
      borderColor: '#21322b',
      borderWidth: 1,
      padding: 10,
      displayColors: false,
      usePointStyle: true,
      cornerRadius: 8,
    },
  },
  scales: {
    x: {
      grid: { color: '#1d2c25', drawBorder: false },
      ticks: { color: '#8ba79a', font: { size: 10 } },
    },
    y: {
      grid: { color: '#1d2c25', drawBorder: false },
      ticks: { color: '#8ba79a', font: { size: 10 } },
    },
  },
};
