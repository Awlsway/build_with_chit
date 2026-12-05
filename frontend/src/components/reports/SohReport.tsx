/**
 * Stock on Hand (SOH) Report Component
 *
 * Displays SOH report data with:
 * - Essential items table
 * - Non-essential items table (top 10)
 * - Reference date display
 */

import React, { useState, useEffect } from 'react';
import { useSnapshotVersion } from '../../hooks/useSnapshotVersion';
import type { SohItem } from '../../types';

export function SohReport() {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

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

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading SOH report...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  const essentialItems = data.items.filter((item: SohItem) => item.essentialName === 'Essential');
  const nonEssentialItems = data.items.filter((item: SohItem) => item.essentialName !== 'Essential');

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <h2 className="font-bold text-lg">Stock on Hand (SOH) Report</h2>
      <p className="text-xs text-slate-500">Reference date: {data.referenceDate}</p>

      {/* Essential Items */}
      <div>
        <h3 className="font-semibold mb-2">Essential Items ({essentialItems.length})</h3>
        <div className="overflow-auto max-h-64 border rounded">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 sticky top-0">
              <tr className="border-b">
                <th className="text-left p-2">Item</th>
                <th className="text-right p-2">Combined Stock</th>
                <th className="text-right p-2">Lots</th>
              </tr>
            </thead>
            <tbody>
              {essentialItems.map((item: SohItem) => (
                <tr key={item.desID} className="border-b hover:bg-slate-50">
                  <td className="p-2 text-xs">{item.description}</td>
                  <td className="p-2 text-right font-medium">{item.combinedSoh}</td>
                  <td className="p-2 text-right text-slate-600">{item.lotCount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Non-Essential Items (top 10) */}
      <div>
        <h3 className="font-semibold mb-2">Non-Essential Items</h3>
        <div className="overflow-auto max-h-64 border rounded">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 sticky top-0">
              <tr className="border-b">
                <th className="text-left p-2">Item</th>
                <th className="text-right p-2">Combined Stock</th>
                <th className="text-right p-2">Lots</th>
              </tr>
            </thead>
            <tbody>
              {nonEssentialItems.slice(0, 10).map((item: SohItem) => (
                <tr key={item.desID} className="border-b hover:bg-slate-50">
                  <td className="p-2 text-xs">{item.description}</td>
                  <td className="p-2 text-right font-medium">{item.combinedSoh}</td>
                  <td className="p-2 text-right text-slate-600">{item.lotCount}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-500 mt-2">Showing 10 of {nonEssentialItems.length} non-essential items</p>
      </div>
    </div>
  );
}
