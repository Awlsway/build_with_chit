/**
 * Outreach Records Tab Component
 *
 * Displays paginated table of encounter records:
 * - Visit Date, Worker, Hotspot, Demographics
 * - Test results (HIV, HCV, HBV, Syphilis)
 * - Commodities distributed and recollected
 * - Pagination controls
 * - Search filtering
 */

import React, { useState, useEffect } from 'react';
import { ReportFilters, RecordsResponse, EncounterRecord } from '../../types/outreach';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { getApiUrl } from '../../config/api';

interface RecordsTabProps {
  filters: ReportFilters;
  searchValue: string;
}

export function RecordsTab({ filters, searchValue }: RecordsTabProps) {
  const [data, setData] = useState<RecordsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [page, setPage] = useState(1); // Backend uses 1-indexed pagination
  const pageSize = 25;

  async function request(path: string) {
    const url = path.startsWith('http') ? path : getApiUrl(path);
    const response = await fetch(url, { credentials: 'include' });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  useEffect(() => {
    async function loadRecords() {
      if (!filters.year || !filters.month) return;

      try {
        setLoading(true);
        setError('');

        const params = new URLSearchParams();
        params.append('year', String(filters.year));
        params.append('month', String(filters.month));
        if (filters.worker_id) params.append('worker_id', filters.worker_id);
        if (filters.hotspot_id) params.append('hotspot_id', filters.hotspot_id);
        if (searchValue) params.append('search', searchValue);
        params.append('page', String(page));
        params.append('page_size', String(pageSize));

        const result = await request(`/api/outreach/report/records?${params}`);
        setData(result);
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load records');
        setData(null);
      } finally {
        setLoading(false);
      }
    }

    loadRecords();
  }, [filters.year, filters.month, filters.worker_id, filters.hotspot_id, searchValue, page]);

  // Reset to page 1 when filters change
  useEffect(() => {
    setPage(1);
  }, [filters.year, filters.month, filters.worker_id, filters.hotspot_id, searchValue]);

  function formatDate(dateStr: string) {
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
    } catch {
      return dateStr;
    }
  }

  function formatTestResult(result?: string) {
    if (!result) return '-';
    if (result.toLowerCase() === 'reactive' || result.toLowerCase() === 'positive') {
      return <span className="text-rose-700 font-medium">Reactive</span>;
    }
    if (result.toLowerCase() === 'non-reactive' || result.toLowerCase() === 'negative') {
      return <span className="text-slate-700">Non-Reactive</span>;
    }
    return result;
  }

  function formatCommodities(commodities: any) {
    const items = [];
    if (commodities['3cc']) items.push(`3cc: ${commodities['3cc']}`);
    if (commodities['1cc']) items.push(`1cc: ${commodities['1cc']}`);
    if (commodities.lds) items.push(`LDS: ${commodities.lds}`);
    if (commodities.alcohol_swab) items.push(`Swab: ${commodities.alcohol_swab}`);
    if (commodities.sterile_water) items.push(`Water: ${commodities.sterile_water}`);
    if (commodities.condom) items.push(`Condom: ${commodities.condom}`);
    return items.length > 0 ? items.join(', ') : '-';
  }

  function formatRecollected(commodities: any) {
    const items = [];
    if (commodities.syringe_3cc) items.push(`3cc: ${commodities.syringe_3cc}`);
    if (commodities.syringe_1cc) items.push(`1cc: ${commodities.syringe_1cc}`);
    if (commodities.lds) items.push(`LDS: ${commodities.lds}`);
    return items.length > 0 ? items.join(', ') : '-';
  }

  if (loading) {
    return <LoadingSpinner message="Loading records..." />;
  }

  if (error) {
    return <ErrorMessage message={error} />;
  }

  if (!data || data.records.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
        <p className="text-slate-600">No encounter records found.</p>
      </div>
    );
  }

  const { records, pagination } = data;

  return (
    <div className="space-y-4">
      {/* Records count */}
      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <p className="text-sm text-slate-600">
          Showing {records.length} of {pagination.total_records} encounter records
          {searchValue && ` (filtered by "${searchValue}")`}
        </p>
      </div>

      {/* Records table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="p-3 text-left font-medium whitespace-nowrap">Visit Date</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Worker</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Hotspot</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Client Info</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">HIV</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">HCV</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">HBV</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Syphilis</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Distributed</th>
                <th className="p-3 text-left font-medium whitespace-nowrap">Recollected</th>
              </tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={record.encounter_id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-3 whitespace-nowrap">{formatDate(record.visit_date)}</td>
                  <td className="p-3 whitespace-nowrap">{record.worker_username}</td>
                  <td className="p-3">{record.hotspot_name}</td>
                  <td className="p-3 text-xs whitespace-nowrap">
                    {record.gender && <div>{record.gender}</div>}
                    {record.client_kind && <div className="text-slate-600">{record.client_kind}</div>}
                    {record.user_type && <div className="text-slate-500">{record.user_type}</div>}
                  </td>
                  <td className="p-3 whitespace-nowrap">{formatTestResult(record.tests.hiv)}</td>
                  <td className="p-3 whitespace-nowrap">{formatTestResult(record.tests.hcv)}</td>
                  <td className="p-3 whitespace-nowrap">{formatTestResult(record.tests.hbv)}</td>
                  <td className="p-3 whitespace-nowrap">{formatTestResult(record.tests.syphilis)}</td>
                  <td className="p-3 text-xs">{formatCommodities(record.commodities_distributed)}</td>
                  <td className="p-3 text-xs">{formatRecollected(record.commodities_recollected)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination controls */}
      {pagination.total_pages > 1 && (
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="text-sm text-slate-600">
              Page {pagination.page} of {pagination.total_pages}
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(1)}
                disabled={pagination.page === 1}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-100 disabled:cursor-not-allowed disabled:text-slate-400 min-h-[44px]"
              >
                First
              </button>
              <button
                onClick={() => setPage(page - 1)}
                disabled={pagination.page === 1}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-100 disabled:cursor-not-allowed disabled:text-slate-400 min-h-[44px]"
              >
                Previous
              </button>
              <span className="px-4 py-2 text-sm text-slate-700">
                {pagination.page} / {pagination.total_pages}
              </span>
              <button
                onClick={() => setPage(page + 1)}
                disabled={pagination.page === pagination.total_pages}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-100 disabled:cursor-not-allowed disabled:text-slate-400 min-h-[44px]"
              >
                Next
              </button>
              <button
                onClick={() => setPage(pagination.total_pages)}
                disabled={pagination.page === pagination.total_pages}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-100 disabled:cursor-not-allowed disabled:text-slate-400 min-h-[44px]"
              >
                Last
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
