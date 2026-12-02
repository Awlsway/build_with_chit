import React, {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

type KPI = {r_no:number; indicator:string; value:number|null; breakdown:Record<string,Record<string,number>>; target?:number; achievement_pct?:number; remaining?:number; status?:string};
type LogisticsItem = {desID:number; description:string; combinedSoh:number; avgConsumption:number; mos:number; status:string; lots:any[]};
type Alert = {type:string; severity:string; desID:number; description:string; message:string};
type Check = {ccid:number; s_no:number; description:string; category:string; status:string; failureCount:number};
type SohItem = {desID:number; description:string; essentialName:string; combinedSoh:number; lotCount:number; lots:any[]};

// Custom hook: Poll snapshot version for auto-refresh
function useSnapshotVersion() {
  const [version, setVersion] = useState(0);

  useEffect(() => {
    async function checkVersion() {
      try {
        const response = await fetch('/api/data-sources/status', {credentials: 'same-origin'});
        if (response.ok) {
          const status = await response.json();
          if (status.snapshot) {
            setVersion(status.snapshot.version);
          }
        }
      } catch (e) {
        // Silent fail - just keep current version
      }
    }

    checkVersion();
    const interval = setInterval(checkVersion, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, []);

  return version;
}

// WP-04B: Source status and loading indicator (unchanged from Phase 4)
function SourceStatusCard() {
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

  React.useEffect(() => {
    checkStatus();
    const interval = setInterval(() => {
      if (status?.loading) {
        checkStatus();
      }
    }, 2000);
    return () => clearInterval(interval);
  }, [status?.loading]);

  if (loading && !status) {
    return <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
      <p className="text-sm text-blue-700">⏳ Checking data sources...</p>
    </div>;
  }

  if (error) {
    return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4">
      <p className="text-sm text-rose-700">❌ {error}</p>
      <button onClick={checkStatus} className="text-sm underline mt-2">Retry</button>
    </div>;
  }

  if (!status) return null;

  if (status.loading || status.lastLoad.state === 'loading') {
    return <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
      <div className="flex items-center gap-2">
        <span className="animate-spin">⏳</span>
        <p className="text-sm font-medium text-blue-900">Loading databases...</p>
      </div>
      <p className="text-xs text-blue-700 mt-2">Please wait while data sources are being loaded.</p>
    </div>;
  }

  if (status.lastLoad.state === 'failed') {
    return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4">
      <p className="text-sm font-medium text-rose-900">❌ Loading failed</p>
      <p className="text-xs text-rose-700 mt-1">{status.lastLoad.error || 'Unknown error'}</p>
      <button onClick={checkStatus} className="text-sm underline mt-2">Retry</button>
    </div>;
  }

  if (status.snapshot) {
    const hasData = status.snapshot.mis.loaded || status.snapshot.lmis.loaded;
    return <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-sm">Data Sources</h3>
        <button onClick={checkStatus} className="text-xs text-indigo-600 underline">Refresh</button>
      </div>
      {hasData ? (
        <>
          {status.snapshot.mis.loaded && (
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-500"></span>
              <span className="text-sm font-medium">MIS:</span>
              <span className="text-xs text-slate-600">{status.snapshot.mis.fileName}</span>
            </div>
          )}
          {status.snapshot.lmis.loaded && (
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-500"></span>
              <span className="text-sm font-medium">LMIS:</span>
              <span className="text-xs text-slate-600">{status.snapshot.lmis.fileName}</span>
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

  return <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
    <p className="text-xs text-slate-600">No data sources loaded yet. Configure sources in config.toml and restart.</p>
  </div>;
}

// Tab 1: Clinical KPIs (all 98 indicators)
function ClinicalKPITab({period}:{period:string}) {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch(`/api/data?period=${period}`, {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load clinical data');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version, period]); // Reload when snapshot version or period changes

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading clinical data...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="font-bold text-lg">Clinical KPIs ({data.kpis.length} indicators)</h2>
        <span className="text-xs text-slate-500">Reporting year: {data.reportingYear} · Period: {data.period}</span>
      </div>

      {/* Key KPI Cards */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4">
          <p className="text-xs text-indigo-600 font-medium mb-1">Prevention Reach</p>
          <p className="text-2xl font-bold text-indigo-900">{data.kpis[0]?.value ?? '-'}</p>
        </div>
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-xs text-blue-600 font-medium mb-1">HIV Testing</p>
          <p className="text-2xl font-bold text-blue-900">{data.kpis[5]?.value ?? '-'}</p>
        </div>
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
          <p className="text-xs text-purple-600 font-medium mb-1">HIV Positive</p>
          <p className="text-2xl font-bold text-purple-900">{data.kpis[10]?.value ?? '-'}</p>
        </div>
      </div>

      {/* All KPIs Table */}
      <div className="overflow-auto max-h-96 border rounded">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2">R.No</th>
              <th className="text-left p-2">Indicator</th>
              <th className="text-right p-2">Value</th>
              <th className="text-right p-2">Target</th>
              <th className="text-right p-2">Achievement</th>
            </tr>
          </thead>
          <tbody>
            {data.kpis.map((kpi: KPI) => (
              <tr key={kpi.r_no} className="border-b hover:bg-slate-50">
                <td className="p-2">{kpi.r_no}</td>
                <td className="p-2 text-xs">{kpi.indicator}</td>
                <td className="p-2 text-right font-medium">{kpi.value ?? '-'}</td>
                <td className="p-2 text-right text-slate-600">{kpi.target ?? '-'}</td>
                <td className="p-2 text-right">
                  {kpi.achievement_pct ? `${kpi.achievement_pct.toFixed(1)}%` : '-'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Tab 2: Logistics Dashboard
function LogisticsDashboard() {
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

// Tab 3: Cross-Checks
function CrossChecksTab() {
  const version = useSnapshotVersion();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadData() {
      setLoading(true);
      setError('');
      try {
        const response = await fetch('/api/audit-print-data', {credentials: 'same-origin'});
        if (response.ok) {
          setData(await response.json());
        } else {
          const result = await response.json();
          setError(result.detail?.message || 'Failed to load cross-checks');
        }
      } catch (e) {
        setError('Cannot connect to server');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [version]);

  if (loading) return <div className="bg-white border rounded-xl p-5">Loading cross-checks...</div>;
  if (error) return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 text-rose-700">{error}</div>;
  if (!data) return null;

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <h2 className="font-bold text-lg">Cross-Checks ({data.checks.length} rules)</h2>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-slate-50 border rounded-lg p-4">
          <p className="text-xs text-slate-600 mb-1">Total Checks</p>
          <p className="text-2xl font-bold">{data.summary.totalChecks}</p>
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <p className="text-xs text-green-600 mb-1">Passed</p>
          <p className="text-2xl font-bold text-green-900">{data.summary.passed}</p>
        </div>
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-4">
          <p className="text-xs text-rose-600 mb-1">Failed</p>
          <p className="text-2xl font-bold text-rose-900">{data.summary.failed}</p>
        </div>
        <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
          <p className="text-xs text-orange-600 mb-1">Total Failures</p>
          <p className="text-2xl font-bold text-orange-900">{data.summary.totalFailures || 0}</p>
        </div>
      </div>

      {/* Checks Table */}
      <div className="overflow-auto max-h-96 border rounded">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 sticky top-0">
            <tr className="border-b">
              <th className="text-left p-2">CCID</th>
              <th className="text-left p-2">Description</th>
              <th className="text-left p-2">Category</th>
              <th className="text-center p-2">Status</th>
              <th className="text-right p-2">Failures</th>
            </tr>
          </thead>
          <tbody>
            {data.checks.map((check: Check) => (
              <tr key={check.ccid} className="border-b hover:bg-slate-50">
                <td className="p-2 font-medium">{check.ccid}</td>
                <td className="p-2 text-xs">{check.description}</td>
                <td className="p-2 text-xs text-slate-600">{check.category}</td>
                <td className="p-2 text-center">
                  <span className={`px-2 py-1 rounded text-xs font-medium ${
                    check.status === 'pass' ? 'bg-green-100 text-green-700' :
                    check.status === 'fail' ? 'bg-rose-100 text-rose-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {check.status}
                  </span>
                </td>
                <td className="p-2 text-right font-medium">{check.failureCount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// Tab 4: SOH Report
function SohPrintReport() {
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

// Main App with Tabs
function App() {
  const [user,setUser]=useState('');
  const [password,setPassword]=useState('');
  const [authenticated,setAuthenticated]=useState(false);
  const [period,setPeriod]=useState('annual');
  const [activeTab, setActiveTab] = useState('clinical');
  const [error,setError]=useState('');

  async function request(path:string,init?:RequestInit) {
    const response=await fetch(path,{credentials:'same-origin',...init});
    const result=await response.json();
    if (!response.ok) {
      if(response.status===401) {setAuthenticated(false);}
      throw Error(result.detail?.code || 'Request failed');
    }
    return result;
  }

  return <main className="max-w-6xl mx-auto p-6 space-y-6">
    <header>
      <h1 className="text-2xl font-bold text-slate-900">KSC Clinical &amp; Logistics Dashboard</h1>
      <p className="text-slate-500">Phase 5 WP-05F · Reporting year 2026</p>
    </header>

    {!authenticated ? <form className="bg-white border border-slate-200 rounded-xl p-6 space-y-4" onSubmit={async e=>{e.preventDefault();setError('');try {await request('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password})});setAuthenticated(true);setPassword('');}catch(e){setError(String(e));}}}>
      <h2 className="font-bold">Sign in</h2>
      <label className="block">Username<input className="block border rounded p-2 w-full" autoComplete="username" value={user} onChange={e=>setUser(e.target.value)} required /></label>
      <label className="block">Password<input className="block border rounded p-2 w-full" type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} required /></label>
      <button className="bg-indigo-600 text-white rounded px-4 py-2">Sign in</button>
    </form> : <>
      <SourceStatusCard />

      <div className="flex flex-wrap gap-4 items-center">
        <label>Reporting period
          <select className="border rounded p-2 ml-2" value={period} onChange={e=>setPeriod(e.target.value)}>
            <option value="annual">Annual</option>
            <option value="jan-jun">January–June</option>
            <option value="jul-dec">July–December</option>
          </select>
        </label>
        <button onClick={async()=>{try{await request('/api/logout',{method:'POST'});setAuthenticated(false);}catch(e){setError(String(e));}}} className="text-sm text-indigo-600 underline">Sign out</button>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-slate-200">
        <button
          onClick={() => setActiveTab('clinical')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition ${
            activeTab === 'clinical'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          Clinical KPIs
        </button>
        <button
          onClick={() => setActiveTab('logistics')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition ${
            activeTab === 'logistics'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          Logistics
        </button>
        <button
          onClick={() => setActiveTab('crosschecks')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition ${
            activeTab === 'crosschecks'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          Cross-Checks
        </button>
        <button
          onClick={() => setActiveTab('soh')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition ${
            activeTab === 'soh'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          SOH Report
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'clinical' && <ClinicalKPITab period={period} />}
      {activeTab === 'logistics' && <LogisticsDashboard />}
      {activeTab === 'crosschecks' && <CrossChecksTab />}
      {activeTab === 'soh' && <SohPrintReport />}
    </>}

    {error && <p role="alert" className="bg-rose-50 text-rose-700 p-4 rounded">{error}</p>}
  </main>;
}

createRoot(document.getElementById('root')!).render(<App/>);
