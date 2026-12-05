/**
 * Pie Chart Component (Skeleton for WP-06B)
 *
 * Placeholder for pie chart visualization.
 * Will be implemented in WP-06B with Recharts library.
 */

import React from 'react';

interface PieChartProps {
  data?: any[];
  title?: string;
}

export function PieChart({ data, title }: PieChartProps) {
  return (
    <div className="border rounded-lg p-4 bg-slate-50">
      <p className="text-sm text-slate-600">{title || 'Pie Chart'} (Coming in WP-06B)</p>
    </div>
  );
}
