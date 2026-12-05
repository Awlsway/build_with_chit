/**
 * Cross-Checks Report Component
 *
 * Displays MIS-LMIS cross-check audit data:
 * - Summary cards (total/passed/failed checks)
 * - Checks table with status and failure counts
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import type { Check } from '../../types';

interface CrossChecksReportProps {
  year: number | null;
}

export function CrossChecksReport({ year }: CrossChecksReportProps) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (year === null) return; // Wait for year to load

    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch(`/api/audit-print-data?year=${year}`, {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load cross-checks');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version, year]);

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading cross-checks...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <h2 className="font-bold text-lg">Cross-Checks ({data.checks.length} rules)</h2>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-slate-50 border rounded-lg p-4">
          <p className="text-xs text-slate-600 mb-1">Total Checks</p>
          <p className="text-2xl font-bold">{data.summary.totalChecks}</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <p className="text-xs text-green-600 mb-1">Passed</p>
          <p className="text-2xl font-bold text-green-900">{data.summary.passed}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-4">
          <p className="text-xs text-rose-600 mb-1">Failed</p>
          <p className="text-2xl font-bold text-rose-900">{data.summary.failed}</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
          <p className="text-xs text-orange-600 mb-1">Total Failures</p>
          <p className="text-2xl font-bold text-orange-900">{data.summary.totalFailures || 0}</p>
        </div>
      </div>

      {/* Checks Table */}
      <div className="overflow-auto max-h-96 border rounded">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2">CCID</th>
              <th className="text-left p-2">Description</th>
              <th className="text-left p-2">Category</th>
              <th className="text-center p-2">Status</th>
              <th className="text-right p-2">Failures</th>
            </tr>
          </thead>
          <tbody>
            {data.checks.map((check: Check) => (
              <tr key={check.ccid} className="border-b hover:bg-slate-50">
                <td className="p-2 font-medium">{check.ccid}</td>
                <td className="p-2 text-xs">{check.description}</td>
                <td className="p-2 text-xs text-slate-600">{check.category}</td>
                <td className="p-2 text-center">
                  <span className={`px-2 py-1 rounded text-xs font-medium ${
                    check.status === 'pass' ? 'bg-green-100 text-green-700' :
                    check.status === 'fail' ? 'bg-rose-100 text-rose-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {check.status}
                  </span>
                </td>
                <td className="p-2 text-right font-medium">{check.failureCount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
