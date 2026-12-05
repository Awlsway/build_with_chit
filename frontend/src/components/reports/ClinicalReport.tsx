/**
 * Clinical KPIs Report Component
 *
 * Displays all 98 clinical KPI indicators with:
 * - Key KPI summary cards
 * - Full KPI table with targets and achievement
 * - Automatic refresh when data changes
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import type { KPI } from '../../types';

interface ClinicalReportProps {
  period: string;
  year: number | null;
}

export function ClinicalReport({ period, year }: ClinicalReportProps) {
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
        const response = await fetch(`/api/data?period=${period}&year=${year}`, {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load clinical data');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version, period, year]); // Reload when snapshot version, period, or year changes

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading clinical data...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="font-bold text-lg">Clinical KPIs ({data.kpis.length} indicators)</h2>
        <span className="text-xs text-slate-500">Reporting year: {data.reportingYear} · Period: {data.period}</span>
      </div>

      {/* Key KPI Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4">
          <p className="text-xs text-indigo-600 font-medium mb-1">Prevention Reach</p>
          <p className="text-2xl font-bold text-indigo-900">{data.kpis[0]?.value ?? '-'}</p>
        </div>
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-xs text-blue-600 font-medium mb-1">HIV Testing</p>
          <p className="text-2xl font-bold text-blue-900">{data.kpis[5]?.value ?? '-'}</p>
        </div>
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
          <p className="text-xs text-purple-600 font-medium mb-1">HIV Positive</p>
          <p className="text-2xl font-bold text-purple-900">{data.kpis[10]?.value ?? '-'}</p>
        </div>
      </div>

      {/* All KPIs Table */}
      <div className="overflow-auto max-h-96 border rounded">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2">R.No</th>
              <th className="text-left p-2">Indicator</th>
              <th className="text-right p-2">Value</th>
              <th className="text-right p-2">Target</th>
              <th className="text-right p-2">Achievement</th>
            </tr>
          </thead>
          <tbody>
            {data.kpis.map((kpi: KPI) => (
              <tr key={kpi.r_no} className="border-b hover:bg-slate-50">
                <td className="p-2">{kpi.r_no}</td>
                <td className="p-2 text-xs">{kpi.indicator}</td>
                <td className="p-2 text-right font-medium">{kpi.value ?? '-'}</td>
                <td className="p-2 text-right text-slate-600">{kpi.target ?? '-'}</td>
                <td className="p-2 text-right">
                  {kpi.achievement_pct ? `${kpi.achievement_pct.toFixed(1)}%` : '-'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
