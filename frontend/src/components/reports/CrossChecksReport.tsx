/**
 * Cross-Checks Report Component (Enhanced - WP-06D)
 *
 * Displays MIS-LMIS cross-check audit data with:
 * - Summary cards (total/passed/failed checks)
 * - Expandable rows showing failure details and clues
 * - Category and status filters
 * - Search functionality
 * - Failure count visualization
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { PrintButton } from '../ui/PrintButton';
import { PrintHeader } from '../ui/PrintHeader';
import { ExportButtons } from '../ui/ExportButtons';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { exportCrossChecksToExcel } from '../../utils/exportToExcel';
import { exportToPdf } from '../../utils/exportToPdf';
import type { Check } from '../../types';

interface CrossChecksReportProps {
  year: number | null;
}

export function CrossChecksReport({ year }: CrossChecksReportProps) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Filter and search state
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (year === null) return;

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

  // Get unique categories for filter
  const categories = useMemo(() => {
    if (!data) return [];
    const unique = new Set(data.checks.map((c: Check) => c.category));
    return Array.from(unique).sort();
  }, [data]);

  // Filter and search logic
  const filteredChecks = useMemo(() => {
    if (!data) return [];

    return data.checks.filter((check: Check) => {
      // Category filter
      if (categoryFilter !== 'all' && check.category !== categoryFilter) {
        return false;
      }

      // Status filter
      if (statusFilter === 'passed' && check.status !== 'pass') {
        return false;
      }
      if (statusFilter === 'failed' && check.status !== 'fail') {
        return false;
      }

      // Search filter
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        const matchesDescription = check.description.toLowerCase().includes(term);
        const matchesCCID = check.ccid.toString().includes(term);
        if (!matchesDescription && !matchesCCID) {
          return false;
        }
      }

      return true;
    });
  }, [data, categoryFilter, statusFilter, searchTerm]);

  // Toggle row expansion
  const toggleRow = (ccid: number) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      if (next.has(ccid)) {
        next.delete(ccid);
      } else {
        next.add(ccid);
      }
      return next;
    });
  };

  // Export handlers
  const handleExportExcel = useCallback(() => {
    if (data && year !== null) {
      exportCrossChecksToExcel(data, year, 'Annual');
    }
  }, [data, year]);

  const handleExportPdf = useCallback(() => {
    if (year !== null) {
      exportToPdf('cross_checks', year);
    }
  }, [year]);

  // Reload function for error retry
  const reloadData = useCallback(() => {
    if (year === null) return;
    setLoading(true);
    setError('');
    fetch(`/api/audit-print-data?year=${year}`, {credentials: 'same-origin'})
      .then(async response => {
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load cross-checks');
        }
      })
      .catch(() => setError('Cannot connect to server'))
      .finally(() => setLoading(false));
  }, [year]);

  if (loading) return <LoadingSpinner message="Loading cross-checks..." />;
  if (error) return <ErrorMessage message={error} onRetry={reloadData} title="Failed to load cross-checks" />;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      {/* Print Header (visible only in print) */}
      <PrintHeader
        reportTitle="Cross-Checks Report"
        reportingYear={year || new Date().getFullYear()}
        period="Annual"
        snapshotVersion={version}
      />

      {/* Screen Header */}
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3 print:hidden">
        <h2 className="font-bold text-lg sm:text-xl">Cross-Checks ({data.checks.length} rules)</h2>
        <div className="flex items-center gap-2">
          <ExportButtons
            onExportExcel={handleExportExcel}
            onExportPdf={handleExportPdf}
            disabled={loading || !data}
          />
          <PrintButton />
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 print:break-inside-avoid">
        <div className="bg-slate-50 border rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-slate-600 mb-1">Total Checks</p>
          <p className="text-xl sm:text-2xl font-bold">{data.summary.totalChecks}</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-green-600 mb-1">Passed</p>
          <p className="text-xl sm:text-2xl font-bold text-green-900">{data.summary.passed}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-rose-600 mb-1">Failed</p>
          <p className="text-xl sm:text-2xl font-bold text-rose-900">{data.summary.failed}</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-orange-600 mb-1">Total Failures</p>
          <p className="text-xl sm:text-2xl font-bold text-orange-900">{data.summary.totalFailures || 0}</p>
        </div>
      </div>

      {/* Failure Count Visualization (Top 10 Failed Checks) */}
      {data.summary.failed > 0 && (
        <div className="bg-slate-50 border rounded-lg p-4 print:break-inside-avoid">
          <h3 className="font-semibold text-sm mb-3">Top Failed Checks</h3>
          <div className="space-y-2">
            {data.checks
              .filter((c: Check) => c.failureCount > 0)
              .sort((a: Check, b: Check) => b.failureCount - a.failureCount)
              .slice(0, 10)
              .map((check: Check) => {
                const maxFailures = Math.max(...data.checks.map((c: Check) => c.failureCount));
                const widthPercent = (check.failureCount / maxFailures) * 100;
                return (
                  <div key={check.ccid} className="flex items-center gap-2 text-xs">
                    <span className="w-16 text-slate-600 font-medium">CC-{check.ccid}</span>
                    <div className="flex-1 bg-white rounded-full h-5 overflow-hidden border">
                      <div
                        className="bg-rose-500 h-full flex items-center justify-end pr-2 text-white font-medium transition-all"
                        style={{ width: `${widthPercent}%`, minWidth: '30px' }}
                      >
                        {check.failureCount}
                      </div>
                    </div>
                  </div>
                );
              })}
          </div>
        </div>
      )}

      {/* Filters and Search - hidden in print */}
      <div className="flex gap-3 items-center flex-wrap print:hidden">
        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">Category:</label>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="border rounded px-2 py-1 text-sm"
          >
            <option value="all">All Categories</option>
            {categories.map(cat => (
              <option key={cat} value={cat}>{cat}</option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">Status:</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="border rounded px-2 py-1 text-sm"
          >
            <option value="all">All</option>
            <option value="passed">Passed</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        <div className="flex-1 min-w-[200px]">
          <input
            type="text"
            placeholder="Search by CCID or description..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="border rounded px-3 py-1 text-sm w-full"
          />
        </div>

        <div className="text-xs text-slate-500">
          Showing {filteredChecks.length} of {data.checks.length} checks
        </div>
      </div>

      {/* Checks Table with Expandable Rows */}
      <div className="overflow-x-auto -mx-5 sm:mx-0 print:mx-0">
        <div className="inline-block min-w-full align-middle">
          <div className="overflow-hidden border-x-0 sm:border-x sm:rounded">
            <div className="overflow-y-auto max-h-[400px] sm:max-h-96">
              <table className="w-full text-sm min-w-[640px]">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2 w-8 print:hidden"></th>
              <th className="text-left p-2">CCID</th>
              <th className="text-left p-2">Description</th>
              <th className="text-left p-2">Category</th>
              <th className="text-center p-2">Status</th>
              <th className="text-right p-2">Failures</th>
            </tr>
          </thead>
          <tbody>
            {filteredChecks.map((check: Check) => {
              const isExpanded = expandedRows.has(check.ccid);
              const hasFailures = check.failures && check.failures.length > 0;

              return (
                <React.Fragment key={check.ccid}>
                  <tr
                    className={`border-b hover:bg-slate-50 print:break-inside-avoid ${hasFailures ? 'cursor-pointer' : ''}`}
                    onClick={() => hasFailures && toggleRow(check.ccid)}
                  >
                    <td className="p-2 print:hidden">
                      {hasFailures && (
                        <svg
                          className={`w-4 h-4 text-slate-400 transition-transform ${isExpanded ? 'rotate-90' : ''}`}
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      )}
                    </td>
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

                  {/* Expanded Failure Details - always visible in print */}
                  {hasFailures && (
                    <tr className={`bg-slate-50 ${isExpanded ? 'table-row' : 'hidden'} print:table-row print:break-inside-avoid`}>
                      <td colSpan={6} className="p-4">
                        <div className="text-xs space-y-2">
                          <div className="font-semibold text-slate-700 mb-2">
                            Failure Details ({check.failures.length} record{check.failures.length !== 1 ? 's' : ''})
                          </div>
                          <div className="space-y-3 max-h-48 overflow-y-auto">
                            {check.failures.slice(0, 10).map((failure: any, idx: number) => (
                              <div key={idx} className="bg-white border rounded p-2">
                                {Object.entries(failure).map(([key, value]) => (
                                  <div key={key} className="flex gap-2">
                                    <span className="text-slate-500 font-medium min-w-[100px]">{key}:</span>
                                    <span className="text-slate-800">{String(value)}</span>
                                  </div>
                                ))}
                              </div>
                            ))}
                            {check.failures.length > 10 && (
                              <div className="text-slate-500 italic text-center">
                                Showing first 10 of {check.failures.length} failures
                              </div>
                            )}
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
              </div>
            </div>
          </div>
        </div>

        {filteredChecks.length === 0 && (
          <div className="text-center py-8 text-slate-500 text-sm">
            No checks match the current filters
          </div>
        )}
      </div>
    </div>
  );
}
