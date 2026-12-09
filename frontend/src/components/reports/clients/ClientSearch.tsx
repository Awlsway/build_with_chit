/**
 * Client Search & Details Component - Phase 7 WP-07A
 *
 * Provides client search functionality and detailed client records:
 * - Search by name, MIS ID, address, or village
 * - Results list with key identifiers
 * - Detail view with demographics, location, medical history, and visit records
 * - Automatic refresh when data changes
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../../hooks/useSnapshotVersion';
import { LoadingSpinner } from '../../ui/LoadingSpinner';
import { ErrorMessage } from '../../ui/ErrorMessage';
import { getApiUrl } from '../../../config/api';

interface ClientSearchResult {
  ccode: string;
  name: string;
  age?: number;
  gender: string;
  address?: string;
  wardVil?: number;
  township?: number;
  registrationDate?: string;
  status?: number;
}

interface Visit {
  serviceDate?: string;
  serviceType?: number;
  servicePoint?: number;
  township?: number;
  psite?: string;
  remark?: string;
}

interface ClientDetails {
  ccode: string;
  name: string;
  demographics: {
    age?: number;
    gender: string;
    maritalStatus: string;
    race?: number;
    religion?: number;
    education?: number;
    occupation?: number;
  };
  location: {
    address?: string;
    wardVil?: number;
    township?: number;
    psite?: string;
  };
  registration: {
    registrationDate?: string;
    programYear?: number;
    servicePoint?: number;
    status?: number;
  };
  riskFactors: {
    risk1?: number;
    risk2?: number;
  };
  medicalHistory: {
    previousHtcStatus?: number;
    previousHcvStatus?: number;
    previousHbvStatus?: number;
    artStatus?: number;
    mmtStatus?: number;
  };
  remark?: string;
  visits: Visit[];
  visitCount: number;
}

export function ClientSearch() {
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<ClientSearchResult[]>([]);
  const [selectedClient, setSelectedClient] = useState<ClientDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState('');
  const { version } = useSnapshotVersion();

  // Auto-refresh on data version change
  useEffect(() => {
    // Only re-search if we have an active query
    if (query.trim()) {
      handleSearch();
    }
    // Clear selected client on data change
    setSelectedClient(null);
  }, [version]);

  async function request(path: string, init?: RequestInit) {
    const url = path.startsWith('http') ? path : getApiUrl(path);
    const response = await fetch(url, { credentials: 'include', ...init });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  async function handleSearch() {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }

    setLoading(true);
    setError('');
    setSelectedClient(null);

    try {
      const result = await request(`/api/clients/search?q=${encodeURIComponent(query)}&limit=50`);
      setSearchResults(result.results || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setSearchResults([]);
    } finally {
      setLoading(false);
    }
  }

  async function handleClientClick(ccode: string) {
    setDetailsLoading(true);
    setDetailsError('');
    setSelectedClient(null);

    try {
      const result = await request(`/api/clients/detail?ccode=${encodeURIComponent(ccode)}`);
      setSelectedClient(result);
    } catch (e) {
      setDetailsError(e instanceof Error ? e.message : String(e));
    } finally {
      setDetailsLoading(false);
    }
  }

  function handleBack() {
    setSelectedClient(null);
    setDetailsError('');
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

  // If viewing details, show details view
  if (selectedClient) {
    return (
      <div className="space-y-4">
        {/* Back button */}
        <button
          onClick={handleBack}
          className="flex items-center gap-2 text-indigo-600 hover:text-indigo-800 font-medium text-sm transition-colors"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Back to search
        </button>

        {/* Client header */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h2 className="text-xl sm:text-2xl font-bold text-slate-900 mb-2">{selectedClient.name}</h2>
          <p className="text-sm text-slate-600">MIS ID: {selectedClient.ccode}</p>
        </div>

        {/* Demographics */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Demographics</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div>
              <span className="text-sm text-slate-600">Age:</span>
              <p className="font-medium">{selectedClient.demographics.age ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Gender:</span>
              <p className="font-medium">{selectedClient.demographics.gender}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Marital Status:</span>
              <p className="font-medium">{selectedClient.demographics.maritalStatus}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Race:</span>
              <p className="font-medium">{selectedClient.demographics.race ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Religion:</span>
              <p className="font-medium">{selectedClient.demographics.religion ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Education:</span>
              <p className="font-medium">{selectedClient.demographics.education ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Occupation:</span>
              <p className="font-medium">{selectedClient.demographics.occupation ?? '-'}</p>
            </div>
          </div>
        </div>

        {/* Location */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Location</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <span className="text-sm text-slate-600">Address:</span>
              <p className="font-medium">{selectedClient.location.address ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Ward/Village:</span>
              <p className="font-medium">{selectedClient.location.wardVil ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Township:</span>
              <p className="font-medium">{selectedClient.location.township ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Service Site:</span>
              <p className="font-medium">{selectedClient.location.psite ?? '-'}</p>
            </div>
          </div>
        </div>

        {/* Registration */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Registration</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div>
              <span className="text-sm text-slate-600">Registration Date:</span>
              <p className="font-medium">{formatDate(selectedClient.registration.registrationDate)}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Program Year:</span>
              <p className="font-medium">{selectedClient.registration.programYear ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Service Point:</span>
              <p className="font-medium">{selectedClient.registration.servicePoint ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Status:</span>
              <p className="font-medium">{selectedClient.registration.status ?? '-'}</p>
            </div>
          </div>
        </div>

        {/* Medical History */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Medical History</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div>
              <span className="text-sm text-slate-600">Previous HTC Status:</span>
              <p className="font-medium">{selectedClient.medicalHistory.previousHtcStatus ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Previous HCV Status:</span>
              <p className="font-medium">{selectedClient.medicalHistory.previousHcvStatus ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Previous HBV Status:</span>
              <p className="font-medium">{selectedClient.medicalHistory.previousHbvStatus ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">ART Status:</span>
              <p className="font-medium">{selectedClient.medicalHistory.artStatus ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">MMT Status:</span>
              <p className="font-medium">{selectedClient.medicalHistory.mmtStatus ?? '-'}</p>
            </div>
          </div>
        </div>

        {/* Risk Factors */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">Risk Factors</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <span className="text-sm text-slate-600">Risk 1:</span>
              <p className="font-medium">{selectedClient.riskFactors.risk1 ?? '-'}</p>
            </div>
            <div>
              <span className="text-sm text-slate-600">Risk 2:</span>
              <p className="font-medium">{selectedClient.riskFactors.risk2 ?? '-'}</p>
            </div>
          </div>
        </div>

        {/* Remarks */}
        {selectedClient.remark && (
          <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
            <h3 className="text-lg font-bold text-slate-900 mb-4">Remarks</h3>
            <p className="text-slate-700">{selectedClient.remark}</p>
          </div>
        )}

        {/* Visit History */}
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">
            Visit History ({selectedClient.visitCount} visits)
          </h3>
          {selectedClient.visits.length === 0 ? (
            <p className="text-slate-600">No visit records found.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead className="bg-slate-50 border-b border-slate-200">
                  <tr>
                    <th className="p-2 text-left font-medium">Date</th>
                    <th className="p-2 text-left font-medium">Service Type</th>
                    <th className="p-2 text-left font-medium">Service Point</th>
                    <th className="p-2 text-left font-medium">Township</th>
                    <th className="p-2 text-left font-medium">Site</th>
                    <th className="p-2 text-left font-medium">Remark</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedClient.visits.map((visit, idx) => (
                    <tr key={idx} className="border-b border-slate-100">
                      <td className="p-2">{formatDate(visit.serviceDate)}</td>
                      <td className="p-2">{visit.serviceType ?? '-'}</td>
                      <td className="p-2">{visit.servicePoint ?? '-'}</td>
                      <td className="p-2">{visit.township ?? '-'}</td>
                      <td className="p-2">{visit.psite ?? '-'}</td>
                      <td className="p-2 text-xs">{visit.remark ?? '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    );
  }

  // Search view
  return (
    <div className="space-y-4">
      {/* Search interface */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
        <h2 className="text-lg sm:text-xl font-bold text-slate-900 mb-4">Client Search</h2>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="Search by name, MIS ID, address, or village..."
            className="flex-1 border border-slate-300 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
          />
          <button
            onClick={handleSearch}
            disabled={loading || !query.trim()}
            className="bg-indigo-600 text-white rounded-lg px-6 py-3 font-medium hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed min-h-[44px] sm:w-auto"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>
      </div>

      {/* Loading state */}
      {loading && <LoadingSpinner />}

      {/* Error state */}
      {error && <ErrorMessage message={error} />}

      {/* Search results */}
      {!loading && !error && searchResults.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
          <h3 className="text-lg font-bold text-slate-900 mb-4">
            Search Results ({searchResults.length})
          </h3>
          <div className="space-y-2">
            {searchResults.map((client) => (
              <button
                key={client.ccode}
                onClick={() => handleClientClick(client.ccode)}
                className="w-full text-left border border-slate-200 rounded-lg p-4 hover:bg-slate-50 hover:border-indigo-300 transition-colors focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                  <div>
                    <p className="font-bold text-slate-900">{client.name}</p>
                    <p className="text-sm text-slate-600">
                      MIS ID: {client.ccode} • {client.gender}, {client.age ?? '?'} years
                    </p>
                  </div>
                  <div className="text-sm text-slate-600">
                    <p>{client.address ?? '-'}</p>
                    {client.registrationDate && (
                      <p className="text-xs">Registered: {formatDate(client.registrationDate)}</p>
                    )}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && query.trim() && searchResults.length === 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
          <p className="text-slate-600">No clients found matching "{query}"</p>
        </div>
      )}

      {/* Details loading state */}
      {detailsLoading && (
        <div className="bg-white border border-slate-200 rounded-xl p-8">
          <LoadingSpinner />
        </div>
      )}

      {/* Details error state */}
      {detailsError && <ErrorMessage message={detailsError} />}
    </div>
  );
}
