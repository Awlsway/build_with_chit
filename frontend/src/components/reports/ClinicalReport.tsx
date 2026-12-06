/**
 * Clinical KPIs Report Component
 *
 * Displays all 98 clinical KPI indicators with:
 * - Key KPI summary cards
 * - Full KPI table with targets and achievement (progress bars)
 * - Expandable rows showing breakdown visualizations
 * - Automatic refresh when data changes
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { ProgressBar } from '../charts/ProgressBar';
import { PieChart } from '../charts/PieChart';
import { BarChart } from '../charts/BarChart';
import { PrintButton } from '../ui/PrintButton';
import { PrintHeader } from '../ui/PrintHeader';
import { ExportButtons } from '../ui/ExportButtons';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { exportClinicalToExcel } from '../../utils/exportToExcel';
import { exportToPdf } from '../../utils/exportToPdf';
import type { KPI } from '../../types';

interface ClinicalReportProps {
  period: string;
  year: number | null;
}

interface KPIRowProps {
  kpi: KPI;
  isExpanded: boolean;
  onToggle: () => void;
}

// Memoized KPI row component for performance
const KPIRow = React.memo(({ kpi, isExpanded, onToggle }: KPIRowProps) => {
  const hasBreakdowns = useMemo(() => {
    if (!kpi.breakdown) return false;
    return Object.values(kpi.breakdown).some(
      breakdown => breakdown && Object.keys(breakdown).length > 0
    );
  }, [kpi.breakdown]);

  return (
    <>
      <tr
        className={`border-b hover:bg-slate-50 transition-colors ${hasBreakdowns ? 'cursor-pointer' : ''}`}
        onClick={hasBreakdowns ? onToggle : undefined}
      >
        <td className="p-2 text-center print:hidden">
          {hasBreakdowns && (
            <span className="inline-block transition-transform" style={{ transform: isExpanded ? 'rotate(90deg)' : 'rotate(0deg)' }}>
              ▶
            </span>
          )}
        </td>
        <td className="p-2">{kpi.r_no}</td>
        <td className="p-2 text-xs">{kpi.indicator}</td>
        <td className="p-2 text-right font-medium">{kpi.value?.toLocaleString() ?? '-'}</td>
        <td className="p-2">
          <ProgressBar value={kpi.value} target={kpi.target} compact />
        </td>
      </tr>
      {isExpanded && hasBreakdowns && (
        <tr className="border-b bg-slate-50">
          <td colSpan={5} className="p-4">
            <BreakdownView breakdown={kpi.breakdown} indicator={kpi.indicator} />
          </td>
        </tr>
      )}
    </>
  );
});

KPIRow.displayName = 'KPIRow';

// Memoized breakdown visualization component
const BreakdownView = React.memo(({ breakdown, indicator }: { breakdown: Record<string, Record<string, number>>; indicator: string }) => {
  const charts = useMemo(() => {
    const result = [];

    // Gender breakdown (Pie Chart)
    if (breakdown.gender && Object.keys(breakdown.gender).length > 0) {
      result.push(
        <div key="gender" className="flex-1 min-w-[300px]">
          <PieChart
            data={breakdown.gender}
            title="Gender Breakdown"
            colors={['#3b82f6', '#ec4899']} // blue for M, pink for F
          />
        </div>
      );
    }

    // Age groups breakdown (Bar Chart)
    if (breakdown.age && Object.keys(breakdown.age).length > 0) {
      result.push(
        <div key="age" className="flex-1 min-w-[300px]">
          <BarChart
            data={breakdown.age}
            title="Age Group Breakdown"
            color="#8b5cf6"
            valueLabel="Count"
          />
        </div>
      );
    }

    // Service point breakdown (Bar Chart)
    if (breakdown['service-point'] && Object.keys(breakdown['service-point']).length > 0) {
      result.push(
        <div key="service-point" className="flex-1 min-w-[300px]">
          <BarChart
            data={breakdown['service-point']}
            title="Service Point Breakdown"
            color="#10b981"
            valueLabel="Count"
          />
        </div>
      );
    }

    // Risk group breakdown (Pie Chart)
    if (breakdown['risk-group'] && Object.keys(breakdown['risk-group']).length > 0) {
      result.push(
        <div key="risk-group" className="flex-1 min-w-[300px]">
          <PieChart
            data={breakdown['risk-group']}
            title="Risk Group Breakdown"
          />
        </div>
      );
    }

    return result;
  }, [breakdown]);

  if (charts.length === 0) {
    return (
      <div className="text-sm text-slate-500 text-center py-4">
        No breakdown data available for this indicator
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="text-sm font-medium text-slate-700">
        Breakdown Details: {indicator}
      </div>
      <div className="flex flex-wrap gap-4">
        {charts}
      </div>
    </div>
  );
});

BreakdownView.displayName = 'BreakdownView';

export function ClinicalReport({ period, year }: ClinicalReportProps) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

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

  const toggleRow = useCallback((rNo: number) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      if (next.has(rNo)) {
        next.delete(rNo);
      } else {
        next.add(rNo);
      }
      return next;
    });
  }, []);

  // Export handlers
  const handleExportExcel = useCallback(() => {
    if (data && year !== null) {
      exportClinicalToExcel(data, year, period);
    }
  }, [data, year, period]);

  const handleExportPdf = useCallback(() => {
    if (year !== null) {
      exportToPdf('clinical_kpis', year);
    }
  }, [year]);

  // Memoize key KPI values for summary cards
  const keyKpis = useMemo(() => {
    if (!data?.kpis) return { prevention: '-', testing: '-', positive: '-' };
    return {
      prevention: data.kpis[0]?.value?.toLocaleString() ?? '-',
      testing: data.kpis[5]?.value?.toLocaleString() ?? '-',
      positive: data.kpis[10]?.value?.toLocaleString() ?? '-',
    };
  }, [data?.kpis]);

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
          setError(result.detail?.message || 'Failed to load clinical data');
        }
      })
      .catch(() => setError('Cannot connect to server'))
      .finally(() => setLoading(false));
  }, [period, year]);

  if (loading) return <LoadingSpinner message="Loading clinical data..." />;
  if (error) return <ErrorMessage message={error} onRetry={reloadData} title="Failed to load clinical data" />;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      {/* Print Header (visible only in print) */}
      <PrintHeader
        reportTitle="Clinical KPIs Report"
        reportingYear={data.reportingYear}
        period={data.period}
        snapshotVersion={version}
      />

      {/* Screen Header (hidden in print) */}
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3 print:hidden">
        <h2 className="font-bold text-lg sm:text-xl">Clinical KPIs ({data.kpis.length} indicators)</h2>
        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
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

      {/* Key KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4 print:break-inside-avoid">
        <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-indigo-600 font-medium mb-1">Prevention Reach</p>
          <p className="text-xl sm:text-2xl font-bold text-indigo-900">{keyKpis.prevention}</p>
        </div>
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-blue-600 font-medium mb-1">HIV Testing</p>
          <p className="text-xl sm:text-2xl font-bold text-blue-900">{keyKpis.testing}</p>
        </div>
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-purple-600 font-medium mb-1">HIV Positive</p>
          <p className="text-xl sm:text-2xl font-bold text-purple-900">{keyKpis.positive}</p>
        </div>
      </div>

      {/* Instructions (hidden in print) */}
      <div className="text-xs sm:text-sm text-slate-500 italic print:hidden">
        Click on any row with ▶ to view detailed breakdowns
      </div>

      {/* All KPIs Table */}
      <div className="overflow-x-auto -mx-5 sm:mx-0 print:mx-0">
        <div className="inline-block min-w-full align-middle">
          <div className="overflow-hidden border-x-0 sm:border-x sm:rounded">
            <div className="overflow-y-auto max-h-[400px] sm:max-h-[600px]">
              <table className="w-full text-sm min-w-[640px]">
          <thead className="bg-slate-50 sticky top-0 z-10">
            <tr className="border-b">
              <th className="text-center p-2 w-8 print:hidden"></th>
              <th className="text-left p-2 w-16">R.No</th>
              <th className="text-left p-2">Indicator</th>
              <th className="text-right p-2 w-24">Value</th>
              <th className="text-left p-2 w-48">Achievement</th>
            </tr>
          </thead>
          <tbody>
            {data.kpis.map((kpi: KPI) => (
              <KPIRow
                key={kpi.r_no}
                kpi={kpi}
                isExpanded={expandedRows.has(kpi.r_no)}
                onToggle={() => toggleRow(kpi.r_no)}
              />
            ))}
          </tbody>
        </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
