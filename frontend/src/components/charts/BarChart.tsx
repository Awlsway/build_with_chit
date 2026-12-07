/**
 * Bar Chart Component
 *
 * Displays categorical breakdowns as a bar chart.
 * Used for age groups and service-point distributions.
 */

import React, { useMemo } from 'react';
import { BarChart as RechartsBarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

interface BarChartProps {
  data: Record<string, number>;
  title?: string;
  color?: string;
  valueLabel?: string;
}

const DEFAULT_COLOR = '#3b82f6'; // blue-500

export const BarChart = React.memo(({ data, title, color = DEFAULT_COLOR, valueLabel = 'Count' }: BarChartProps) => {
  const chartData = useMemo(() => {
    if (!data || Object.keys(data).length === 0) return [];

    return Object.entries(data)
      .filter(([_, value]) => value > 0) // Only show non-zero values
      .map(([name, value]) => ({ name, value }))
      .sort((a, b) => {
        // Try to sort age groups naturally (e.g., "0-14" before "15-24")
        const aMatch = a.name.match(/^(\d+)/);
        const bMatch = b.name.match(/^(\d+)/);
        if (aMatch && bMatch) {
          return parseInt(aMatch[1]) - parseInt(bMatch[1]);
        }
        // Otherwise sort by value descending
        return b.value - a.value;
      });
  }, [data]);

  if (chartData.length === 0) {
    return (
      <div className="border rounded-lg p-4 bg-slate-50">
        <p className="text-sm text-slate-500 text-center">{title || 'Bar Chart'}: No data</p>
      </div>
    );
  }

  // If only one category, show as a simple badge
  if (chartData.length === 1) {
    return (
      <div className="border rounded-lg p-4 bg-slate-50">
        {title && <p className="text-sm font-medium text-slate-700 mb-2">{title}</p>}
        <div className="flex items-center justify-center">
          <div className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-blue-100 text-blue-900">
            <span className="font-medium">{chartData[0].name}:</span>
            <span className="text-lg font-bold">{chartData[0].value.toLocaleString()}</span>
          </div>
        </div>
      </div>
    );
  }

  // Calculate appropriate height based on number of categories
  const height = Math.max(200, chartData.length * 30 + 80);

  return (
    <div className="border rounded-lg p-4 bg-white">
      {title && <p className="text-sm font-medium text-slate-700 mb-2">{title}</p>}
      <ResponsiveContainer width="100%" height={height}>
        <RechartsBarChart
          data={chartData}
          layout="vertical"
          margin={{ top: 5, right: 30, left: 10, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis type="number" stroke="#64748b" />
          <YAxis
            dataKey="name"
            type="category"
            stroke="#64748b"
            width={80}
            tick={{ fontSize: 12 }}
          />
          <Tooltip
            formatter={(value: number) => [value.toLocaleString(), valueLabel]}
            contentStyle={{ backgroundColor: 'white', border: '1px solid #e2e8f0', borderRadius: '0.5rem' }}
          />
          <Bar dataKey="value" fill={color} radius={[0, 4, 4, 0]}>
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={color} opacity={0.8 + (index * 0.2 / chartData.length)} />
            ))}
          </Bar>
        </RechartsBarChart>
      </ResponsiveContainer>
    </div>
  );
});

BarChart.displayName = 'BarChart';
