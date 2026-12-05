/**
 * Logistics Dashboard Component
 *
 * Displays LMIS logistics data:
 * - Summary cards (total items, critical/warning stock)
 * - Alerts list
 * - Items table with stock status
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import type { LogisticsItem, Alert } from '../../types';

export function LogisticsReport() {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch('/api/lmis-data', {credentials: 'same-origin'});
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

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading logistics data...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  const criticalItems = data.items.filter((item: LogisticsItem) => item.status === 'critical');
  const warningItems = data.items.filter((item: LogisticsItem) => item.status === 'warning');

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <h2 className="font-bold text-lg">Logistics Dashboard</h2>

      {/* Summary Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-slate-50 border rounded-lg p-4">
          <p className="text-xs text-slate-600 mb-1">Total Items</p>
          <p className="text-2xl font-bold">{data.summary.totalItems || data.items.length}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-4">
          <p className="text-xs text-rose-600 mb-1">Critical Stock</p>
          <p className="text-2xl font-bold text-rose-900">{criticalItems.length}</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
          <p className="text-xs text-orange-600 mb-1">Warning Stock</p>
          <p className="text-2xl font-bold text-orange-900">{warningItems.length}</p>
        </div>
      </div>

      {/* Alerts */}
      {data.alerts.length > 0 && (
        <div>
          <h3 className="font-semibold mb-2">Alerts ({data.alerts.length})</h3>
          <div className="space-y-2 max-h-32 overflow-auto">
            {data.alerts.slice(0, 5).map((alert: Alert, i: number) => (
              <div key={i} className={`p-2 rounded border text-sm ${
                alert.severity === 'critical' ? 'bg-rose-50 border-rose-200 text-rose-800' :
                alert.severity === 'high' ? 'bg-orange-50 border-orange-200 text-orange-800' :
                'bg-yellow-50 border-yellow-200 text-yellow-800'
              }`}>
                {alert.message}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Items Table (top 20) */}
      <div>
        <h3 className="font-semibold mb-2">Stock Status</h3>
        <div className="overflow-auto max-h-80 border rounded">
          <table className="w-full text-sm">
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
              {data.items.slice(0, 20).map((item: LogisticsItem) => (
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
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-500 mt-2">Showing 20 of {data.items.length} items</p>
      </div>
    </div>
  );
}
