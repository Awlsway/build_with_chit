/**
 * Enhanced Logistics Dashboard Component (WP-06C)
 *
 * Displays LMIS logistics data with:
 * - Stock visualizations (SOH bar chart, MOS distribution)
 * - Prioritized alerts with severity indicators
 * - Filtering UI (status, search)
 * - Expiry timeline
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import { PrintButton } from '../ui/PrintButton';
import { PrintHeader } from '../ui/PrintHeader';
import { ExportButtons } from '../ui/ExportButtons';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { exportLogisticsToExcel } from '../../utils/exportToExcel';
import { exportToPdf } from '../../utils/exportToPdf';
import type { LogisticsItem, Alert } from '../../types';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

export function LogisticsReport() {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Filter states
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [expandedAlerts, setExpandedAlerts] = useState<Set<number>>(new Set());

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch('/api/lmis-data', {credentials: 'include'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load logistics data');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version]);

  // Filtered and sorted data
  const filteredItems = useMemo(() => {
    if (!data) return [];

    let items = data.items;

    // Apply status filter
    if (statusFilter !== 'all') {
      items = items.filter((item: LogisticsItem) => item.status === statusFilter);
    }

    // Apply search filter
    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      items = items.filter((item: LogisticsItem) =>
        item.description.toLowerCase().includes(query) ||
        item.desID.toString().includes(query)
      );
    }

    return items;
  }, [data, statusFilter, searchQuery]);

  const sortedAlerts = useMemo(() => {
    if (!data) return [];

    // Sort by severity: critical > high > medium
    const severityOrder: Record<string, number> = { critical: 3, high: 2, medium: 1 };
    return [...data.alerts].sort((a, b) =>
      (severityOrder[b.severity] || 0) - (severityOrder[a.severity] || 0)
    );
  }, [data]);

  const toggleAlert = (index: number) => {
    setExpandedAlerts(prev => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  // Export handlers
  const handleExportExcel = useCallback(() => {
    if (data) {
      const year = new Date().getFullYear();
      exportLogisticsToExcel(data, year, 'Current');
    }
  }, [data]);

  const handleExportPdf = useCallback(() => {
    const year = new Date().getFullYear();
    exportToPdf('logistics_dashboard', year);
  }, []);

  // Reload function for error retry
  const reloadData = useCallback(() => {
    setLoading(true);
    setError('');
    fetch('/api/lmis-data', {credentials: 'include'})
      .then(async response => {
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load logistics data');
        }
      })
      .catch(() => setError('Cannot connect to server'))
      .finally(() => setLoading(false));
  }, []);

  // Prepare chart data: Top 20 items by stock level
  const top20StockData = useMemo(() => {
    if (!data) return [];
    return [...data.items]
      .sort((a: LogisticsItem, b: LogisticsItem) => b.combinedSoh - a.combinedSoh)
      .slice(0, 20)
      .map((item: LogisticsItem) => ({
        name: item.description.length > 25 ? item.description.substring(0, 25) + '...' : item.description,
        stock: item.combinedSoh,
        status: item.status
      }));
  }, [data]);

  // MOS distribution data
  const mosDistributionData = useMemo(() => {
    if (!data) return [];
    const distribution = {
      critical: data.items.filter((i: LogisticsItem) => i.status === 'critical').length,
      warning: data.items.filter((i: LogisticsItem) => i.status === 'warning').length,
      adequate: data.items.filter((i: LogisticsItem) => i.status === 'adequate').length
    };
    return [
      { name: 'Critical (<1 mo)', value: distribution.critical, color: '#ef4444' },
      { name: 'Warning (1-3 mo)', value: distribution.warning, color: '#f97316' },
      { name: 'Adequate (>3 mo)', value: distribution.adequate, color: '#22c55e' }
    ].filter(d => d.value > 0);
  }, [data]);

  // Expiry timeline: Items expiring in 3/6/12 months
  const expiryTimeline = useMemo(() => {
    if (!data) return { within3Months: [], within6Months: [], within12Months: [] };
    const now = new Date();
    const threeMonths = new Date(now.getTime() + 90 * 24 * 60 * 60 * 1000);
    const sixMonths = new Date(now.getTime() + 180 * 24 * 60 * 60 * 1000);
    const twelveMonths = new Date(now.getTime() + 365 * 24 * 60 * 60 * 1000);

    const expiringItems = data.items
      .filter((item: LogisticsItem) => item.lots && item.lots.length > 0)
      .flatMap((item: LogisticsItem) =>
        item.lots
          .filter((lot: any) => lot.exDate)
          .map((lot: any) => ({
            ...lot,
            description: item.description,
            desID: item.desID,
            expiryDate: new Date(lot.exDate)
          }))
      )
      .filter((lot: any) => lot.expiryDate > now && lot.expiryDate <= twelveMonths);

    return {
      within3Months: expiringItems.filter((lot: any) => lot.expiryDate <= threeMonths),
      within6Months: expiringItems.filter((lot: any) => lot.expiryDate > threeMonths && lot.expiryDate <= sixMonths),
      within12Months: expiringItems.filter((lot: any) => lot.expiryDate > sixMonths && lot.expiryDate <= twelveMonths)
    };
  }, [data]);

  if (loading) return <LoadingSpinner message="Loading logistics data..." />;
  if (error) return <ErrorMessage message={error} onRetry={reloadData} title="Failed to load logistics data" />;
  if (!data) return null;

  const criticalItems = data.items.filter((item: LogisticsItem) => item.status === 'critical');
  const warningItems = data.items.filter((item: LogisticsItem) => item.status === 'warning');
  const adequateItems = data.items.filter((item: LogisticsItem) => item.status === 'adequate');

  return (
    <div className="bg-white border rounded-xl p-5 space-y-6">
      {/* Print Header (visible only in print) */}
      <PrintHeader
        reportTitle="Logistics Dashboard"
        reportingYear={new Date().getFullYear()}
        period="Current"
        snapshotVersion={version}
      />

      {/* Screen Header */}
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-3 print:hidden">
        <h2 className="font-bold text-lg sm:text-xl">Logistics Dashboard</h2>
        <div className="flex items-center gap-2">
          <ExportButtons
            onExportExcel={handleExportExcel}
            onExportPdf={handleExportPdf}
            disabled={loading || !data}
          />
          <PrintButton />
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4 print:break-inside-avoid">
        <div className="bg-slate-50 border rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-slate-600 mb-1">Total Items</p>
          <p className="text-xl sm:text-2xl font-bold">{data.summary.totalItems || data.items.length}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-rose-600 mb-1">Critical Stock</p>
          <p className="text-xl sm:text-2xl font-bold text-rose-900">{criticalItems.length}</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-orange-600 mb-1">Warning Stock</p>
          <p className="text-xl sm:text-2xl font-bold text-orange-900">{warningItems.length}</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-3 sm:p-4 summary-card">
          <p className="text-xs text-green-600 mb-1">Adequate Stock</p>
          <p className="text-xl sm:text-2xl font-bold text-green-900">{adequateItems.length}</p>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 sm:gap-4 print:break-inside-avoid">
        {/* SOH Bar Chart */}
        <div className="border rounded-lg p-3 sm:p-4 print:break-inside-avoid">
          <h3 className="font-semibold mb-3 text-sm">Top 20 Items by Stock Level</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={top20StockData} margin={{ top: 5, right: 10, left: 10, bottom: 60 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="name"
                angle={-45}
                textAnchor="end"
                height={80}
                tick={{ fontSize: 10 }}
              />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="stock" fill="#3b82f6">
                {top20StockData.map((entry, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={
                      entry.status === 'critical' ? '#ef4444' :
                      entry.status === 'warning' ? '#f97316' :
                      '#22c55e'
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* MOS Distribution */}
        <div className="border rounded-lg p-4 print:break-inside-avoid">
          <h3 className="font-semibold mb-3 text-sm">Stock Status Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={mosDistributionData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={(entry) => `${entry.name}: ${entry.value}`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {mosDistributionData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Expiry Timeline */}
      {(expiryTimeline.within3Months.length > 0 ||
        expiryTimeline.within6Months.length > 0 ||
        expiryTimeline.within12Months.length > 0) && (
        <div className="border rounded-lg p-4 print:break-inside-avoid">
          <h3 className="font-semibold mb-3">Expiry Timeline</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4">
            <div className="bg-rose-50 border border-rose-200 rounded p-3">
              <p className="text-xs text-rose-700 font-medium mb-1">Within 3 Months</p>
              <p className="text-xl sm:text-2xl font-bold text-rose-900">{expiryTimeline.within3Months.length}</p>
              <p className="text-xs text-rose-600 mt-1">Urgent attention needed</p>
            </div>
            <div className="bg-orange-50 border border-orange-200 rounded p-3">
              <p className="text-xs text-orange-700 font-medium mb-1">Within 6 Months</p>
              <p className="text-xl sm:text-2xl font-bold text-orange-900">{expiryTimeline.within6Months.length}</p>
              <p className="text-xs text-orange-600 mt-1">Monitor closely</p>
            </div>
            <div className="bg-yellow-50 border border-yellow-200 rounded p-3">
              <p className="text-xs text-yellow-700 font-medium mb-1">Within 12 Months</p>
              <p className="text-xl sm:text-2xl font-bold text-yellow-900">{expiryTimeline.within12Months.length}</p>
              <p className="text-xs text-yellow-600 mt-1">Plan usage</p>
            </div>
          </div>
        </div>
      )}

      {/* Prioritized Alerts */}
      {sortedAlerts.length > 0 && (
        <div className="print:break-inside-avoid">
          <h3 className="font-semibold mb-2">Alerts ({sortedAlerts.length})</h3>
          <div className="space-y-2">
            {sortedAlerts.map((alert: Alert, i: number) => {
              const isExpanded = expandedAlerts.has(i);
              const severityColors = {
                critical: 'bg-rose-50 border-rose-300 text-rose-800',
                high: 'bg-orange-50 border-orange-300 text-orange-800',
                medium: 'bg-yellow-50 border-yellow-300 text-yellow-800'
              };
              const badgeColors = {
                critical: 'bg-rose-500 text-white',
                high: 'bg-orange-500 text-white',
                medium: 'bg-yellow-500 text-white'
              };

              return (
                <div
                  key={i}
                  className={`border rounded print:break-inside-avoid ${severityColors[alert.severity as keyof typeof severityColors] || 'bg-gray-50 border-gray-300 text-gray-800'}`}
                >
                  <div
                    className="p-3 flex items-start gap-2 cursor-pointer hover:bg-opacity-80 print:cursor-auto"
                    onClick={() => toggleAlert(i)}
                  >
                    <span className={`px-2 py-0.5 rounded text-xs font-bold uppercase ${badgeColors[alert.severity as keyof typeof badgeColors] || 'bg-gray-500 text-white'}`}>
                      {alert.severity}
                    </span>
                    <div className="flex-1">
                      <p className="text-sm font-medium">{alert.message}</p>
                      {/* Show all alert details in print, expandable on screen */}
                      <div className={`${isExpanded ? 'block' : 'hidden'} print:block mt-2 pt-2 border-t border-current border-opacity-20 text-xs space-y-1`}>
                          <p><span className="font-semibold">Item ID:</span> {alert.desID}</p>
                          <p><span className="font-semibold">Description:</span> {alert.description}</p>
                          <p><span className="font-semibold">Type:</span> {alert.type}</p>
                        </div>
                    </div>
                    <span className="text-xs print:hidden">{isExpanded ? '▼' : '▶'}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Filter Controls - hidden in print */}
      <div className="flex gap-4 items-center border-t pt-4 print:hidden">
        <div className="flex gap-2">
          <button
            onClick={() => setStatusFilter('all')}
            className={`px-3 py-1 rounded text-sm font-medium ${
              statusFilter === 'all'
                ? 'bg-blue-500 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            All ({data.items.length})
          </button>
          <button
            onClick={() => setStatusFilter('critical')}
            className={`px-3 py-1 rounded text-sm font-medium ${
              statusFilter === 'critical'
                ? 'bg-rose-500 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            Critical ({criticalItems.length})
          </button>
          <button
            onClick={() => setStatusFilter('warning')}
            className={`px-3 py-1 rounded text-sm font-medium ${
              statusFilter === 'warning'
                ? 'bg-orange-500 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            Warning ({warningItems.length})
          </button>
          <button
            onClick={() => setStatusFilter('adequate')}
            className={`px-3 py-1 rounded text-sm font-medium ${
              statusFilter === 'adequate'
                ? 'bg-green-500 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            Adequate ({adequateItems.length})
          </button>
        </div>
        <div className="flex-1">
          <input
            type="text"
            placeholder="Search by item description or ID..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full px-3 py-1 border rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>

      {/* Items Table with Filtering */}
      <div>
        <h3 className="font-semibold mb-2">
          Stock Items
          {(statusFilter !== 'all' || searchQuery) && (
            <span className="text-sm font-normal text-slate-600 ml-2">
              (Showing {filteredItems.length} of {data.items.length})
            </span>
          )}
        </h3>
        <div className="overflow-x-auto -mx-5 sm:mx-0 print:mx-0">
          <div className="inline-block min-w-full align-middle">
            <div className="overflow-hidden border-x-0 sm:border-x sm:rounded">
              <div className="overflow-y-auto max-h-[400px] sm:max-h-96">
                <table className="w-full text-sm min-w-[640px]">
            <thead className="bg-slate-50 sticky top-0">
              <tr className="border-b">
                <th className="text-left p-2">Item</th>
                <th className="text-right p-2">Stock</th>
                <th className="text-right p-2">Avg Cons.</th>
                <th className="text-right p-2">MOS</th>
                <th className="text-center p-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-4 text-center text-slate-500">
                    No items match the current filters
                  </td>
                </tr>
              ) : (
                filteredItems.map((item: LogisticsItem) => (
                  <tr key={item.desID} className="border-b hover:bg-slate-50">
                    <td className="p-2 text-xs">{item.description}</td>
                    <td className="p-2 text-right font-medium">{item.combinedSoh}</td>
                    <td className="p-2 text-right text-slate-600">{item.avgConsumption?.toFixed(1) ?? '-'}</td>
                    <td className="p-2 text-right font-medium">{item.mos?.toFixed(1) ?? '-'}</td>
                    <td className="p-2 text-center">
                      <span className={`px-2 py-1 rounded text-xs font-medium ${
                        item.status === 'critical' ? 'bg-rose-100 text-rose-700' :
                        item.status === 'warning' ? 'bg-orange-100 text-orange-700' :
                        'bg-green-100 text-green-700'
                      }`}>
                        {item.status}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
