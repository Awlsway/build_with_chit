/**
 * Cutoff Date Banner Component
 *
 * Displays the MIS data cutoff date prominently.
 * Fetches cutoff information from the data sources status API.
 * Shows the date that the MIS data is current through.
 */

import React, { useState, useEffect } from 'react';

export function CutoffDateBanner() {
  const [cutoffDate, setCutoffDate] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchCutoffDate() {
      try {
        const response = await fetch('/api/data-sources/status', { credentials: 'same-origin' });
        if (response.ok) {
          const status = await response.json();
          if (status.snapshot?.cutoff?.date) {
            setCutoffDate(status.snapshot.cutoff.date);
          }
        }
      } catch (e) {
        // Silent fail - cutoff date is informational
      } finally {
        setLoading(false);
      }
    }

    fetchCutoffDate();
  }, []);

  if (loading || !cutoffDate) return null;

  // Format date: "2026-06-30" -> "June 2026"
  const formatDate = (isoDate: string): string => {
    try {
      const date = new Date(isoDate);
      return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long' });
    } catch {
      return isoDate;
    }
  };

  return (
    <div className="bg-indigo-50 border border-indigo-200 rounded-lg px-3 py-2 sm:px-4 sm:py-3 print:hidden">
      <div className="flex items-center gap-2 justify-center sm:justify-start">
        <svg
          className="w-4 h-4 sm:w-5 sm:h-5 text-indigo-600 flex-shrink-0"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
          />
        </svg>
        <p className="text-xs sm:text-sm font-medium text-indigo-900">
          Data as of: <span className="font-semibold">{formatDate(cutoffDate)}</span>
        </p>
      </div>
    </div>
  );
}
