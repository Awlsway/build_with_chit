/**
 * Print Header Component
 *
 * Displays report metadata in print view only.
 * Includes: report title, reporting year, period, snapshot version, print date.
 */

import React from 'react';

interface PrintHeaderProps {
  reportTitle: string;
  reportingYear: number | string;
  period: string;
  snapshotVersion?: string;
}

export function PrintHeader({
  reportTitle,
  reportingYear,
  period,
  snapshotVersion,
}: PrintHeaderProps) {
  const printDate = new Date().toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });

  return (
    <div className="hidden print:block print:mb-4 print:pb-2 print:border-b-2 print:border-slate-300">
      <h1 className="text-2xl font-bold text-slate-900 mb-2">{reportTitle}</h1>
      <div className="text-sm text-slate-600 space-y-1">
        <div className="flex justify-between">
          <span>
            <strong>Reporting Year:</strong> {reportingYear}
          </span>
          <span>
            <strong>Period:</strong> {period}
          </span>
        </div>
        {snapshotVersion && (
          <div>
            <strong>Snapshot Version:</strong> {snapshotVersion}
          </div>
        )}
        <div>
          <strong>Printed:</strong> {printDate}
        </div>
      </div>
    </div>
  );
}
