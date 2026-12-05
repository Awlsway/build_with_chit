/**
 * Progress Bar Component (Skeleton for WP-06B)
 *
 * Placeholder for progress bar visualization.
 * Will be implemented in WP-06B for target achievement display.
 */

import React from 'react';

interface ProgressBarProps {
  value?: number;
  max?: number;
  label?: string;
}

export function ProgressBar({ value, max, label }: ProgressBarProps) {
  return (
    <div className="border rounded-lg p-2 bg-slate-50">
      <p className="text-xs text-slate-600">{label || 'Progress'} (Coming in WP-06B)</p>
    </div>
  );
}
