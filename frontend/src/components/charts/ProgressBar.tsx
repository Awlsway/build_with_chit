/**
 * Progress Bar Component
 *
 * Visual progress bar for target achievement display.
 * Color-coded based on achievement percentage:
 * - Green: >= 100% (above target)
 * - Yellow: 80-99% (on target)
 * - Red: < 80% (below target)
 */

import React from 'react';

interface ProgressBarProps {
  value: number;
  max?: number;
  label?: string;
  showPercentage?: boolean;
}

export function ProgressBar({ value, max = 100, label, showPercentage = true }: ProgressBarProps) {
  const percentage = Math.min((value / max) * 100, 100);

  // Determine color based on achievement
  let colorClass = 'bg-rose-500'; // Red for < 80%
  if (percentage >= 100) {
    colorClass = 'bg-emerald-500'; // Green for >= 100%
  } else if (percentage >= 80) {
    colorClass = 'bg-amber-500'; // Yellow for 80-99%
  }

  return (
    <div className="w-full">
      {label && <p className="text-xs text-slate-600 mb-1">{label}</p>}
      <div className="flex items-center gap-2">
        <div className="flex-1 bg-slate-200 rounded-full h-4 overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${colorClass}`}
            style={{ width: `${percentage}%` }}
          />
        </div>
        {showPercentage && (
          <span className="text-xs font-medium text-slate-700 w-12 text-right">
            {percentage.toFixed(1)}%
          </span>
        )}
      </div>
    </div>
  );
}
