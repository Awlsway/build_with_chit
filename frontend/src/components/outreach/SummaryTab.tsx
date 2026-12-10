/**
 * Outreach Summary Tab Component
 *
 * Displays aggregated totals:
 * - Total encounters, workers, hotspots
 * - Test results breakdown (4 test types, 3 outcomes each)
 * - Commodities distributed (6 types)
 * - Commodities recollected (3 types)
 * - Referrals count
 */

import React, { useState, useEffect } from 'react';
import { ReportFilters, SummaryResponse, TestCounts } from '../../types/outreach';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { getApiUrl } from '../../config/api';

interface SummaryTabProps {
  filters: ReportFilters;
}

export function SummaryTab({ filters }: SummaryTabProps) {
  const [data, setData] = useState<SummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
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

  useEffect(() => {
    async function loadSummary() {
      if (!filters.year || !filters.month) return;

      try {
        setLoading(true);
        setError('');

        const params = new URLSearchParams();
        params.append('year', String(filters.year));
        params.append('month', String(filters.month));
        if (filters.worker_id) params.append('worker_id', filters.worker_id);
        if (filters.hotspot_id) params.append('hotspot_id', filters.hotspot_id);

        const result = await request(`/api/outreach/report/summary?${params}`);
        setData(result);
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load summary');
        setData(null);
      } finally {
        setLoading(false);
      }
    }

    loadSummary();
  }, [filters.year, filters.month, filters.worker_id, filters.hotspot_id]);

  if (loading) {
    return <LoadingSpinner message="Loading summary..." />;
  }

  if (error) {
    return <ErrorMessage message={error} />;
  }

  if (!data) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
        <p className="text-slate-600">No data available.</p>
      </div>
    );
  }

  const { totals } = data;

  function renderTestResults(testName: string, counts: TestCounts) {
    const total = counts.positive + counts.negative + counts.not_performed;
    const testedCount = counts.positive + counts.negative;
    const testRate = total > 0 ? ((testedCount / total) * 100).toFixed(1) : '0.0';
    const positiveRate = testedCount > 0 ? ((counts.positive / testedCount) * 100).toFixed(1) : '0.0';

    return (
      <div key={testName} className="bg-slate-50 rounded-lg p-4">
        <h4 className="font-bold text-slate-900 mb-3 uppercase">{testName}</h4>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-600">Positive:</span>
            <span className="font-medium text-rose-700">{counts.positive}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-600">Negative:</span>
            <span className="font-medium text-slate-700">{counts.negative}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-600">Not Performed:</span>
            <span className="font-medium text-slate-500">{counts.not_performed}</span>
          </div>
          <div className="pt-2 mt-2 border-t border-slate-200">
            <div className="flex justify-between">
              <span className="text-slate-600">Test Rate:</span>
              <span className="font-medium">{testRate}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-600">Positive Rate:</span>
              <span className="font-medium text-rose-600">{positiveRate}%</span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <div className="text-sm text-slate-600 mb-1">Total Encounters</div>
          <div className="text-3xl font-bold text-slate-900">{totals.encounters}</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <div className="text-sm text-slate-600 mb-1">Active Workers</div>
          <div className="text-3xl font-bold text-slate-900">{totals.workers}</div>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <div className="text-sm text-slate-600 mb-1">Active Hotspots</div>
          <div className="text-3xl font-bold text-slate-900">{totals.hotspots}</div>
        </div>
      </div>

      {/* Test Results */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Test Results</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {renderTestResults('HIV', totals.tests.hiv)}
          {renderTestResults('HCV', totals.tests.hcv)}
          {renderTestResults('HBV', totals.tests.hbv)}
          {renderTestResults('Syphilis', totals.tests.syphilis)}
        </div>
      </div>

      {/* Commodities Distributed */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Commodities Distributed</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
          <div>
            <div className="text-sm text-slate-600 mb-1">Syringe 3cc</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.syringe_3cc}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">Syringe 1cc</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.syringe_1cc}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">LDS</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.lds}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">Alcohol Swab</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.alcohol_swab}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">Sterile Water</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.sterile_water}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">Condom</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_distributed.condom}</div>
          </div>
        </div>
      </div>

      {/* Commodities Recollected */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Commodities Recollected</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <div className="text-sm text-slate-600 mb-1">Syringe 3cc</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_recollected.syringe_3cc}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">Syringe 1cc</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_recollected.syringe_1cc}</div>
          </div>
          <div>
            <div className="text-sm text-slate-600 mb-1">LDS</div>
            <div className="text-2xl font-bold text-slate-900">{totals.commodities_recollected.lds}</div>
          </div>
        </div>
      </div>

      {/* Referrals */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Referrals</h3>
        <div>
          <div className="text-sm text-slate-600 mb-1">Drop-in Center (DIC) Referrals</div>
          <div className="text-2xl font-bold text-slate-900">{totals.referrals.dic}</div>
        </div>
      </div>
    </div>
  );
}
