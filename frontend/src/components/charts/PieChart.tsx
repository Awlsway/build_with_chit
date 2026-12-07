/**
 * Pie Chart Component
 *
 * Displays categorical breakdowns as a pie chart.
 * Used for gender and risk-group distributions.
 */

import React, { useMemo } from 'react';
import { PieChart as RechartsaPieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';

interface PieChartProps {
  data: Record<string, number>;
  title?: string;
  colors?: string[];
}

const DEFAULT_COLORS = [
  '#3b82f6', // blue-500
  '#ec4899', // pink-500
  '#8b5cf6', // violet-500
  '#f59e0b', // amber-500
  '#10b981', // emerald-500
  '#ef4444', // red-500
  '#06b6d4', // cyan-500
  '#f97316', // orange-500
];

export const PieChart = React.memo(({ data, title, colors = DEFAULT_COLORS }: PieChartProps) => {
  const chartData = useMemo(() => {
    if (!data || Object.keys(data).length === 0) return [];

    return Object.entries(data)
      .filter(([_, value]) => value > 0) // Only show non-zero values
      .map(([name, value]) => ({ name, value }))
      .sort((a, b) => b.value - a.value); // Sort by value descending
  }, [data]);

  if (chartData.length === 0) {
    return (
      <div className="border rounded-lg p-4 bg-slate-50">
        <p className="text-sm text-slate-500 text-center">{title || 'Pie Chart'}: No data</p>
      </div>
    );
  }

  // If only one category, show as a simple badge instead of a pie chart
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

  return (
    <div className="border rounded-lg p-4 bg-white">
      {title && <p className="text-sm font-medium text-slate-700 mb-2">{title}</p>}
      <ResponsiveContainer width="100%" height={200}>
        <RechartsaPieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="50%"
            labelLine={false}
            label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
            outerRadius={60}
            fill="#8884d8"
            dataKey="value"
          >
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={colors[index % colors.length]} />
            ))}
          </Pie>
          <Tooltip
            formatter={(value: number) => value.toLocaleString()}
            contentStyle={{ backgroundColor: 'white', border: '1px solid #e2e8f0', borderRadius: '0.5rem' }}
          />
          <Legend
            verticalAlign="bottom"
            height={36}
            formatter={(value, entry: any) => `${value}: ${entry.payload.value.toLocaleString()}`}
          />
        </RechartsaPieChart>
      </ResponsiveContainer>
    </div>
  );
});

PieChart.displayName = 'PieChart';
