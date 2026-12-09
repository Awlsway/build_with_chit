/**
 * Client Search & Details Component - Phase 7 WP-07A and WP-07B
 *
 * Provides client search functionality and detailed client records:
 * - Search by name, MIS ID, address, or village (WP-07A)
 * - Untested clients list with filters and CSV export (WP-07B)
 * - Results list with key identifiers
 * - Detail view with demographics, location, medical history, and visit records
 * - Automatic refresh when data changes
 */

import React, { useState, useEffect } from 'react';
import { ClientSearch } from './clients/ClientSearch';
import { NSSummary } from './clients/NSSummary';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { getApiUrl } from '../../config/api';

type ClientView = 'search' | 'untested' | 'ns' | 'archived';

// WP-07A: Client search interfaces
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

// WP-07B: Untested clients interfaces
interface UntestedClient {
  ccode: string;
  name: string;
  age?: number;
  gender: string;
  address?: string;
  wardVil?: number;
  township?: number;
  registrationDate?: string;
  riskLevel: 'high' | 'medium' | 'low';
  risk1?: number;
  risk2?: number;
}

interface UntestedFilters {
  age_min?: number;
  age_max?: number;
  gender?: string;
  township?: number;
  risk_level?: string;
  sort_by?: string;
  sort_order?: string;
}

