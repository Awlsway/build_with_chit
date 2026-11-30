import React, {useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';

type KPI = {id:string; value:number; breakdown:Record<string,Record<string,number>>};

// WP-04B: Source status and loading indicator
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

    // Poll while loading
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

  // Currently loading databases
  if (status.loading || status.lastLoad.state === 'loading') {
    return <div className="bg-blue-50 border border-blue-200 rounded-xl p-4">
      <div className="flex items-center gap-2">
        <span className="animate-spin">⏳</span>
        <p className="text-sm font-medium text-blue-900">Loading databases...</p>
      </div>
      <p className="text-xs text-blue-700 mt-2">Please wait while data sources are being loaded.</p>
    </div>;
  }

  // Last load failed
  if (status.lastLoad.state === 'failed') {
    return <div className="bg-rose-50 border border-rose-200 rounded-xl p-4">
      <p className="text-sm font-medium text-rose-900">❌ Loading failed</p>
      <p className="text-xs text-rose-700 mt-1">{status.lastLoad.error || 'Unknown error'}</p>
      <button onClick={checkStatus} className="text-sm underline mt-2">Retry</button>
    </div>;
  }

  // Successfully loaded
  if (status.snapshot) {
    const hasData = status.snapshot.mis.loaded || status.snapshot.lmis.loaded;

    return <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-sm">Data Sources</h3>
        <button onClick={checkStatus} className="text-xs text-indigo-600 underline">Refresh</button>
      </div>

      {hasData ? (
        <>
          {/* MIS Status */}
          {status.snapshot.mis.loaded && (
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-500"></span>
              <span className="text-sm font-medium">MIS:</span>
              <span className="text-xs text-slate-600">{status.snapshot.mis.fileName}</span>
            </div>
          )}

          {/* LMIS Status */}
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
        <p className="text-xs text-slate-500">
          No data loaded. Check configuration or wait for loading to complete.
        </p>
      )}
    </div>;
  }

  // No snapshot yet
  return <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
    <p className="text-xs text-slate-600">
      No data sources loaded yet. Configure sources in config.toml and restart.
    </p>
  </div>;
}

// Retained Prevention Reach card from ClinicalKPITab.tsx. Target display is
// explicitly unavailable in this slice; no fabricated target/achievement.
function ReachCard({kpi}:{kpi:KPI}) {
  return <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Prevention Reach</h3>
    <div className="flex justify-between items-end mb-2">
      <span className="text-3xl font-bold text-slate-900" data-testid="reach-value">{kpi.value}</span>
      <span className="text-xs font-medium text-slate-400 bg-slate-50 px-2 py-1 rounded border border-slate-200">Targets unavailable in Phase 1</span>
    </div>
  </div>;
}

function App() {
  const [user,setUser]=useState('');
  const [password,setPassword]=useState('');
  const [authenticated,setAuthenticated]=useState(false);
  const [period,setPeriod]=useState('annual');
  const [data,setData]=useState<any>(null);
  const [error,setError]=useState('');
  async function request(path:string,init?:RequestInit) {
    const response=await fetch(path,{credentials:'same-origin',...init});
    const result=await response.json();
    if (!response.ok) {
      if(response.status===401) {setAuthenticated(false);setData(null);}
      throw Error(result.detail?.code || 'Request failed');
    }
    return result;
  }
  async function load(selected=period) {
    setData(null);setError('');
    try {setData(await request('/api/data?period='+selected));} catch(e) {setError(String(e));}
  }
  return <main className="max-w-4xl mx-auto p-6 space-y-6">
    <header><h1 className="text-2xl font-bold text-slate-900">KSC Clinical &amp; Logistics Dashboard</h1>
    <p className="text-slate-500">Phase 1 technical proof · Reporting year 2026</p></header>
    {!authenticated ? <form className="bg-white border border-slate-200 rounded-xl p-6 space-y-4" onSubmit={async e=>{e.preventDefault();setError('');try {await request('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password})});setAuthenticated(true);setPassword('');await load();}catch(e){setError(String(e));}}}>
      <h2 className="font-bold">Sign in with a fresh proof account</h2>
      <label className="block">Username<input className="block border rounded p-2 w-full" autoComplete="username" value={user} onChange={e=>setUser(e.target.value)} required /></label>
      <label className="block">Password<input className="block border rounded p-2 w-full" type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} required /></label>
      <button className="bg-indigo-600 text-white rounded px-4 py-2">Sign in</button>
    </form> : <>
      {/* WP-04B: Source status indicator */}
      <SourceStatusCard />

      <div className="flex flex-wrap gap-4 items-center"><label>Reporting period <select className="border rounded p-2" value={period} onChange={e=>{setPeriod(e.target.value);load(e.target.value);}}><option value="annual">Annual</option><option value="jan-jun">January–June</option><option value="jul-dec">July–December</option></select></label>
      <button onClick={()=>load()}>Reload sources</button><button onClick={async()=>{try{await request('/api/logout',{method:'POST'});setAuthenticated(false);setData(null);}catch(e){setError(String(e));}}}>Sign out</button></div>
      {data && <><p role="status" className="bg-amber-50 border border-amber-200 rounded p-3">Phase 1 candidate: Python ADO with ACE OLE DB 16.0. Native deployment acceptance pending.</p><ReachCard kpi={data.kpis[0]}/><p className="text-sm text-slate-500">PWID registration rows; duplicate rows retain existing counting behavior.</p>
      <section className="bg-white border rounded-xl p-5"><h2 className="font-bold mb-3">Demographic breakdown</h2>{Object.entries(data.kpis[0].breakdown).map(([key,values])=><p key={key}>{key}: {Object.entries(values as Record<string,number>).map(([name,value])=>`${name}: ${value}`).join(' · ')}</p>)}</section></>}
    </>}
    {error && <p role="alert" className="bg-rose-50 text-rose-700 p-4 rounded">{error}</p>}
    <nav aria-label="Unbuilt modules" className="flex flex-wrap gap-3">{['Logistics','Targets','EDB','Client Services','Documents','Outreach','Backup'].map(name=><button key={name} disabled className="border rounded px-3 py-2 text-slate-400">{name} — unavailable</button>)}</nav>
  </main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
