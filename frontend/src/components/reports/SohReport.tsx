/**
 * Stock on Hand (SOH) Report Component (Enhanced - WP-06D)
 *
 * Displays SOH report data with:
 * - Expandable lot details with expiry severity color-coding
 * - Essential/non-essential filtering
 * - Expiry severity filtering
 * - Search functionality
 * - Combined vs separate store view toggle
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { PrintButton } from '../ui/PrintButton';
import { PrintHeader } from '../ui/PrintHeader';
import { ExportButtons } from '../ui/ExportButtons';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { exportSohToExcel } from '../../utils/exportToExcel';
import { exportToPdf } from '../../utils/exportToPdf';
import type { SohItem, LotDetail } from '../../types';

export function SohReport() {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Filter and view state
  const [essentialFilter, setEssentialFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [showSeparateStores, setShowSeparateStores] = useState(false);
  const [expandedRows, setExpandedRows] = useState<Set<number>>(new Set());

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch('/api/soh-print-data', {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load SOH report');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version]);

  // Helper function to determine if an item has lots with a specific severity
  const itemHasSeverity = (item: SohItem, severity: string): boolean => {
    if (!item.lots || item.lots.length === 0) return false;
    return item.lots.some((lot: LotDetail) => {
      if (severity === 'red') return lot.expiry_severity === 'critical';
      if (severity === 'yellow') return lot.expiry_severity === 'warning';
      if (severity === 'green') return lot.expiry_severity === 'ok';
      return false;
    });
  };

  // Filter logic
  const filteredItems = useMemo(() => {
    if (!data) return [];

    return data.items.filter((item: SohItem) => {
      // Essential/non-essential filter
      if (essentialFilter === 'essential' && item.essentialName !== 'Essential') {
        return false;
      }
      if (essentialFilter === 'non-essential' && item.essentialName === 'Essential') {
        return false;
      }

      // Severity filter
      if (severityFilter !== 'all') {
        if (!itemHasSeverity(item, severityFilter)) {
          return false;
        }
      }

      // Search filter
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        const matchesDescription = item.description.toLowerCase().includes(term);
        const matchesID = item.desID.toString().includes(term);
        if (!matchesDescription && !matchesID) {
          return false;
        }
      }

      return true;
    });
  }, [data, essentialFilter, severityFilter, searchTerm]);

  // Toggle row expansion
  const toggleRow = (desID: number) => {
    setExpandedRows(prev => {
      const next = new Set(prev);
      if (next.has(desID)) {
        next.delete(desID);
      } else {
        next.add(desID);
      }
      return next;
    });
  };

  // Export handlers
  const handleExportExcel = useCallback(() => {
    if (data) {
      const year = new Date().getFullYear();
      exportSohToExcel(data, year, data.referenceDate);
    }
  }, [data]);

  const handleExportPdf = useCallback(() => {
    const year = new Date().getFullYear();
    exportToPdf('soh_report', year);
  }, []);

  // Get severity badge styling
  const getSeverityStyle = (severity: string | null) => {
    if (severity === 'critical') {
      return 'bg-red-100 text-red-700 border-red-200';
    }
    if (severity === 'warning') {
      return 'bg-yellow-100 text-yellow-700 border-yellow-200';
    }
    if (severity === 'ok') {
      return 'bg-green-100 text-green-700 border-green-200';
    }
    return 'bg-slate-100 text-slate-700 border-slate-200';
  };

  const getSeverityLabel = (severity: string | null) => {
    if (severity === 'critical') return 'Expired/3mo';
    if (severity === 'warning') return '3-6mo';
    if (severity === 'ok') return '6mo+';
    return 'Unknown';
  };

  // Reload function for error retry
  const reloadData = useCallback(() => {
    setLoading(true);
    setError('');
    fetch('/api/soh-print-data', {credentials: 'same-origin'})
      .then(async response => {
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load SOH report');
        }
      })
      .catch(() => setError('Cannot connect to server'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner message="Loading SOH report..." />;
  if (error) return <ErrorMessage message={error} onRetry={reloadData} title="Failed to load SOH report" />;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      {/* Print Header (visible only in print) */}
      <PrintHeader
        reportTitle="Stock on Hand (SOH) Report"
        reportingYear={new Date().getFullYear()}
        period="Current"
        snapshotVersion={version}
      />

      {/* Screen Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 print:hidden">
        <div>
          <h2 className="font-bold text-lg sm:text-xl">Stock on Hand (SOH) Report</h2>
          <p className="text-xs text-slate-500">Reference date: {data.referenceDate}</p>
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4">
          <ExportButtons
            onExportExcel={handleExportExcel}
            onExportPdf={handleExportPdf}
            disabled={loading || !data}
          />
          <PrintButton />
          <div className="flex items-center gap-2">
            <label className="text-xs text-slate-600">Store View:</label>
            <button
              onClick={() => setShowSeparateStores(!showSeparateStores)}
              className={`px-3 py-1 text-xs rounded border min-h-[44px] sm:min-h-0 ${
                showSeparateStores
                  ? 'bg-blue-50 border-blue-300 text-blue-700'
                  : 'bg-slate-50 border-slate-300 text-slate-700'
              }`}
            >
              {showSeparateStores ? 'Separate Stores' : 'Combined'}
            </button>
          </div>
        </div>
      </div>

      {/* Print-only header showing reference date */}
      <div className="hidden print:block text-sm text-slate-600 mb-2">
        Reference date: {data.referenceDate}
      </div>

      {/* Filters and Search - hidden in print */}
      <div className="flex gap-3 items-center flex-wrap print:hidden">
        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">Type:</label>
          <select
            value={essentialFilter}
            onChange={(e) => setEssentialFilter(e.target.value)}
            className="border rounded px-2 py-1 text-sm"
          >
            <option value="all">All Items</option>
            <option value="essential">Essential</option>
            <option value="non-essential">Non-Essential</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">Expiry:</label>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="border rounded px-2 py-1 text-sm"
          >
            <option value="all">All</option>
            <option value="red">🔴 Expired/3mo</option>
            <option value="yellow">🟡 3-6mo</option>
            <option value="green">🟢 6mo+</option>
          </select>
        </div>

        <div className="flex-1 min-w-[200px]">
          <input
            type="text"
            placeholder="Search by item description or ID..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="border rounded px-3 py-1 text-sm w-full"
          />
        </div>

        <div className="text-xs text-slate-500">
          Showing {filteredItems.length} of {data.items.length} items
        </div>
      </div>

      {/* Items Table with Expandable Lot Details */}
      <div className="overflow-x-auto -mx-5 sm:mx-0 print:mx-0">
        <div className="inline-block min-w-full align-middle">
          <div className="overflow-hidden border-x-0 sm:border-x sm:rounded">
            <div className="overflow-y-auto max-h-[400px] sm:max-h-[600px]">
              <table className="w-full text-sm min-w-[768px]">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2 w-8 print:hidden"></th>
              <th className="text-left p-2">Item</th>
              <th className="text-left p-2">Type</th>
              {showSeparateStores ? (
                <>
                  <th className="text-right p-2">Main Store</th>
                  <th className="text-right p-2">Sub Store</th>
                </>
              ) : (
                <th className="text-right p-2">Combined Stock</th>
              )}
              <th className="text-right p-2">Lots</th>
            </tr>
          </thead>
          <tbody>
            {filteredItems.map((item: SohItem) => {
              const isExpanded = expandedRows.has(item.desID);
              const hasLots = item.lots && item.lots.length > 0;

              return (
                <React.Fragment key={item.desID}>
                  <tr
                    className={`border-b hover:bg-slate-50 print:break-inside-avoid ${hasLots ? 'cursor-pointer' : ''}`}
                    onClick={() => hasLots && toggleRow(item.desID)}
                  >
                    <td className="p-2 print:hidden">
                      {hasLots && (
                        <svg
                          className={`w-4 h-4 text-slate-400 transition-transform ${isExpanded ? 'rotate-90' : ''}`}
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                        >
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      )}
                    </td>
                    <td className="p-2 text-xs">
                      <div>{item.description}</div>
                      <div className="text-slate-500 text-xs">ID: {item.desID}</div>
                    </td>
                    <td className="p-2 text-xs">
                      <span className={`px-2 py-1 rounded text-xs ${
                        item.essentialName === 'Essential'
                          ? 'bg-blue-100 text-blue-700'
                          : 'bg-slate-100 text-slate-700'
                      }`}>
                        {item.essentialName}
                      </span>
                    </td>
                    {showSeparateStores ? (
                      <>
                        <td className="p-2 text-right font-medium">{item.mainStoreSoh}</td>
                        <td className="p-2 text-right font-medium">{item.subStoreSoh}</td>
                      </>
                    ) : (
                      <td className="p-2 text-right font-medium">{item.combinedSoh}</td>
                    )}
                    <td className="p-2 text-right text-slate-600">{item.lotCount}</td>
                  </tr>

                  {/* Expanded Lot Details - always visible in print */}
                  {hasLots && (
                    <tr className={`bg-slate-50 ${isExpanded ? 'table-row' : 'hidden'} print:table-row print:break-inside-avoid`}>
                      <td colSpan={showSeparateStores ? 6 : 5} className="p-4">
                        <div className="text-xs">
                          <div className="font-semibold text-slate-700 mb-2">
                            Lot Details ({item.lots.length} lot{item.lots.length !== 1 ? 's' : ''})
                          </div>
                          <div className="overflow-x-auto">
                            <table className="w-full text-xs border rounded">
                              <thead className="bg-white">
                                <tr className="border-b">
                                  <th className="text-left p-2">Lot Number</th>
                                  <th className="text-left p-2">Expiry Date</th>
                                  <th className="text-right p-2">Main Store</th>
                                  <th className="text-right p-2">Sub Store</th>
                                  <th className="text-right p-2">Total Qty</th>
                                  <th className="text-left p-2">Status</th>
                                </tr>
                              </thead>
                              <tbody>
                                {item.lots.map((lot: LotDetail, idx: number) => (
                                  <tr key={idx} className="border-b">
                                    <td className="p-2 font-medium">{lot.lotNo}</td>
                                    <td className="p-2">{lot.exDate || 'N/A'}</td>
                                    <td className="p-2 text-right">{lot.mainStoreSoh}</td>
                                    <td className="p-2 text-right">{lot.subStoreSoh}</td>
                                    <td className="p-2 text-right font-medium">{lot.quantity}</td>
                                    <td className="p-2">
                                      <span className={`px-2 py-1 rounded border text-xs ${getSeverityStyle(lot.expiry_severity)}`}>
                                        {getSeverityLabel(lot.expiry_severity)}
                                      </span>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
              </div>
            </div>
          </div>
        </div>

        {filteredItems.length === 0 && (
          <div className="text-center py-8 text-slate-500 text-sm">
            No items match the current filters
          </div>
        )}
      </div>
    </div>
  );
}
