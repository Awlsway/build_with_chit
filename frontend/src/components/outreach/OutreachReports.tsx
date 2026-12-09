/**
 * Outreach Reports Page Component
 *
 * Main container for Outreach reporting with two tabs:
 * - Summary: Aggregated totals and statistics
 * - Records: Paginated encounter records table
 *
 * Shared filters: Month, Worker, Hotspot
 * Records tab adds: Search box for hotspot filtering
 */

import React, { useState } from 'react';
import { ReportFilters } from '../../types/outreach';
import { OutreachFilters } from './OutreachFilters';
import { SummaryTab } from './SummaryTab';
import { RecordsTab } from './RecordsTab';
import { ErrorBoundary } from '../ui/ErrorBoundary';

type TabView = 'summary' | 'records';

export function OutreachReports() {
  const [activeTab, setActiveTab] = useState<TabView>('summary');
  const [filters, setFilters] = useState<ReportFilters>({
    year: 0,
    month: 0,
    worker_id: undefined,
    hotspot_id: undefined
  });
  const [searchValue, setSearchValue] = useState('');

  return (
    <div className="space-y-4">
      {/* Page header */}
      <div className="print:hidden">
        <h2 className="text-xl sm:text-2xl font-bold text-slate-900">Outreach Reports</h2>
        <p className="text-sm text-slate-600">View encounter summaries and detailed records</p>
      </div>

      {/* Filters */}
      <OutreachFilters
        filters={filters}
        onFiltersChange={setFilters}
        showSearch={activeTab === 'records'}
        searchValue={searchValue}
        onSearchChange={setSearchValue}
      />

      {/* Tab navigation */}
      <div className="flex gap-2 border-b border-slate-200 print:hidden">
        <button
          onClick={() => setActiveTab('summary')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'summary'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Summary
        </button>
        <button
          onClick={() => setActiveTab('records')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'records'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Records
        </button>
      </div>

      {/* Tab content */}
      <ErrorBoundary>
        {activeTab === 'summary' ? (
          <SummaryTab filters={filters} />
        ) : (
          <RecordsTab filters={filters} searchValue={searchValue} />
        )}
      </ErrorBoundary>
    </div>
  );
}
