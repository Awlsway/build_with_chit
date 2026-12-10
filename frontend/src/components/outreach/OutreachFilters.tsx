/**
 * Outreach Report Filters Component
 *
 * Shared filter controls for both Summary and Records tabs:
 * - Month selector (dropdown of available months)
 * - Worker filter (optional)
 * - Hotspot filter (optional)
 * - Search box (Records tab only)
 * - Reset button
 */

import React, { useState, useEffect } from 'react';
import { MonthInfo, WorkerOption, HotspotOption, ReportFilters } from '../../types/outreach';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { getApiUrl } from '../../config/api';

interface OutreachFiltersProps {
  filters: ReportFilters;
  onFiltersChange: (filters: ReportFilters) => void;
  showSearch?: boolean;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
}

export function OutreachFilters({
  filters,
  onFiltersChange,
  showSearch = false,
  searchValue = '',
  onSearchChange
}: OutreachFiltersProps) {
  const [months, setMonths] = useState<MonthInfo[]>([]);
  const [workers, setWorkers] = useState<WorkerOption[]>([]);
  const [hotspots, setHotspots] = useState<HotspotOption[]>([]);

  const [monthsLoading, setMonthsLoading] = useState(true);
  const [optionsLoading, setOptionsLoading] = useState(false);
  const [error, setError] = useState('');

  async function request(path: string) {
    const url = path.startsWith('http') ? path : getApiUrl(path);
    const response = await fetch(url, { credentials: 'include' });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  // Load available months on mount
  useEffect(() => {
    async function loadMonths() {
      try {
        setMonthsLoading(true);
        setError('');
        const result = await request('/api/outreach/report/months');
        setMonths(result.months || []);

        // If no month selected and months available, select the most recent
        if (!filters.year && result.months.length > 0) {
          const latest = result.months[0];
          onFiltersChange({
            ...filters,
            year: latest.year,
            month: latest.month
          });
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load months');
      } finally {
        setMonthsLoading(false);
      }
    }
    loadMonths();
  }, []);

  // Load filter options when month changes
  useEffect(() => {
    if (!filters.year || !filters.month) return;

    async function loadOptions() {
      try {
        setOptionsLoading(true);
        const result = await request(
          `/api/outreach/report/options?year=${filters.year}&month=${filters.month}`
        );
        setWorkers(result.workers || []);
        setHotspots(result.hotspots || []);
      } catch (e) {
        console.error('Failed to load options:', e);
        setWorkers([]);
        setHotspots([]);
      } finally {
        setOptionsLoading(false);
      }
    }
    loadOptions();
  }, [filters.year, filters.month]);

  function handleMonthChange(monthKey: string) {
    if (!monthKey) return;
    const [year, month] = monthKey.split('-').map(Number);
    onFiltersChange({
      year,
      month,
      worker_id: undefined,
      hotspot_id: undefined
    });
  }

  function handleWorkerChange(workerId: string) {
    onFiltersChange({
      ...filters,
      worker_id: workerId || undefined
    });
  }

  function handleHotspotChange(hotspotId: string) {
    onFiltersChange({
      ...filters,
      hotspot_id: hotspotId || undefined
    });
  }

  function handleReset() {
    if (months.length > 0) {
      const latest = months[0];
      onFiltersChange({
        year: latest.year,
        month: latest.month,
        worker_id: undefined,
        hotspot_id: undefined
      });
    }
    if (onSearchChange) {
      onSearchChange('');
    }
  }

  if (monthsLoading) {
    return <LoadingSpinner message="Loading filters..." />;
  }

  if (error) {
    return <ErrorMessage message={error} />;
  }

  if (months.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
        <p className="text-slate-600">No outreach data available.</p>
      </div>
    );
  }

  const selectedMonthKey = filters.year && filters.month
    ? `${filters.year}-${filters.month}`
    : '';

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6 space-y-4">
      <h3 className="text-lg font-bold text-slate-900">Filters</h3>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {/* Month selector */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Month <span className="text-rose-600">*</span>
          </label>
          <select
            value={selectedMonthKey}
            onChange={(e) => handleMonthChange(e.target.value)}
            className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
          >
            {months.map((m) => (
              <option key={`${m.year}-${m.month}`} value={`${m.year}-${m.month}`}>
                {m.label} ({m.encounter_count} encounters)
              </option>
            ))}
          </select>
        </div>

        {/* Worker filter */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Worker
          </label>
          <select
            value={filters.worker_id || ''}
            onChange={(e) => handleWorkerChange(e.target.value)}
            disabled={optionsLoading || workers.length === 0}
            className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px] disabled:bg-slate-100 disabled:cursor-not-allowed"
          >
            <option value="">All Workers</option>
            {workers.map((w) => (
              <option key={w.worker_id} value={w.worker_id}>
                {w.username} ({w.encounter_count})
              </option>
            ))}
          </select>
        </div>

        {/* Hotspot filter */}
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Hotspot
          </label>
          <select
            value={filters.hotspot_id || ''}
            onChange={(e) => handleHotspotChange(e.target.value)}
            disabled={optionsLoading || hotspots.length === 0}
            className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px] disabled:bg-slate-100 disabled:cursor-not-allowed"
          >
            <option value="">All Hotspots</option>
            {hotspots.map((h) => (
              <option key={h.hotspot_id} value={h.hotspot_id}>
                {h.name} ({h.encounter_count})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Search box (Records tab only) */}
      {showSearch && onSearchChange && (
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            Search Hotspots
          </label>
          <input
            type="text"
            value={searchValue}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search by hotspot name..."
            className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
          />
        </div>
      )}

      {/* Reset button */}
      <div className="flex justify-end">
        <button
          onClick={handleReset}
          className="border border-slate-300 text-slate-700 rounded-lg px-4 py-2 font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:ring-offset-2 transition-colors min-h-[44px]"
        >
          Reset Filters
        </button>
      </div>

      {optionsLoading && (
        <div className="text-sm text-slate-600 text-center">
          Loading filter options...
        </div>
      )}
    </div>
  );
}
