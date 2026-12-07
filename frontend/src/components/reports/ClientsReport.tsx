/**
 * Client Services - Phase 7 Module 1
 *
 * Comprehensive client services view with sub-navigation:
 * - WP-07A: Client Search & Details
 * - WP-07B: Untested Clients (placeholder)
 * - WP-07C: NS Summary & Details
 * - WP-07D: Archived Registry (placeholder)
 */

import React, { useState } from 'react';
import { ClientSearch } from './clients/ClientSearch';
import { NSSummary } from './clients/NSSummary';

type ClientView = 'search' | 'untested' | 'ns' | 'archived';

export function ClientsReport() {
  const [activeView, setActiveView] = useState<ClientView>('search');

  return (
    <div className="space-y-4">
      {/* Sub-navigation */}
      <div className="bg-white border border-slate-200 rounded-xl p-2">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setActiveView('search')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors min-h-[44px] ${
              activeView === 'search'
                ? 'bg-indigo-600 text-white'
                : 'text-slate-700 hover:bg-slate-100'
            }`}
          >
            Client Search
          </button>
          <button
            onClick={() => setActiveView('ns')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors min-h-[44px] ${
              activeView === 'ns'
                ? 'bg-indigo-600 text-white'
                : 'text-slate-700 hover:bg-slate-100'
            }`}
          >
            NS Program
          </button>
          <button
            onClick={() => setActiveView('untested')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors min-h-[44px] ${
              activeView === 'untested'
                ? 'bg-indigo-600 text-white'
                : 'text-slate-700 hover:bg-slate-100'
            }`}
          >
            Untested Clients
          </button>
          <button
            onClick={() => setActiveView('archived')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors min-h-[44px] ${
              activeView === 'archived'
                ? 'bg-indigo-600 text-white'
                : 'text-slate-700 hover:bg-slate-100'
            }`}
          >
            Archived Registry
          </button>
        </div>
      </div>

      {/* View Content */}
      {activeView === 'search' && <ClientSearch />}
      {activeView === 'ns' && <NSSummary />}
      {activeView === 'untested' && <ComingSoonView title="Untested Clients" />}
      {activeView === 'archived' && <ComingSoonView title="Archived Registry" />}
    </div>
  );
}

function ComingSoonView({ title }: { title: string }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
      <div className="max-w-md mx-auto space-y-3">
        <svg className="w-16 h-16 mx-auto text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
        </svg>
        <h3 className="text-lg font-bold text-slate-900">{title}</h3>
        <p className="text-slate-600">This feature is under development and will be available soon.</p>
      </div>
    </div>
  );
}
