/**
 * Bar Chart Component (Skeleton for WP-06B)
 *
 * Placeholder for bar chart visualization.
 * Will be implemented in WP-06B with Recharts library.
 */

import React from 'react';

interface BarChartProps {
  data?: any[];
  title?: string;
}

export function BarChart({ data, title }: BarChartProps) {
  return (
    <div className="border rounded-lg p-4 bg-slate-50">
      <p className="text-sm text-slate-600">{title || 'Bar Chart'} (Coming in WP-06B)</p>
    </div>
  );
}
