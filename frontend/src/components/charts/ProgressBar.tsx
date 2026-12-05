/**
 * Progress Bar Component
 *
 * Displays target achievement as a colored progress bar.
 * Color-coded: green (>100%), blue (80-100%), yellow (50-80%), red (<50%)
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

  // Determine color based on achievement
  const getColor = () => {
    if (displayPercentage >= 100) return 'bg-green-500';
    if (displayPercentage >= 80) return 'bg-blue-500';
    if (displayPercentage >= 50) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const getTextColor = () => {
    if (displayPercentage >= 100) return 'text-green-700';
    if (displayPercentage >= 80) return 'text-blue-700';
    if (displayPercentage >= 50) return 'text-yellow-700';
    return 'text-red-700';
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
