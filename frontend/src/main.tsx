import React, {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
import './styles/print.css';
import {useReportingYear} from './hooks/useReportingYear';
import {SourceStatusCard} from './components/ui/SourceStatusCard';
import {ClinicalReport} from './components/reports/ClinicalReport';
import {LogisticsReport} from './components/reports/LogisticsReport';
import {CrossChecksReport} from './components/reports/CrossChecksReport';
import {SohReport} from './components/reports/SohReport';
import {TargetsView} from './components/reports/TargetsView';

// Main App with Authentication and Tabs
function App() {
  const [user,setUser]=useState('');
  const [password,setPassword]=useState('');
  const [authenticated,setAuthenticated]=useState(false);
  const [authUser, setAuthUser]=useState<any>(null);
  const [period,setPeriod]=useState('annual');
  const [activeTab, setActiveTab] = useState('clinical');
  const [error,setError]=useState('');
  const {year, loading: yearLoading, error: yearError, setYear} = useReportingYear();
  const [yearInput, setYearInput]=useState('');
  const [yearChangeError, setYearChangeError]=useState('');

  async function request(path:string,init?:RequestInit) {
    const response=await fetch(path,{credentials:'same-origin',...init});
    const result=await response.json();
    if (!response.ok) {
      if(response.status===401) {setAuthenticated(false);}
      throw Error(result.detail?.code || 'Request failed');
    }
    return result;
  }

  // Fetch current user info to check role
  useEffect(() => {
    if (authenticated) {
      async function fetchUser() {
        try {
          const result = await request('/api/me');
          setAuthUser(result);
        } catch (e) {
          // Silent fail - user might not be authenticated yet
        }
      }
      fetchUser();
    }
  }, [authenticated]);

  async function handleYearChange() {
    const newYear = parseInt(yearInput, 10);
    if (isNaN(newYear) || newYear < 2020 || newYear > 2030) {
      setYearChangeError('Year must be between 2020 and 2030');
      return;
    }

    try {
      setYearChangeError('');
      await setYear(newYear);
      setYearInput(''); // Clear input on success
    } catch (e) {
      setYearChangeError(e instanceof Error ? e.message : 'Failed to change year');
    }
  }

  return <main className="max-w-6xl mx-auto p-6 space-y-6">
    <header className="print:hidden">
      <h1 className="text-2xl font-bold text-slate-900">KSC Clinical &amp; Logistics Dashboard</h1>
      <p className="text-slate-500">Phase 6 WP-06A · Reporting year {yearLoading ? '...' : year || '2026'}</p>
    </header>

    {!authenticated ? <form className="bg-white border border-slate-200 rounded-xl p-6 space-y-4 print:hidden" onSubmit={async e=>{e.preventDefault();setError('');try {await request('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password})});setAuthenticated(true);setPassword('');}catch(e){setError(String(e));}}}>
      <h2 className="font-bold">Sign in</h2>
      <label className="block">Username<input className="block border rounded p-2 w-full" autoComplete="username" value={user} onChange={e=>setUser(e.target.value)} required /></label>
      <label className="block">Password<input className="block border rounded p-2 w-full" type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} required /></label>
      <button className="bg-indigo-600 text-white rounded px-4 py-2">Sign in</button>
      {error && <p role="alert" className="text-rose-700 text-sm">{error}</p>}
    </form> : <>
      <div className="print:hidden">
        <SourceStatusCard />
      </div>

      <div className="flex flex-wrap gap-4 items-center print:hidden">
        <label>Reporting period
          <select className="border rounded p-2 ml-2" value={period} onChange={e=>setPeriod(e.target.value)}>
            <option value="annual">Annual</option>
            <option value="jan-jun">January–June</option>
            <option value="jul-dec">July–December</option>
          </select>
        </label>

        {/* Reporting Year Selector */}
        <div className="flex items-center gap-2">
          <label className="text-sm font-medium">Reporting year:</label>
          {authUser?.role === 'admin' ? (
            <div className="flex items-center gap-2">
              <input
                type="number"
                value={yearInput || year || ''}
                onChange={e => setYearInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && handleYearChange()}
                min="2020"
                max="2030"
                placeholder={String(year || 2026)}
                className="border rounded p-2 w-24"
              />
              <button
                onClick={handleYearChange}
                disabled={!yearInput}
                className="bg-indigo-600 text-white rounded px-3 py-2 text-sm disabled:bg-slate-300"
              >
                Update
              </button>
            </div>
          ) : (
            <span className="font-medium text-slate-900">{year || 2026}</span>
          )}
        </div>

        {/* Pilot Review Export Button */}
        <button
          onClick={() => {
            const url = `/api/export/pilot-review.xlsx?year=${year || 2026}&period=${period}`;
            const link = document.createElement('a');
            link.href = url;
            link.download = `pilot_review_${year || 2026}_${period}_${new Date().toISOString().split('T')[0]}.xlsx`;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
          }}
          className="flex items-center gap-2 px-3 py-2 text-sm bg-purple-600 text-white rounded hover:bg-purple-700 transition-colors"
          title="Download combined review report (all data)"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <span>Main Review Export</span>
        </button>

        <button onClick={async()=>{try{await request('/api/logout',{method:'POST'});setAuthenticated(false);}catch(e){setError(String(e));}}} className="text-sm text-indigo-600 underline ml-auto">Sign out</button>
      </div>

      {yearChangeError && (
        <p className="text-sm text-rose-600 bg-rose-50 border border-rose-200 rounded p-2 print:hidden">{yearChangeError}</p>
      )}

      {/* Tab Navigation */}
      <div className="flex gap-2 border-b border-slate-200 print:hidden">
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
        <button
          onClick={() => setActiveTab('targets')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition ${
            activeTab === 'targets'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900'
          }`}
        >
          Targets
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'clinical' && <ClinicalReport period={period} year={year} />}
      {activeTab === 'logistics' && <LogisticsReport />}
      {activeTab === 'crosschecks' && <CrossChecksReport year={year} />}
      {activeTab === 'soh' && <SohReport />}
      {activeTab === 'targets' && <TargetsView period={period} year={year} />}
    </>}
  </main>;
}

createRoot(document.getElementById('root')!).render(<App/>);
