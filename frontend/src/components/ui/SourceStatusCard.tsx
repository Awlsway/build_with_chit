/**
 * Source Status Card Component
 *
 * Displays the current status of MIS/LMIS data sources:
 * - Loading state
 * - Loaded sources with filenames
 * - Error states
 * - Refresh button
 */

import React, { useState, useEffect } from 'react';

export function SourceStatusCard() {
  const [status, setStatus] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function checkStatus() {
    setLoading(true);
    setError('');
    try {
      const response = await fetch('/api/data-sources/status', {credentials: 'same-origin'});
      if (response.ok) {
        setStatus(await response.json());
      } else {
        const result = await response.json();
        setError(result.detail?.code || 'Failed to check status');
      }
    } catch (e) {
      setError('Cannot connect to server');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    checkStatus();
    const interval = setInterval(() => {
      if (status?.loading) {
        checkStatus();
      }
    }, 2000);
    return () => clearInterval(interval);
  }, [status?.loading]);

  if (loading && !status) {
    return <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 sm:p-4">
      <p className="text-xs sm:text-sm text-blue-700">⏳ Checking data sources...</p>
    </div>;
  }

  if (error) {
    return <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 sm:p-4">
      <p className="text-xs sm:text-sm text-rose-700">❌ {error}</p>
      <button
        onClick={checkStatus}
        className="text-xs sm:text-sm font-medium underline mt-2 hover:text-rose-900 focus:outline-none focus:ring-2 focus:ring-rose-500 rounded px-1 py-0.5 transition-colors min-h-[44px] sm:min-h-0"
      >
        Retry
      </button>
    </div>;
  }

  if (!status) return null;

  if (status.loading || status.lastLoad.state === 'loading') {
    return <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 sm:p-4">
      <div className="flex items-center gap-2">
        <span className="animate-spin">⏳</span>
        <p className="text-xs sm:text-sm font-medium text-blue-900">Loading databases...</p>
      </div>
      <p className="text-xs text-blue-700 mt-2">Please wait while data sources are being loaded.</p>
    </div>;
  }

  if (status.lastLoad.state === 'failed') {
    return <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 sm:p-4">
      <p className="text-xs sm:text-sm font-medium text-rose-900">❌ Loading failed</p>
      <p className="text-xs text-rose-700 mt-1 break-words">{status.lastLoad.error || 'Unknown error'}</p>
      <button
        onClick={checkStatus}
        className="text-xs sm:text-sm font-medium underline mt-2 hover:text-rose-900 focus:outline-none focus:ring-2 focus:ring-rose-500 rounded px-1 py-0.5 transition-colors min-h-[44px] sm:min-h-0"
      >
        Retry
      </button>
    </div>;
  }

  if (status.snapshot) {
    const hasData = status.snapshot.mis.loaded || status.snapshot.lmis.loaded;
    return <div className="bg-white border border-slate-200 rounded-lg p-3 sm:p-4 space-y-3">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <h3 className="font-bold text-sm">Data Sources</h3>
        <button
          onClick={checkStatus}
          className="text-xs text-indigo-600 hover:text-indigo-800 underline self-start sm:self-auto focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded px-1 py-0.5 transition-colors min-h-[44px] sm:min-h-0"
        >
          Refresh
        </button>
      </div>
      {hasData ? (
        <>
          {status.snapshot.mis.loaded && (
            <div className="flex items-center gap-2 flex-wrap">
              <span className="w-2 h-2 rounded-full bg-green-500 flex-shrink-0"></span>
              <span className="text-xs sm:text-sm font-medium">MIS:</span>
              <span className="text-xs text-slate-600 break-all">{status.snapshot.mis.fileName}</span>
            </div>
          )}
          {status.snapshot.lmis.loaded && (
            <div className="flex items-center gap-2 flex-wrap">
              <span className="w-2 h-2 rounded-full bg-green-500 flex-shrink-0"></span>
              <span className="text-xs sm:text-sm font-medium">LMIS:</span>
              <span className="text-xs text-slate-600 break-all">{status.snapshot.lmis.fileName}</span>
            </div>
          )}
          <p className="text-xs text-green-700 bg-green-50 rounded p-2">
            ✓ Sources loaded successfully (snapshot v{status.snapshot.version})
          </p>
        </>
      ) : (
        <p className="text-xs text-slate-500">No data loaded. Check configuration or wait for loading to complete.</p>
      )}
    </div>;
  }

  return <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 sm:p-4">
    <p className="text-xs text-slate-600">No data sources loaded yet. Configure sources in config.toml and restart.</p>
  </div>;
}
