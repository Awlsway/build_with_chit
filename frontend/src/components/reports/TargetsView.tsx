/**
 * Targets View Component
 *
 * Dedicated view for target comparisons and Mx-ID metrics.
 * Displays KPIs with targets, achievement percentages, and remaining values.
 * Features:
 * - Target vs Achievement comparison table
 * - Progress bars with color-coded status
 * - Sortable by all columns
 * - Filter by status (All / Above / On / Below target)
 * - Summary cards for quick overview
 */

import React, { useState, useEffect, useMemo } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { ProgressBar } from '../charts/ProgressBar';
import { Card } from '../ui/Card';
import type { KPI } from '../../types';

interface TargetsViewProps {
  year: number | null;
}

type SortField = 'r_no' | 'indicator' | 'value' | 'target' | 'achievement_pct' | 'remaining';
type SortDirection = 'asc' | 'desc';
type StatusFilter = 'all' | 'above' | 'on' | 'below';

export function TargetsView({ year }: TargetsViewProps) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [sortField, setSortField] = useState<SortField>('r_no');
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc');
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('all');
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  // Fetch data
  useEffect(() => {
    if (year === null) return; // Wait for year to load

    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch(`/api/data?period=annual&year=${year}`, {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load data');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version, year]); // Reload when snapshot version or year changes

  // Filter KPIs with targets and apply status filter
  const filteredKPIs = useMemo(() => {
    if (!data?.kpis) return [];

    // First filter: only KPIs with targets
    const withTargets = (data.kpis as KPI[]).filter(kpi => kpi.target !== undefined && kpi.target !== null);

    // Second filter: by status
    if (statusFilter === 'all') {
      return withTargets;
    }

    return withTargets.filter(kpi => {
      const achievement = kpi.achievement_pct ?? 0;

      if (statusFilter === 'above') return achievement >= 100;
      if (statusFilter === 'on') return achievement >= 80 && achievement < 100;
      if (statusFilter === 'below') return achievement < 80;

      return true;
    });
  }, [data, statusFilter]);

  // Sort KPIs
  const sortedKPIs = useMemo(() => {
    if (filteredKPIs.length === 0) return [];

    const sorted = [...filteredKPIs].sort((a, b) => {
      let aVal: any = a[sortField];
      let bVal: any = b[sortField];

      // Handle null values
      if (aVal === null || aVal === undefined) aVal = -Infinity;
      if (bVal === null || bVal === undefined) bVal = -Infinity;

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

    return sorted;
  }, [filteredKPIs, sortField, sortDirection]);

  // Calculate summary statistics
  const summary = useMemo(() => {
    if (filteredKPIs.length === 0) return { total: 0, achieved: 0, below: 0, on: 0 };

    const stats = {
      total: filteredKPIs.length,
      achieved: 0,
      below: 0,
      on: 0,
    };

    filteredKPIs.forEach(kpi => {
      const achievement = kpi.achievement_pct ?? 0;
      if (achievement >= 100) stats.achieved++;
      else if (achievement >= 80) stats.on++;
      else stats.below++;
    });

    return stats;
  }, [filteredKPIs]);

  // Handle column sort
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(prev => prev === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  // Toggle row expansion
  const toggleRow = (r_no: number) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      if (next.has(r_no)) {
        next.delete(r_no);
      } else {
        next.add(r_no);
      }
      return next;
    });
  };

  // Get status color classes
  const getStatusColor = (achievement: number | undefined): string => {
    if (achievement === undefined) return 'bg-slate-50';
    if (achievement >= 100) return 'bg-emerald-50';
    if (achievement >= 80) return 'bg-amber-50';
    return 'bg-rose-50';
  };

  const getStatusBadge = (achievement: number | undefined): React.ReactNode => {
    if (achievement === undefined) return null;

    if (achievement >= 100) {
      return <span className="px-2 py-1 text-xs font-medium bg-emerald-100 text-emerald-700 rounded">Above Target</span>;
    }
    if (achievement >= 80) {
      return <span className="px-2 py-1 text-xs font-medium bg-amber-100 text-amber-700 rounded">On Target</span>;
    }
    return <span className="px-2 py-1 text-xs font-medium bg-rose-100 text-rose-700 rounded">Below Target</span>;
  };

  // Render sort indicator
  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return <span className="text-slate-300 ml-1">↕</span>;
    return <span className="text-indigo-600 ml-1">{sortDirection === 'asc' ? '↑' : '↓'}</span>;
  };

  if (loading) return <Card><div className="text-center py-8">Loading targets data...</div></Card>;
  if (error) return <Card><div className="text-rose-700 py-4">{error}</div></Card>;
  if (!data) return null;

  return (
    <div className="space-y-4">
      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <div className="text-sm text-slate-600">Total Targets</div>
          <div className="text-3xl font-bold text-slate-900 mt-1">{summary.total}</div>
        </Card>
        <Card>
          <div className="text-sm text-slate-600">Above Target</div>
          <div className="text-3xl font-bold text-emerald-600 mt-1">{summary.achieved}</div>
          <div className="text-xs text-slate-500 mt-1">≥ 100%</div>
        </Card>
        <Card>
          <div className="text-sm text-slate-600">On Target</div>
          <div className="text-3xl font-bold text-amber-600 mt-1">{summary.on}</div>
          <div className="text-xs text-slate-500 mt-1">80-99%</div>
        </Card>
        <Card>
          <div className="text-sm text-slate-600">Below Target</div>
          <div className="text-3xl font-bold text-rose-600 mt-1">{summary.below}</div>
          <div className="text-xs text-slate-500 mt-1">&lt; 80%</div>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <div className="flex flex-wrap gap-2 items-center">
          <span className="text-sm font-medium text-slate-700">Filter by status:</span>
          <button
            onClick={() => setStatusFilter('all')}
            className={`px-3 py-1 text-sm rounded transition ${
              statusFilter === 'all'
                ? 'bg-indigo-600 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            All ({filteredKPIs.length})
          </button>
          <button
            onClick={() => setStatusFilter('above')}
            className={`px-3 py-1 text-sm rounded transition ${
              statusFilter === 'above'
                ? 'bg-emerald-600 text-white'
                : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
            }`}
          >
            Above Target ({summary.achieved})
          </button>
          <button
            onClick={() => setStatusFilter('on')}
            className={`px-3 py-1 text-sm rounded transition ${
              statusFilter === 'on'
                ? 'bg-amber-600 text-white'
                : 'bg-amber-50 text-amber-700 hover:bg-amber-100'
            }`}
          >
            On Target ({summary.on})
          </button>
          <button
            onClick={() => setStatusFilter('below')}
            className={`px-3 py-1 text-sm rounded transition ${
              statusFilter === 'below'
                ? 'bg-rose-600 text-white'
                : 'bg-rose-50 text-rose-700 hover:bg-rose-100'
            }`}
          >
            Below Target ({summary.below})
          </button>
        </div>
      </Card>

      {/* Targets Table */}
      <Card className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="border-b bg-slate-50">
            <tr>
              <th className="p-2 text-left font-medium text-slate-700">
                <button onClick={() => handleSort('r_no')} className="flex items-center hover:text-indigo-600">
                  R.No <SortIcon field="r_no" />
                </button>
              </th>
              <th className="p-2 text-left font-medium text-slate-700">
                <button onClick={() => handleSort('indicator')} className="flex items-center hover:text-indigo-600">
                  Indicator <SortIcon field="indicator" />
                </button>
              </th>
              <th className="p-2 text-right font-medium text-slate-700">
                <button onClick={() => handleSort('value')} className="flex items-center justify-end hover:text-indigo-600">
                  Actual <SortIcon field="value" />
                </button>
              </th>
              <th className="p-2 text-right font-medium text-slate-700">
                <button onClick={() => handleSort('target')} className="flex items-center justify-end hover:text-indigo-600">
                  Target <SortIcon field="target" />
                </button>
              </th>
              <th className="p-2 text-right font-medium text-slate-700">
                <button onClick={() => handleSort('achievement_pct')} className="flex items-center justify-end hover:text-indigo-600">
                  Achievement <SortIcon field="achievement_pct" />
                </button>
              </th>
              <th className="p-2 text-right font-medium text-slate-700">
                <button onClick={() => handleSort('remaining')} className="flex items-center justify-end hover:text-indigo-600">
                  Remaining <SortIcon field="remaining" />
                </button>
              </th>
              <th className="p-2 text-left font-medium text-slate-700">Status</th>
            </tr>
          </thead>
          <tbody>
            {sortedKPIs.map(kpi => {
              const isExpanded = expandedRows.has(kpi.r_no);
              const bgColor = getStatusColor(kpi.achievement_pct);

              return (
                <React.Fragment key={kpi.r_no}>
                  <tr
                    className={`border-b hover:opacity-80 cursor-pointer transition ${bgColor}`}
                    onClick={() => toggleRow(kpi.r_no)}
                  >
                    <td className="p-2">
                      <div className="flex items-center gap-1">
                        <span className="text-slate-400 text-xs">
                          {isExpanded ? '▼' : '▶'}
                        </span>
                        <span>{kpi.r_no}</span>
                      </div>
                    </td>
                    <td className="p-2 text-xs">{kpi.indicator}</td>
                    <td className="p-2 text-right font-medium">
                      {kpi.value !== null ? kpi.value.toLocaleString() : '-'}
                    </td>
                    <td className="p-2 text-right text-slate-600">
                      {kpi.target !== null && kpi.target !== undefined ? kpi.target.toLocaleString() : '-'}
                    </td>
                    <td className="p-2 text-right font-bold">
                      {kpi.achievement_pct !== undefined ? `${kpi.achievement_pct.toFixed(1)}%` : '-'}
                    </td>
                    <td className="p-2 text-right text-slate-600">
                      {kpi.remaining !== undefined ? kpi.remaining.toLocaleString() : '-'}
                    </td>
                    <td className="p-2">
                      {getStatusBadge(kpi.achievement_pct)}
                    </td>
                  </tr>
                  {isExpanded && (
                    <tr className={`border-b ${bgColor}`}>
                      <td colSpan={7} className="p-4">
                        <div className="max-w-md">
                          <ProgressBar
                            value={kpi.value}
                            max={kpi.target ?? null}
                            label={`${kpi.indicator} - Target Achievement`}
                          />
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>

        {sortedKPIs.length === 0 && (
          <div className="text-center py-8 text-slate-500">
            No targets found matching the selected filter.
          </div>
        )}
      </Card>
    </div>
  );
}
