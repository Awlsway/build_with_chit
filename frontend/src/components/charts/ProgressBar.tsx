/**
 * Progress Bar Component
 *
 * Displays target achievement as a colored progress bar.
 * Color-coded based on achievement percentage:
 * - Green: >= 100% (above target)
 * - Yellow: 80-99% (on target)
 * - Red: < 80% (below target)
 */

import React from 'react';

interface ProgressBarProps {
  value?: number | null;
  target?: number | null;
  showPercentage?: boolean;
  compact?: boolean;
}

export const ProgressBar = React.memo(({ value, target, showPercentage = true, compact = false }: ProgressBarProps) => {
  // Handle null/undefined values
  if (value === null || value === undefined || target === null || target === undefined || target === 0) {
    return (
      <div className={`${compact ? 'text-xs' : 'text-sm'} text-slate-400`}>
        -
      </div>
    );
  }

  const percentage = Math.min((value / target) * 100, 100);
  const displayPercentage = (value / target) * 100; // Can exceed 100% for display

  // Determine color based on achievement (3-level spec: green >= 100%, yellow 80-99%, red < 80%)
  const getColor = () => {
    if (displayPercentage >= 100) return 'bg-emerald-500';
    if (displayPercentage >= 80) return 'bg-amber-500';
    return 'bg-rose-500';
  };

  const getTextColor = () => {
    if (displayPercentage >= 100) return 'text-emerald-700';
    if (displayPercentage >= 80) return 'text-amber-700';
    return 'text-rose-700';
  };

  if (compact) {
    return (
      <div className="flex items-center gap-2">
        <div className="flex-1 bg-slate-200 rounded-full h-2 min-w-[60px]">
          <div
            className={`h-2 rounded-full transition-all ${getColor()}`}
            style={{ width: `${percentage}%` }}
          />
        </div>
        {showPercentage && (
          <span className={`text-xs font-medium ${getTextColor()} min-w-[45px] text-right`}>
            {displayPercentage.toFixed(1)}%
          </span>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs text-slate-600">
        <span>Target: {target.toLocaleString()}</span>
        <span>Actual: {value.toLocaleString()}</span>
      </div>
      <div className="bg-slate-200 rounded-full h-3">
        <div
          className={`h-3 rounded-full transition-all ${getColor()}`}
          style={{ width: `${percentage}%` }}
        />
      </div>
      {showPercentage && (
        <div className={`text-sm font-medium text-center ${getTextColor()}`}>
          {displayPercentage.toFixed(1)}%
        </div>
      )}
    </div>
  );
});

ProgressBar.displayName = 'ProgressBar';
