/**
 * Targets/Mx-ID Dedicated Comparison View Component
 *
 * Displays KPIs with targets in a dedicated comparison view:
 * - Target vs achievement comparison table
 * - Visual progress indicators (progress bars)
 * - Status color-coding (green/yellow/red)
 * - Sortable columns
 * - Filter by status
 * - Summary cards
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { ProgressBar } from '../charts/ProgressBar';
import { PrintButton } from '../ui/PrintButton';
import { PrintHeader } from '../ui/PrintHeader';
import { ExportButtons } from '../ui/ExportButtons';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { exportTargetsToExcel } from '../../utils/exportToExcel';
import { exportToPdf } from '../../utils/exportToPdf';
import type { KPI } from '../../types';

interface TargetsViewProps {
  period: string;
  year: number | null;
}

type SortField = 'r_no' | 'indicator' | 'value' | 'target' | 'achievement_pct' | 'remaining';
type SortDirection = 'asc' | 'desc';
type StatusFilter = 'all' | 'above' | 'on' | 'below';

export function TargetsView({ period, year }: TargetsViewProps) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Sorting state
  const [sortField, setSortField] = useState<SortField>('r_no');
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc');

  // Filter state
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');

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
          setError(result.detail?.message || 'Failed to load targets data');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version, period, year]);

  // Export handlers
  const handleExportExcel = useCallback(() => {
    if (data && year !== null) {
      exportTargetsToExcel(data, year, period);
    }
  }, [data, year, period]);

  const handleExportPdf = useCallback(() => {
    if (year !== null) {
      exportToPdf('targets_comparison', year);
    }
  }, [year]);

  // Reload function for error retry
  const reloadData = useCallback(() => {
    if (year === null) return;
    setLoading(true);
    setError('');
    fetch(`/api/data?period=${period}&year=${year}`, {credentials: 'same-origin'})
      .then(async response => {
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load targets data');
        }
      })
      .catch(() => setError('Cannot connect to server'))
      .finally(() => setLoading(false));
  }, [period, year]);

  if (loading) return <LoadingSpinner message="Loading targets data..." />;
  if (error) return <ErrorMessage message={error} onRetry={reloadData} title="Failed to load targets data" />;
  if (!data) return null;

  // Filter to KPIs with targets only
  const kpisWithTargets = data.kpis.filter((kpi: KPI) => kpi.target != null && kpi.target > 0);

  // Calculate remaining and status for each KPI
  const enrichedKpis = kpisWithTargets.map((kpi: KPI) => {
    const remaining = Math.max(0, (kpi.target || 0) - (kpi.value || 0));
    const achievementPct = kpi.achievement_pct || 0;

    let status: 'above' | 'on' | 'below';
    if (achievementPct >= 100) {
      status = 'above';
    } else if (achievementPct >= 80) {
      status = 'on';
    } else {
      status = 'below';
    }

    return {
      ...kpi,
      remaining,
      status,
    };
  });

  // Apply status filter
  const filteredKpis = enrichedKpis.filter((kpi) => {
    if (statusFilter === 'all') return true;
    return kpi.status === statusFilter;
  });

  // Apply sorting
  const sortedKpis = [...filteredKpis].sort((a, b) => {
    let aVal: any = a[sortField];
    let bVal: any = b[sortField];

    // Handle null/undefined values
    if (aVal == null) aVal = 0;
    if (bVal == null) bVal = 0;

    // String comparison for indicator
    if (sortField === 'indicator') {
      return sortDirection === 'asc'
        ? String(aVal).localeCompare(String(bVal))
        : String(bVal).localeCompare(String(aVal));
    }

    // Numeric comparison
    const diff = Number(aVal) - Number(bVal);
    return sortDirection === 'asc' ? diff : -diff;
  });

  // Calculate summary statistics
  const totalTargets = enrichedKpis.length;
  const achievedCount = enrichedKpis.filter((kpi) => kpi.status === 'above').length;
  const belowCount = enrichedKpis.filter((kpi) => kpi.status === 'below').length;
  const onTargetCount = enrichedKpis.filter((kpi) => kpi.status === 'on').length;

  // Handle column header click for sorting
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      // Toggle direction if same field
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      // New field, default to ascending
      setSortField(field);
      setSortDirection('asc');
    }
  };

  // Get status badge color and text
  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'above':
        return <span className="text-xs font-medium px-2 py-1 rounded bg-emerald-100 text-emerald-700">Above Target</span>;
      case 'on':
        return <span className="text-xs font-medium px-2 py-1 rounded bg-amber-100 text-amber-700">On Target</span>;
      case 'below':
        return <span className="text-xs font-medium px-2 py-1 rounded bg-rose-100 text-rose-700">Below Target</span>;
      default:
        return <span className="text-xs font-medium px-2 py-1 rounded bg-slate-100 text-slate-700">Unknown</span>;
    }
  };

  // Sort indicator icon
  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return <span className="text-slate-300">↕</span>;
    return <span className="text-indigo-600">{sortDirection === 'asc' ? '↑' : '↓'}</span>;
  };

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      {/* Print Header (visible only in print) */}
      <PrintHeader
        reportTitle="Targets Comparison Report"
        reportingYear={data.reportingYear}
        period={data.period}
        snapshotVersion={version}
      />

      {/* Screen Header */}
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3 print:hidden">
        <h2 className="font-bold text-lg sm:text-xl">Targets Comparison ({sortedKpis.length} of {totalTargets} KPIs shown)</h2>
        <div className="flex flex-col sm:flex-row sm:items-center gap-2">
          <span className="text-xs text-slate-500">Reporting year: {data.reportingYear} · Period: {data.period}</span>
          <div className="flex items-center gap-2">
            <ExportButtons
              onExportExcel={handleExportExcel}
              onExportPdf={handleExportPdf}
              disabled={loading || !data}
            />
            <PrintButton />
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 print:break-inside-avoid">
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-slate-600 font-medium mb-1">Total Targets</p>
          <p className="text-xl sm:text-2xl font-bold text-slate-900">{totalTargets}</p>
        </div>
        <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-emerald-600 font-medium mb-1">Above Target</p>
          <p className="text-xl sm:text-2xl font-bold text-emerald-900">{achievedCount}</p>
          <p className="text-xs text-emerald-600 mt-1">{totalTargets > 0 ? ((achievedCount / totalTargets) * 100).toFixed(0) : 0}%</p>
        </div>
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-amber-600 font-medium mb-1">On Target</p>
          <p className="text-xl sm:text-2xl font-bold text-amber-900">{onTargetCount}</p>
          <p className="text-xs text-amber-600 mt-1">{totalTargets > 0 ? ((onTargetCount / totalTargets) * 100).toFixed(0) : 0}%</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-rose-600 font-medium mb-1">Below Target</p>
          <p className="text-xl sm:text-2xl font-bold text-rose-900">{belowCount}</p>
          <p className="text-xs text-rose-600 mt-1">{totalTargets > 0 ? ((belowCount / totalTargets) * 100).toFixed(0) : 0}%</p>
        </div>
      </div>

      {/* Filter Buttons - hidden in print */}
      <div className="flex gap-2 print:hidden">
        <span className="text-sm font-medium text-slate-700 my-auto">Filter:</span>
        <button
          onClick={() => setStatusFilter('all')}
          className={`px-3 py-1 text-sm rounded transition ${
            statusFilter === 'all'
              ? 'bg-indigo-600 text-white'
              : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
          }`}
        >
          All
        </button>
        <button
          onClick={() => setStatusFilter('above')}
          className={`px-3 py-1 text-sm rounded transition ${
            statusFilter === 'above'
              ? 'bg-emerald-600 text-white'
              : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
          }`}
        >
          Above Target
        </button>
        <button
          onClick={() => setStatusFilter('on')}
          className={`px-3 py-1 text-sm rounded transition ${
            statusFilter === 'on'
              ? 'bg-amber-600 text-white'
              : 'bg-amber-50 text-amber-700 hover:bg-amber-100'
          }`}
        >
          On Target
        </button>
        <button
          onClick={() => setStatusFilter('below')}
          className={`px-3 py-1 text-sm rounded transition ${
            statusFilter === 'below'
              ? 'bg-rose-600 text-white'
              : 'bg-rose-50 text-rose-700 hover:bg-rose-100'
          }`}
        >
          Below Target
        </button>
      </div>

      {/* Comparison Table */}
      <div className="overflow-x-auto -mx-5 sm:mx-0 print:mx-0">
        <div className="inline-block min-w-full align-middle">
          <div className="overflow-hidden border-x-0 sm:border-x sm:rounded">
            <div className="overflow-y-auto max-h-[400px] sm:max-h-96">
              <table className="w-full text-sm min-w-[640px]">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th
                className="text-left p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('r_no')}
              >
                <span className="flex items-center gap-1">
                  R.No <span className="print:hidden"><SortIcon field="r_no" /></span>
                </span>
              </th>
              <th
                className="text-left p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('indicator')}
              >
                <span className="flex items-center gap-1">
                  Indicator <span className="print:hidden"><SortIcon field="indicator" /></span>
                </span>
              </th>
              <th
                className="text-right p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('target')}
              >
                <span className="flex items-center justify-end gap-1">
                  Target <span className="print:hidden"><SortIcon field="target" /></span>
                </span>
              </th>
              <th
                className="text-right p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('value')}
              >
                <span className="flex items-center justify-end gap-1">
                  Actual <span className="print:hidden"><SortIcon field="value" /></span>
                </span>
              </th>
              <th
                className="text-right p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('achievement_pct')}
              >
                <span className="flex items-center justify-end gap-1">
                  Achievement <span className="print:hidden"><SortIcon field="achievement_pct" /></span>
                </span>
              </th>
              <th
                className="text-right p-2 cursor-pointer hover:bg-slate-100 transition print:cursor-auto"
                onClick={() => handleSort('remaining')}
              >
                <span className="flex items-center justify-end gap-1">
                  Remaining <span className="print:hidden"><SortIcon field="remaining" /></span>
                </span>
              </th>
              <th className="text-left p-2">Status</th>
              <th className="text-left p-2 w-48">Progress</th>
            </tr>
          </thead>
          <tbody>
            {sortedKpis.map((kpi) => (
              <tr key={kpi.r_no} className="border-b hover:bg-slate-50 print:break-inside-avoid">
                <td className="p-2 font-medium">{kpi.r_no}</td>
                <td className="p-2 text-xs">{kpi.indicator}</td>
                <td className="p-2 text-right font-medium">{kpi.target?.toLocaleString() ?? '-'}</td>
                <td className="p-2 text-right font-medium">{kpi.value?.toLocaleString() ?? '-'}</td>
                <td className="p-2 text-right font-bold">
                  {kpi.achievement_pct ? `${kpi.achievement_pct.toFixed(1)}%` : '-'}
                </td>
                <td className="p-2 text-right text-slate-600">
                  {kpi.remaining?.toLocaleString() ?? '-'}
                </td>
                <td className="p-2">
                  {getStatusBadge(kpi.status)}
                </td>
                <td className="p-2">
                  <ProgressBar
                    value={kpi.value || 0}
                    max={kpi.target || 100}
                    showPercentage={false}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
              </div>
            </div>
          </div>
        </div>

      {sortedKpis.length === 0 && (
        <div className="text-center py-8 text-slate-500">
          <p>No KPIs match the selected filter.</p>
        </div>
      )}
    </div>
  );
}
