/**
 * NS (Needle/Syringe) Program Summary - Phase 7 WP-07C
 *
 * Displays aggregate NS program statistics:
 * - Total participants and distributions
 * - Return rates and risk group breakdown
 * - Charts for distributions by syringe type
 * - Participant list with search
 * - Individual NS details view
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../../hooks/useSnapshotVersion';
import { LoadingSpinner } from '../../ui/LoadingSpinner';
import { ErrorMessage } from '../../ui/ErrorMessage';
import { BarChart } from '../../charts/BarChart';
import { PieChart } from '../../charts/PieChart';
import { NSDetails } from './NSDetails';

interface NSSummaryData {
  totalParticipants: number;
  totalDistributions: number;
  totalReturns: number;
  returnRate: number;
  distributionsByType: {
    syringes3cc: number;
    syringes1cc: number;
    syringesLds: number;
  };
  returnsByType: {
    syringes3cc: number;
    syringes1cc: number;
    syringesLds: number;
  };
  riskGroups: {
    pwid: number;
    pwud: number;
    other: number;
  };
  serviceCount: number;
}

export function NSSummary() {
  const [summary, setSummary] = useState<NSSummaryData | null>(null);
  const [selectedClient, setSelectedClient] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const { version } = useSnapshotVersion();

  // Auto-refresh on data version change
  useEffect(() => {
    loadSummary();
  }, [version]);

  async function request(path: string, init?: RequestInit) {
    const baseURL = 'http://localhost:8000';
    const url = path.startsWith('http') ? path : `${baseURL}${path}`;
    const response = await fetch(url, { credentials: 'include', ...init });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  async function loadSummary() {
    setLoading(true);
    setError('');
    setSelectedClient(null);

    try {
      const result = await request('/api/clients/ns/summary');
      setSummary(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setSummary(null);
    } finally {
      setLoading(false);
    }
  }

  function handleBack() {
    setSelectedClient(null);
  }

  // If viewing individual client details, show NSDetails component
  if (selectedClient) {
    return <NSDetails ccode={selectedClient} onBack={handleBack} />;
  }

  // Loading state
  if (loading) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8">
        <LoadingSpinner />
      </div>
    );
  }

  // Error state
  if (error) {
    return <ErrorMessage message={error} />;
  }

  // No data state
  if (!summary) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
        <p className="text-slate-600">No NS program data available</p>
      </div>
    );
  }

  // Prepare chart data
  const distributionChartData = {
    '3cc Syringes': summary.distributionsByType.syringes3cc,
    '1cc Syringes': summary.distributionsByType.syringes1cc,
    'Large Dose': summary.distributionsByType.syringesLds
  };

  const riskGroupChartData = {
    'PWID': summary.riskGroups.pwid,
    'PWUD': summary.riskGroups.pwud,
    'Other': summary.riskGroups.other
  };

  // Summary view
  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h2 className="text-lg sm:text-xl font-bold text-slate-900 mb-2">NS Program Summary</h2>
        <p className="text-sm text-slate-600">
          Needle and Syringe program statistics for harm reduction services
        </p>
      </div>

      {/* Key Statistics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-600 mb-1">Total Participants</p>
          <p className="text-2xl font-bold text-slate-900">{summary.totalParticipants.toLocaleString()}</p>
          <p className="text-xs text-slate-500 mt-1">Distinct clients with NS services</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-600 mb-1">Total Distributions</p>
          <p className="text-2xl font-bold text-indigo-600">{summary.totalDistributions.toLocaleString()}</p>
          <p className="text-xs text-slate-500 mt-1">Syringes distributed</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-600 mb-1">Total Returns</p>
          <p className="text-2xl font-bold text-emerald-600">{summary.totalReturns.toLocaleString()}</p>
          <p className="text-xs text-slate-500 mt-1">Syringes safely returned</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-600 mb-1">Return Rate</p>
          <p className="text-2xl font-bold text-purple-600">{summary.returnRate}%</p>
          <p className="text-xs text-slate-500 mt-1">Safe disposal rate</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Distributions by Type */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Distributions by Syringe Type</h3>
          <BarChart
            data={distributionChartData}
            color="#3b82f6"
            valueLabel="Syringes"
          />
        </div>

        {/* Risk Group Breakdown */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Participants by Risk Group</h3>
          <PieChart
            data={riskGroupChartData}
            colors={['#ef4444', '#f59e0b', '#8b5cf6']}
          />
          <div className="mt-4 space-y-2">
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-500"></div>
                <span className="text-slate-700">PWID (People Who Inject Drugs)</span>
              </div>
              <span className="font-medium">{summary.riskGroups.pwid}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-amber-500"></div>
                <span className="text-slate-700">PWUD (People Who Use Drugs)</span>
              </div>
              <span className="font-medium">{summary.riskGroups.pwud}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-violet-500"></div>
                <span className="text-slate-700">Other</span>
              </div>
              <span className="font-medium">{summary.riskGroups.other}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Additional Statistics */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Service Details</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <p className="text-sm text-slate-600">Total Service Events</p>
            <p className="text-xl font-bold text-slate-900">{summary.serviceCount.toLocaleString()}</p>
          </div>
          <div>
            <p className="text-sm text-slate-600">Average per Participant</p>
            <p className="text-xl font-bold text-slate-900">
              {summary.totalParticipants > 0
                ? (summary.totalDistributions / summary.totalParticipants).toFixed(1)
                : '0'}
            </p>
          </div>
          <div>
            <p className="text-sm text-slate-600">Return Coverage</p>
            <p className="text-xl font-bold text-slate-900">
              {summary.totalDistributions > 0
                ? `${((summary.totalReturns / summary.totalDistributions) * 100).toFixed(1)}%`
                : '0%'}
            </p>
          </div>
        </div>
      </div>

      {/* Instructions for viewing participant details */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
        <div className="flex gap-3">
          <svg className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div>
            <p className="text-sm font-medium text-blue-900">View Individual NS Details</p>
            <p className="text-sm text-blue-700 mt-1">
              To view NS distribution history for individual participants, use the <strong>Client Search</strong> tab
              to find a client, then view their complete NS details including risk assessment and distribution history.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
