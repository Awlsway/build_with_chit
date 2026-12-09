/**
 * Individual Client NS Details - Phase 7 WP-07C
 *
 * Displays complete NS distribution history for a single client:
 * - Lifetime totals and return rates
 * - Risk assessment (frequency, quantity, consistency)
 * - Service-by-service distribution and return history
 */

import React, { useState, useEffect } from 'react';
import { LoadingSpinner } from '../../ui/LoadingSpinner';
import { ErrorMessage } from '../../ui/ErrorMessage';
import { getApiUrl } from '../../../config/api';

interface NSServiceRecord {
  serviceDate?: string;
  distributions: {
    syringes3cc: number;
    syringes1cc: number;
    syringesLds: number;
    total: number;
  };
  returns: {
    syringes3cc: number;
    syringes1cc: number;
    syringesLds: number;
    total: number;
  };
}

interface ClientNSData {
  ccode: string;
  name: string;
  riskGroup: string;
  lifetimeTotals: {
    totalDistributed: number;
    totalReturned: number;
    returnRate: number;
    serviceVisits: number;
  };
  riskAssessment: {
    riskLevel: string;
    frequency: number;
    averageQuantity: number;
    returnRate: number;
    consistencyScore: number;
    notes: string[];
  };
  distributionHistory: NSServiceRecord[];
}

interface NSDetailsProps {
  ccode: string;
  onBack: () => void;
}

export function NSDetails({ ccode, onBack }: NSDetailsProps) {
  const [data, setData] = useState<ClientNSData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadDetails();
  }, [ccode]);

  async function request(path: string, init?: RequestInit) {
    const url = path.startsWith('http') ? path : getApiUrl(path);
    const response = await fetch(url, { credentials: 'include', ...init });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  async function loadDetails() {
    setLoading(true);
    setError('');

    try {
      const result = await request(`/api/clients/ns/detail?participant_id=${encodeURIComponent(ccode)}`);
      setData(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setData(null);
    } finally {
      setLoading(false);
    }
  }

  function formatDate(dateStr?: string) {
    if (!dateStr) return '-';
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
    } catch {
      return dateStr;
    }
  }

  function getRiskLevelColor(level: string): string {
    switch (level) {
      case 'High':
        return 'bg-red-100 text-red-800 border-red-200';
      case 'Medium':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'Low':
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
      default:
        return 'bg-slate-100 text-slate-800 border-slate-200';
    }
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
    return (
      <div className="space-y-4">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-indigo-600 hover:text-indigo-800 font-medium text-sm transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Back to summary
        </button>
        <ErrorMessage message={error} />
      </div>
    );
  }

  // No data state
  if (!data) {
    return (
      <div className="space-y-4">
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-indigo-600 hover:text-indigo-800 font-medium text-sm transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Back to summary
        </button>
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
          <p className="text-slate-600">No NS data found for this client</p>
        </div>
      </div>
    );
  }

  // Details view
  return (
    <div className="space-y-4">
      {/* Back button */}
      <button
        onClick={onBack}
        className="flex items-center gap-2 text-indigo-600 hover:text-indigo-800 font-medium text-sm transition-colors"
      >
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
        </svg>
        Back to summary
      </button>

      {/* Client Header */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h2 className="text-xl sm:text-2xl font-bold text-slate-900 mb-2">{data.name}</h2>
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="text-slate-600">MIS ID: {data.ccode}</span>
          <span className="px-2 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
            {data.riskGroup}
          </span>
        </div>
      </div>

      {/* Lifetime Totals */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">Lifetime NS Totals</h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <p className="text-sm text-slate-600 mb-1">Distributed</p>
            <p className="text-2xl font-bold text-indigo-600">{data.lifetimeTotals.totalDistributed}</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Returned</p>
            <p className="text-2xl font-bold text-emerald-600">{data.lifetimeTotals.totalReturned}</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Return Rate</p>
            <p className="text-2xl font-bold text-purple-600">{data.lifetimeTotals.returnRate}%</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Service Visits</p>
            <p className="text-2xl font-bold text-slate-900">{data.lifetimeTotals.serviceVisits}</p>
          </div>
        </div>
      </div>

      {/* Risk Assessment */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <div className="flex items-start justify-between mb-4">
          <h3 className="text-lg font-bold text-slate-900">Risk Assessment</h3>
          <span className={`px-3 py-1 rounded-lg text-sm font-bold border ${getRiskLevelColor(data.riskAssessment.riskLevel)}`}>
            {data.riskAssessment.riskLevel} Risk
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
          <div>
            <p className="text-sm text-slate-600 mb-1">Frequency</p>
            <p className="text-lg font-bold text-slate-900">{data.riskAssessment.frequency} visits/month</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Avg Quantity</p>
            <p className="text-lg font-bold text-slate-900">{data.riskAssessment.averageQuantity} per visit</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Return Rate</p>
            <p className="text-lg font-bold text-slate-900">{data.riskAssessment.returnRate}%</p>
          </div>
          <div>
            <p className="text-sm text-slate-600 mb-1">Consistency</p>
            <p className="text-lg font-bold text-slate-900">{data.riskAssessment.consistencyScore}/100</p>
          </div>
        </div>

        {data.riskAssessment.notes.length > 0 && (
          <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
            <p className="text-sm font-medium text-amber-900 mb-2">Risk Indicators:</p>
            <ul className="text-sm text-amber-800 space-y-1">
              {data.riskAssessment.notes.map((note, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <svg className="w-4 h-4 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                  <span>{note}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Distribution History */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h3 className="text-lg font-bold text-slate-900 mb-4">
          Distribution History ({data.distributionHistory.length} visits)
        </h3>

        {data.distributionHistory.length === 0 ? (
          <p className="text-slate-600">No distribution records found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="p-3 text-left font-medium text-slate-700">Date</th>
                  <th className="p-3 text-right font-medium text-slate-700">3cc</th>
                  <th className="p-3 text-right font-medium text-slate-700">1cc</th>
                  <th className="p-3 text-right font-medium text-slate-700">LDS</th>
                  <th className="p-3 text-right font-medium text-slate-700">Total Dist.</th>
                  <th className="p-3 text-right font-medium text-slate-700">Total Ret.</th>
                  <th className="p-3 text-right font-medium text-slate-700">Rate</th>
                </tr>
              </thead>
              <tbody>
                {data.distributionHistory.map((record, idx) => {
                  const returnRate = record.distributions.total > 0
                    ? ((record.returns.total / record.distributions.total) * 100).toFixed(0)
                    : '0';

                  return (
                    <tr key={idx} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="p-3 font-medium">{formatDate(record.serviceDate)}</td>
                      <td className="p-3 text-right text-slate-600">{record.distributions.syringes3cc || '-'}</td>
                      <td className="p-3 text-right text-slate-600">{record.distributions.syringes1cc || '-'}</td>
                      <td className="p-3 text-right text-slate-600">{record.distributions.syringesLds || '-'}</td>
                      <td className="p-3 text-right font-medium text-indigo-600">{record.distributions.total}</td>
                      <td className="p-3 text-right font-medium text-emerald-600">{record.returns.total}</td>
                      <td className="p-3 text-right font-medium text-purple-600">{returnRate}%</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
