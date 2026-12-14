import React, {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
import './styles/print.css';
import {useReportingYear} from './hooks/useReportingYear';
import {SourceStatusCard} from './components/ui/SourceStatusCard';
import {CutoffDateBanner} from './components/ui/CutoffDateBanner';
import {ErrorBoundary} from './components/ui/ErrorBoundary';
import {ClinicalReport} from './components/reports/ClinicalReport';
import {LogisticsReport} from './components/reports/LogisticsReport';
import {CrossChecksReport} from './components/reports/CrossChecksReport';
import {SohReport} from './components/reports/SohReport';
import {TargetsView} from './components/reports/TargetsView';
import {ClientsReport} from './components/reports/ClientsReport';
import {DocumentsView} from './components/reports/DocumentsView';
import {Supervision} from './components/supervision/Supervision';
import {OutreachReports} from './components/outreach/OutreachReports';
import {getApiUrl} from './config/api';

// Main App with Authentication and Tabs
function App() {
  const [user,setUser]=useState('');
  const [password,setPassword]=useState('');
  const [authenticated,setAuthenticated]=useState(false);
  const [authUser, setAuthUser]=useState<any>(null);
  const [period,setPeriod]=useState('annual');
  const [activeTab, setActiveTab] = useState('clinical');
  const [error,setError]=useState('');
  const {year, loading: yearLoading, error: yearError, setYear} = useReportingYear(authenticated);
  const [yearInput, setYearInput]=useState('');
  const [yearChangeError, setYearChangeError]=useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  async function request(path:string,init?:RequestInit) {
    const url = path.startsWith('http') ? path : getApiUrl(path);
    const response=await fetch(url,{credentials:'include',...init});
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

  return <main className="w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 sm:py-6 space-y-4 sm:space-y-6">
    <header className="print:hidden">
      <h1 className="text-xl sm:text-2xl lg:text-3xl font-bold text-slate-900">KSC Clinical &amp; Logistics Dashboard</h1>
      <p className="text-sm sm:text-base text-slate-500">Reporting year {yearLoading ? '...' : year || '2026'}</p>
    </header>

    {!authenticated ? <form className="bg-white border border-slate-200 rounded-xl p-4 sm:p-6 space-y-4 print:hidden max-w-md mx-auto" onSubmit={async e=>{e.preventDefault();setError('');try {await request('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:user,password})});setAuthenticated(true);setPassword('');}catch(e){setError(String(e));}}}>
      <h2 className="font-bold text-lg">Sign in</h2>
      <label className="block">
        <span className="block text-sm font-medium mb-1">Username</span>
        <input className="block border border-slate-300 rounded-lg p-2 w-full focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent" autoComplete="username" value={user} onChange={e=>setUser(e.target.value)} required />
      </label>
      <label className="block">
        <span className="block text-sm font-medium mb-1">Password</span>
        <input className="block border border-slate-300 rounded-lg p-2 w-full focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent" type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} required />
      </label>
      <button className="w-full bg-indigo-600 text-white rounded-lg px-4 py-2 font-medium hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px]">Sign in</button>
      {error && <p role="alert" className="text-rose-700 text-sm">{error}</p>}
    </form> : <>
      <div className="print:hidden space-y-3">
        <SourceStatusCard />
        <CutoffDateBanner />
      </div>

      <div className="flex flex-col sm:flex-row sm:flex-wrap gap-3 sm:gap-4 items-stretch sm:items-center print:hidden">
        <label className="flex flex-col sm:flex-row sm:items-center gap-2">
          <span className="text-sm font-medium">Reporting period</span>
          <select className="border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]" value={period} onChange={e=>setPeriod(e.target.value)}>
            <option value="annual">Annual</option>
            <option value="jan-jun">January–June</option>
            <option value="jul-dec">July–December</option>
          </select>
        </label>

        {/* Reporting Year Selector */}
        <div className="flex flex-col sm:flex-row sm:items-center gap-2">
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
                className="border border-slate-300 rounded-lg p-2 w-24 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
              />
              <button
                onClick={handleYearChange}
                disabled={!yearInput}
                className="bg-indigo-600 text-white rounded-lg px-4 py-2 text-sm font-medium disabled:bg-slate-300 disabled:cursor-not-allowed hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px]"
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
          className="flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium bg-purple-600 text-white rounded-lg hover:bg-purple-700 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2 transition-colors min-h-[44px] w-full sm:w-auto"
          title="Download combined review report (all data)"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <span>Main Review Export</span>
        </button>

        <button onClick={async()=>{try{await request('/api/logout',{method:'POST'});setAuthenticated(false);}catch(e){setError(String(e));}}} className="text-sm font-medium text-indigo-600 hover:text-indigo-800 underline sm:ml-auto focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded px-2 py-1 transition-colors min-h-[44px] sm:min-h-0">Sign out</button>
      </div>

      {yearChangeError && (
        <div className="bg-rose-50 border border-rose-200 rounded-lg p-3 print:hidden">
          <p className="text-sm text-rose-600">{yearChangeError}</p>
        </div>
      )}

      {/* Tab Navigation - Desktop */}
      <div className="hidden md:flex gap-2 border-b border-slate-200 print:hidden overflow-x-auto">
        <button
          onClick={() => setActiveTab('clinical')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'clinical'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Clinical KPIs
        </button>
        <button
          onClick={() => setActiveTab('logistics')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'logistics'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Logistics
        </button>
        <button
          onClick={() => setActiveTab('crosschecks')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'crosschecks'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Cross-Checks
        </button>
        <button
          onClick={() => setActiveTab('soh')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'soh'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          SOH Report
        </button>
        <button
          onClick={() => setActiveTab('targets')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'targets'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Targets
        </button>
        <button
          onClick={() => setActiveTab('clients')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'clients'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Clients
        </button>
        <button
          onClick={() => setActiveTab('documents')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'documents'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Documents
        </button>
        <button
          onClick={() => setActiveTab('supervision')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'supervision'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Supervision
        </button>
        <button
          onClick={() => setActiveTab('outreach')}
          className={`px-4 py-2 font-medium text-sm border-b-2 transition whitespace-nowrap ${
            activeTab === 'outreach'
              ? 'border-indigo-600 text-indigo-600'
              : 'border-transparent text-slate-600 hover:text-slate-900 hover:border-slate-300'
          }`}
        >
          Outreach
        </button>
      </div>

      {/* Tab Navigation - Mobile (Hamburger Menu) */}
      <div className="md:hidden print:hidden">
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="flex items-center justify-between w-full px-4 py-3 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-colors min-h-[44px]"
          aria-expanded={mobileMenuOpen}
          aria-label="Toggle navigation menu"
        >
          <span className="font-medium text-slate-900">
            {activeTab === 'clinical' && 'Clinical KPIs'}
            {activeTab === 'logistics' && 'Logistics'}
            {activeTab === 'crosschecks' && 'Cross-Checks'}
            {activeTab === 'soh' && 'SOH Report'}
            {activeTab === 'targets' && 'Targets'}
            {activeTab === 'clients' && 'Clients'}
            {activeTab === 'documents' && 'Documents'}
            {activeTab === 'supervision' && 'Supervision'}
            {activeTab === 'outreach' && 'Outreach'}
          </span>
          <svg
            className={`w-5 h-5 text-slate-600 transition-transform ${mobileMenuOpen ? 'rotate-180' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        {mobileMenuOpen && (
          <div className="mt-2 bg-white border border-slate-200 rounded-lg shadow-lg overflow-hidden">
            <button
              onClick={() => {setActiveTab('clinical'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] ${
                activeTab === 'clinical'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Clinical KPIs
            </button>
            <button
              onClick={() => {setActiveTab('logistics'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'logistics'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Logistics
            </button>
            <button
              onClick={() => {setActiveTab('crosschecks'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'crosschecks'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Cross-Checks
            </button>
            <button
              onClick={() => {setActiveTab('soh'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'soh'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              SOH Report
            </button>
            <button
              onClick={() => {setActiveTab('targets'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'targets'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Targets
            </button>
            <button
              onClick={() => {setActiveTab('clients'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'clients'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Clients
            </button>
            <button
              onClick={() => {setActiveTab('documents'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'documents'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Documents
            </button>
            <button
              onClick={() => {setActiveTab('supervision'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'supervision'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Supervision
            </button>
            <button
              onClick={() => {setActiveTab('outreach'); setMobileMenuOpen(false);}}
              className={`w-full text-left px-4 py-3 text-sm font-medium transition min-h-[44px] border-t border-slate-100 ${
                activeTab === 'outreach'
                  ? 'bg-indigo-50 text-indigo-600'
                  : 'text-slate-700 hover:bg-slate-50'
              }`}
            >
              Outreach
            </button>
          </div>
        )}
      </div>

      {/* Tab Content - Wrapped in Error Boundary */}
      <ErrorBoundary>
        {activeTab === 'clinical' && <ClinicalReport period={period} year={year} />}
        {activeTab === 'logistics' && <LogisticsReport />}
        {activeTab === 'crosschecks' && <CrossChecksReport year={year} />}
        {activeTab === 'soh' && <SohReport />}
        {activeTab === 'targets' && <TargetsView period={period} year={year} />}
        {activeTab === 'clients' && <ClientsReport />}
        {activeTab === 'documents' && <DocumentsView request={request} />}
        {activeTab === 'supervision' && <Supervision authUser={authUser} />}
        {activeTab === 'outreach' && <OutreachReports />}
      </ErrorBoundary>
    </>}
  </main>;
}

createRoot(document.getElementById('root')!).render(<App/>);