export function ClientsReport() {
  // View state
  const [activeView, setActiveView] = useState<ClientView>('search');

  // Search state (WP-07A)
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState<ClientSearchResult[]>([]);
  const [selectedClient, setSelectedClient] = useState<ClientDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState('');

  // Untested clients state (WP-07B)
  const [untestedClients, setUntestedClients] = useState<UntestedClient[]>([]);
  const [untestedLoading, setUntestedLoading] = useState(false);
  const [untestedError, setUntestedError] = useState('');
  const [filters, setFilters] = useState<UntestedFilters>({
    sort_by: 'name',
    sort_order: 'asc'
  });

  const { version } = useSnapshotVersion();

  // Auto-refresh on data version change
  useEffect(() => {
    // Only re-search if we have an active query
    if (activeView === 'search' && query.trim()) {
      handleSearch();
    }
    // Reload untested clients if on that view
    if (activeView === 'untested') {
      fetchUntestedClients();
    }
    // Clear selected client on data change
    setSelectedClient(null);
  }, [version]);

  // Load untested clients on view change
  useEffect(() => {
    if (activeView === 'untested' && untestedClients.length === 0) {
      fetchUntestedClients();
    }
  }, [activeView]);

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
      const result = await request(`/api/clients/${encodeURIComponent(ccode)}`);
      setSelectedClient(result);
    } catch (e) {
      setDetailsError(e instanceof Error ? e.message : String(e));
    } finally {
      setDetailsLoading(false);
    }
  }

  // WP-07B: Fetch untested clients with filters
  async function fetchUntestedClients() {
    setUntestedLoading(true);
    setUntestedError('');

    try {
      // Build query string from filters
      const params = new URLSearchParams();
      if (filters.age_min !== undefined) params.append('age_min', String(filters.age_min));
      if (filters.age_max !== undefined) params.append('age_max', String(filters.age_max));
      if (filters.gender) params.append('gender', filters.gender);
      if (filters.township !== undefined) params.append('township', String(filters.township));
      if (filters.risk_level) params.append('risk_level', filters.risk_level);
      if (filters.sort_by) params.append('sort_by', filters.sort_by);
      if (filters.sort_order) params.append('sort_order', filters.sort_order);

      const result = await request(`/api/clients/untested?${params.toString()}`);
      setUntestedClients(result.results || []);
    } catch (e) {
      setUntestedError(e instanceof Error ? e.message : String(e));
      setUntestedClients([]);
    } finally {
      setUntestedLoading(false);
    }
  }

  // WP-07B: Handle CSV export
  async function handleExportCSV() {
    try {
      // Build query string from filters
      const params = new URLSearchParams();
      if (filters.age_min !== undefined) params.append('age_min', String(filters.age_min));
      if (filters.age_max !== undefined) params.append('age_max', String(filters.age_max));
      if (filters.gender) params.append('gender', filters.gender);
      if (filters.township !== undefined) params.append('township', String(filters.township));
      if (filters.risk_level) params.append('risk_level', filters.risk_level);
      if (filters.sort_by) params.append('sort_by', filters.sort_by);
      if (filters.sort_order) params.append('sort_order', filters.sort_order);

      const url = getApiUrl(`/api/clients/untested/export?${params.toString()}`);
      const link = document.createElement('a');
      link.href = url;
      link.download = `untested_clients_${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (e) {
      setUntestedError(e instanceof Error ? e.message : String(e));
    }
  }

  // WP-07B: Update filters and reload
  function updateFilters(newFilters: Partial<UntestedFilters>) {
    setFilters(prev => ({ ...prev, ...newFilters }));
  }

  // Apply filters (after user clicks Apply button)
  function applyFilters() {
    fetchUntestedClients();
  }

  // Clear all filters
  function clearFilters() {
    setFilters({ sort_by: 'name', sort_order: 'asc' });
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
      {/* Tab navigation */}
      <div className="flex gap-2 border-b border-slate-200">
        <button
          onClick={() => setActiveView('search')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeView === 'search'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Client Search
        </button>
        <button
          onClick={() => setActiveView('untested')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeView === 'untested'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Untested Clients
        </button>
        <button
          onClick={() => setActiveView('ns')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeView === 'ns'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          NS Summary
        </button>
        <button
          onClick={() => setActiveView('archived')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeView === 'archived'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Archived
        </button>
      </div>

      {/* Search view (WP-07A) */}
      {activeView === 'search' && (
        <>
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
        </>
      )}

      {/* Untested clients view (WP-07B) */}
      {activeView === 'untested' && (
        <>
          {/* Filters and controls */}
          <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg sm:text-xl font-bold text-slate-900">Untested Clients</h2>
              <button
                onClick={handleExportCSV}
                disabled={untestedClients.length === 0}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium bg-green-600 text-white rounded-lg hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed min-h-[44px]"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Export CSV
              </button>
            </div>

            {/* Filter controls */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {/* Age range */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Min Age</label>
                <input
                  type="number"
                  value={filters.age_min ?? ''}
                  onChange={(e) => updateFilters({ age_min: e.target.value ? parseInt(e.target.value) : undefined })}
                  placeholder="0"
                  min="0"
                  max="120"
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Max Age</label>
                <input
                  type="number"
                  value={filters.age_max ?? ''}
                  onChange={(e) => updateFilters({ age_max: e.target.value ? parseInt(e.target.value) : undefined })}
                  placeholder="120"
                  min="0"
                  max="120"
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                />
              </div>

              {/* Gender */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Gender</label>
                <select
                  value={filters.gender ?? ''}
                  onChange={(e) => updateFilters({ gender: e.target.value || undefined })}
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                >
                  <option value="">All</option>
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                </select>
              </div>

              {/* Risk level */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Risk Level</label>
                <select
                  value={filters.risk_level ?? ''}
                  onChange={(e) => updateFilters({ risk_level: e.target.value || undefined })}
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                >
                  <option value="">All</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>

            {/* Sort controls */}
            <div className="flex flex-col sm:flex-row gap-3">
              <div className="flex-1">
                <label className="block text-sm font-medium text-slate-700 mb-1">Sort By</label>
                <select
                  value={filters.sort_by ?? 'name'}
                  onChange={(e) => updateFilters({ sort_by: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                >
                  <option value="name">Name</option>
                  <option value="age">Age</option>
                  <option value="township">Township</option>
                  <option value="risk">Risk Level</option>
                </select>
              </div>

              <div className="flex-1">
                <label className="block text-sm font-medium text-slate-700 mb-1">Order</label>
                <select
                  value={filters.sort_order ?? 'asc'}
                  onChange={(e) => updateFilters({ sort_order: e.target.value })}
                  className="w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
                >
                  <option value="asc">Ascending</option>
                  <option value="desc">Descending</option>
                </select>
              </div>
            </div>

            {/* Action buttons */}
            <div className="flex gap-3">
              <button
                onClick={applyFilters}
                disabled={untestedLoading}
                className="bg-indigo-600 text-white rounded-lg px-6 py-2 font-medium hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed min-h-[44px]"
              >
                {untestedLoading ? 'Loading...' : 'Apply Filters'}
              </button>
              <button
                onClick={() => { clearFilters(); fetchUntestedClients(); }}
                disabled={untestedLoading}
                className="border border-slate-300 text-slate-700 rounded-lg px-6 py-2 font-medium hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:ring-offset-2 transition-colors disabled:bg-slate-100 disabled:cursor-not-allowed min-h-[44px]"
              >
                Clear Filters
              </button>
            </div>
          </div>

          {/* Loading state */}
          {untestedLoading && <LoadingSpinner />}

          {/* Error state */}
          {untestedError && <ErrorMessage message={untestedError} />}

          {/* Untested clients list */}
          {!untestedLoading && !untestedError && untestedClients.length > 0 && (
            <div className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6">
              <h3 className="text-lg font-bold text-slate-900 mb-4">
                Untested Clients ({untestedClients.length})
              </h3>
              <div className="overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead className="bg-slate-50 border-b border-slate-200">
                    <tr>
                      <th className="p-3 text-left font-medium">Name</th>
                      <th className="p-3 text-left font-medium">MIS ID</th>
                      <th className="p-3 text-left font-medium">Age</th>
                      <th className="p-3 text-left font-medium">Gender</th>
                      <th className="p-3 text-left font-medium">Township</th>
                      <th className="p-3 text-left font-medium">Risk Level</th>
                      <th className="p-3 text-left font-medium">Registration</th>
                    </tr>
                  </thead>
                  <tbody>
                    {untestedClients.map((client) => (
                      <tr key={client.ccode} className="border-b border-slate-100 hover:bg-slate-50">
                        <td className="p-3 font-medium">{client.name}</td>
                        <td className="p-3">{client.ccode}</td>
                        <td className="p-3">{client.age ?? '-'}</td>
                        <td className="p-3">{client.gender}</td>
                        <td className="p-3">{client.township ?? '-'}</td>
                        <td className="p-3">
                          <span className={`inline-flex px-2 py-1 rounded-full text-xs font-medium ${
                            client.riskLevel === 'high' ? 'bg-rose-100 text-rose-800' :
                            client.riskLevel === 'medium' ? 'bg-amber-100 text-amber-800' :
                            'bg-slate-100 text-slate-800'
                          }`}>
                            {client.riskLevel}
                          </span>
                        </td>
                        <td className="p-3 text-xs">{formatDate(client.registrationDate)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Empty state */}
          {!untestedLoading && !untestedError && untestedClients.length === 0 && (
            <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
              <p className="text-slate-600">No untested clients found with the current filters.</p>
            </div>
          )}
        </>
      )}

      {/* NS Summary view (WP-07C) */}
      {activeView === 'ns' && <NSSummary />}

      {/* Archived view - pending WP-07D merge */}
      {activeView === 'archived' && (
        <div className="bg-white border border-slate-200 rounded-xl p-8">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
            <div className="flex items-start gap-3">
              <svg className="w-5 h-5 text-blue-600 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <div>
                <h3 className="font-semibold text-blue-900 mb-1">Feature Pending</h3>
                <p className="text-sm text-blue-800">
                  Archived Clients feature is implemented in WP-07D but not yet merged to the integration branch.
                  This feature will be available after WP-07D is merged.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
