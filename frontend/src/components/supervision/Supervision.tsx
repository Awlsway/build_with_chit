/**
 * Supervision Module - Phase 7 WP-07H
 *
 * Main component for supervision report management.
 * Handles create, list, and edit views.
 */

import React, { useState, useEffect } from 'react';
import { Card } from '../ui/Card';
import { LoadingSpinner } from '../ui/LoadingSpinner';
import { ErrorMessage } from '../ui/ErrorMessage';
import { PrintButton } from '../ui/PrintButton';

interface SupervisionProps {
  authUser: any;
}

interface Draft {
  id: string;
  supervisor: string;
  supervisee: string;
  visit_date: string;
  facility: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface ActionItem {
  description: string;
  due_date?: string;
  status: string;
}

interface DraftDetail extends Draft {
  topics_covered: string[];
  observations?: string;
  strengths?: string;
  areas_for_improvement?: string;
  action_items: Array<{
    id: number;
    description: string;
    due_date?: string;
    status: string;
    created_at: string;
  }>;
  issued_at?: string;
}

type ViewMode = 'list' | 'create' | 'edit' | 'view';

export function Supervision({ authUser }: SupervisionProps) {
  const [viewMode, setViewMode] = useState<ViewMode>('list');
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [currentDraft, setCurrentDraft] = useState<DraftDetail | null>(null);

  // Form state
  const [supervisee, setSupervisee] = useState('');
  const [visitDate, setVisitDate] = useState('');
  const [facility, setFacility] = useState('');
  const [topicsCovered, setTopicsCovered] = useState<string[]>([]);
  const [observations, setObservations] = useState('');
  const [strengths, setStrengths] = useState('');
  const [areasForImprovement, setAreasForImprovement] = useState('');
  const [actionItems, setActionItems] = useState<ActionItem[]>([]);
  const [topicInput, setTopicInput] = useState('');

  async function request(path: string, init?: RequestInit) {
    const baseURL = 'http://localhost:8000';
    const url = path.startsWith('http') ? path : `${baseURL}${path}`;
    const response = await fetch(url, { credentials: 'include', ...init });
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.detail?.message || result.detail?.code || 'Request failed');
    }
    return result;
  }

  async function loadDrafts() {
    setLoading(true);
    setError('');
    try {
      const result = await request('/api/supervision/drafts');
      setDrafts(result.drafts || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load drafts');
    } finally {
      setLoading(false);
    }
  }

  async function loadDraft(draftId: string) {
    setLoading(true);
    setError('');
    try {
      const draft = await request(`/api/supervision/drafts/${draftId}`);
      setCurrentDraft(draft);

      // Populate form
      setSupervisee(draft.supervisee);
      setVisitDate(draft.visit_date);
      setFacility(draft.facility);
      setTopicsCovered(draft.topics_covered || []);
      setObservations(draft.observations || '');
      setStrengths(draft.strengths || '');
      setAreasForImprovement(draft.areas_for_improvement || '');
      setActionItems(draft.action_items.map((item: any) => ({
        description: item.description,
        due_date: item.due_date,
        status: item.status
      })));

      setViewMode('view');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load draft');
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate() {
    if (!supervisee || !visitDate || !facility) {
      setError('Please fill in all required fields');
      return;
    }

    setLoading(true);
    setError('');
    try {
      await request('/api/supervision/drafts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          supervisee,
          visit_date: visitDate,
          facility,
          topics_covered: topicsCovered,
          observations: observations || undefined,
          strengths: strengths || undefined,
          areas_for_improvement: areasForImprovement || undefined,
          action_items: actionItems.filter(item => item.description)
        })
      });

      // Reset form and return to list
      resetForm();
      setViewMode('list');
      await loadDrafts();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to create draft');
    } finally {
      setLoading(false);
    }
  }

  async function handleUpdate() {
    if (!currentDraft) return;

    setLoading(true);
    setError('');
    try {
      await request(`/api/supervision/drafts/${currentDraft.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          supervisee,
          visit_date: visitDate,
          facility,
          topics_covered: topicsCovered,
          observations: observations || undefined,
          strengths: strengths || undefined,
          areas_for_improvement: areasForImprovement || undefined,
          action_items: actionItems.filter(item => item.description)
        })
      });

      resetForm();
      setViewMode('list');
      await loadDrafts();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to update draft');
    } finally {
      setLoading(false);
    }
  }

  function resetForm() {
    setSupervisee('');
    setVisitDate('');
    setFacility('');
    setTopicsCovered([]);
    setObservations('');
    setStrengths('');
    setAreasForImprovement('');
    setActionItems([]);
    setTopicInput('');
    setCurrentDraft(null);
  }

  function addTopic() {
    if (topicInput.trim()) {
      setTopicsCovered([...topicsCovered, topicInput.trim()]);
      setTopicInput('');
    }
  }

  function removeTopic(index: number) {
    setTopicsCovered(topicsCovered.filter((_, i) => i !== index));
  }

  function addActionItem() {
    setActionItems([...actionItems, { description: '', status: 'pending' }]);
  }

  function updateActionItem(index: number, field: keyof ActionItem, value: string) {
    const updated = [...actionItems];
    updated[index] = { ...updated[index], [field]: value };
    setActionItems(updated);
  }

  function removeActionItem(index: number) {
    setActionItems(actionItems.filter((_, i) => i !== index));
  }

  useEffect(() => {
    if (viewMode === 'list') {
      loadDrafts();
    }
  }, [viewMode]);

  // List View
  if (viewMode === 'list') {
    return (
      <div className="space-y-4">
        <Card>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Supervision Reports</h2>
              <p className="text-sm text-slate-600 mt-1">Create and manage supervision visit reports</p>
            </div>
            <button
              onClick={() => setViewMode('create')}
              className="flex items-center justify-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              <span>New Report</span>
            </button>
          </div>
        </Card>

        {error && <ErrorMessage message={error} />}

        {loading ? (
          <LoadingSpinner />
        ) : drafts.length === 0 ? (
          <Card>
            <div className="text-center py-8 text-slate-500">
              <p>No supervision reports yet.</p>
              <button
                onClick={() => setViewMode('create')}
                className="mt-4 text-indigo-600 hover:text-indigo-800 font-medium underline"
              >
                Create your first report
              </button>
            </div>
          </Card>
        ) : (
          <div className="space-y-3">
            {drafts.map(draft => (
              <Card key={draft.id} className="hover:shadow-md transition-shadow cursor-pointer"
                    onClick={() => loadDraft(draft.id)}>
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="font-semibold text-slate-900">{draft.supervisee}</h3>
                      <span className={`text-xs px-2 py-1 rounded-full ${
                        draft.status === 'draft'
                          ? 'bg-yellow-100 text-yellow-800'
                          : 'bg-green-100 text-green-800'
                      }`}>
                        {draft.status}
                      </span>
                    </div>
                    <p className="text-sm text-slate-600">{draft.facility}</p>
                    <p className="text-sm text-slate-500 mt-1">
                      Visit: {new Date(draft.visit_date).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="text-sm text-slate-500 sm:text-right">
                    <p>By {draft.supervisor}</p>
                    <p className="mt-1">Updated {new Date(draft.updated_at).toLocaleDateString()}</p>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    );
  }

  // View Mode - Read-only display with export and print
  if (viewMode === 'view' && currentDraft) {
    const canEdit = currentDraft.supervisor === authUser.username && currentDraft.status === 'draft';

    const handleExport = async () => {
      try {
        const response = await fetch(`http://localhost:8000/api/supervision/drafts/${currentDraft.id}/export.xlsx`, {
          credentials: 'include'
        });

        if (!response.ok) {
          throw new Error('Export failed');
        }

        // Extract filename from Content-Disposition header or use default
        const disposition = response.headers.get('Content-Disposition');
        let filename = 'supervision_report.xlsx';
        if (disposition) {
          const filenameMatch = disposition.match(/filename="?(.+)"?/i);
          if (filenameMatch) {
            filename = filenameMatch[1];
          }
        }

        // Download file
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
      } catch (e) {
        setError('Failed to export report: ' + (e instanceof Error ? e.message : 'Unknown error'));
      }
    };

    return (
      <div className="space-y-4">
        {/* Action Bar - Hidden in print */}
        <Card className="print:hidden">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold text-slate-900">Supervision Report</h2>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={handleExport}
                className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition min-h-[44px]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <span>Export Excel</span>
              </button>
              <PrintButton />
              {canEdit && (
                <button
                  onClick={() => setViewMode('edit')}
                  className="flex items-center gap-2 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition min-h-[44px]"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  <span>Edit</span>
                </button>
              )}
              <button
                onClick={() => {
                  resetForm();
                  setViewMode('list');
                }}
                className="flex items-center gap-2 px-4 py-2 border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50 transition min-h-[44px]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" />
                </svg>
                <span>Back to List</span>
              </button>
            </div>
          </div>
        </Card>

        {error && <ErrorMessage message={error} />}

        {/* Report Content - Print-friendly */}
        <Card className="print:shadow-none print:break-inside-avoid">
          {/* Header Section */}
          <div className="mb-6 print:break-inside-avoid">
            <h1 className="text-2xl font-bold text-slate-900 mb-2 print:text-3xl">SUPERVISION REPORT</h1>
            <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
              currentDraft.status === 'draft'
                ? 'bg-yellow-100 text-yellow-800'
                : 'bg-green-100 text-green-800'
            }`}>
              {currentDraft.status.toUpperCase()}
            </span>
          </div>

          {/* Visit Details Section */}
          <div className="mb-6 print:break-inside-avoid">
            <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">VISIT DETAILS</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1">Supervisor</label>
                <p className="text-slate-900">{currentDraft.supervisor}</p>
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1">Supervisee</label>
                <p className="text-slate-900">{currentDraft.supervisee}</p>
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1">Visit Date</label>
                <p className="text-slate-900">{new Date(currentDraft.visit_date).toLocaleDateString('en-US', {
                  weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
                })}</p>
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-700 mb-1">Facility</label>
                <p className="text-slate-900">{currentDraft.facility}</p>
              </div>
            </div>
          </div>

          {/* Topics Covered Section */}
          {currentDraft.topics_covered && currentDraft.topics_covered.length > 0 && (
            <div className="mb-6 print:break-inside-avoid">
              <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">TOPICS COVERED</h2>
              <ul className="list-decimal list-inside space-y-2">
                {currentDraft.topics_covered.map((topic, idx) => (
                  <li key={idx} className="text-slate-900">{topic}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Observations Section */}
          {currentDraft.observations && (
            <div className="mb-6 print:break-inside-avoid">
              <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">OBSERVATIONS</h2>
              <p className="text-slate-900 whitespace-pre-wrap">{currentDraft.observations}</p>
            </div>
          )}

          {/* Strengths Section */}
          {currentDraft.strengths && (
            <div className="mb-6 print:break-inside-avoid">
              <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">STRENGTHS</h2>
              <p className="text-slate-900 whitespace-pre-wrap">{currentDraft.strengths}</p>
            </div>
          )}

          {/* Areas for Improvement Section */}
          {currentDraft.areas_for_improvement && (
            <div className="mb-6 print:break-inside-avoid">
              <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">AREAS FOR IMPROVEMENT</h2>
              <p className="text-slate-900 whitespace-pre-wrap">{currentDraft.areas_for_improvement}</p>
            </div>
          )}

          {/* Action Items Section */}
          {currentDraft.action_items && currentDraft.action_items.length > 0 && (
            <div className="mb-6 print:break-inside-avoid">
              <h2 className="text-lg font-bold text-slate-900 mb-3 pb-2 border-b-2 border-slate-200">ACTION ITEMS</h2>
              <div className="overflow-x-auto">
                <table className="min-w-full border border-slate-300">
                  <thead>
                    <tr className="bg-slate-100">
                      <th className="border border-slate-300 px-4 py-2 text-left font-semibold">#</th>
                      <th className="border border-slate-300 px-4 py-2 text-left font-semibold">Description</th>
                      <th className="border border-slate-300 px-4 py-2 text-left font-semibold">Due Date</th>
                      <th className="border border-slate-300 px-4 py-2 text-left font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {currentDraft.action_items.map((item, idx) => (
                      <tr key={item.id} className="hover:bg-slate-50 print:hover:bg-transparent">
                        <td className="border border-slate-300 px-4 py-2">{idx + 1}</td>
                        <td className="border border-slate-300 px-4 py-2">{item.description}</td>
                        <td className="border border-slate-300 px-4 py-2">
                          {item.due_date ? new Date(item.due_date).toLocaleDateString() : '—'}
                        </td>
                        <td className="border border-slate-300 px-4 py-2">
                          <span className={`inline-block px-2 py-1 rounded text-xs font-medium ${
                            item.status === 'completed' ? 'bg-green-100 text-green-800' :
                            item.status === 'cancelled' ? 'bg-red-100 text-red-800' :
                            'bg-yellow-100 text-yellow-800'
                          }`}>
                            {item.status.toUpperCase()}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Report Metadata Section */}
          <div className="mt-8 pt-6 border-t-2 border-slate-200 text-sm text-slate-600 print:break-inside-avoid">
            <h3 className="font-semibold text-slate-700 mb-2">Report Metadata</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              <p><span className="font-medium">Report ID:</span> {currentDraft.id}</p>
              <p><span className="font-medium">Created:</span> {new Date(currentDraft.created_at).toLocaleString()}</p>
              <p><span className="font-medium">Last Updated:</span> {new Date(currentDraft.updated_at).toLocaleString()}</p>
              {currentDraft.issued_at && (
                <p><span className="font-medium">Issued:</span> {new Date(currentDraft.issued_at).toLocaleString()}</p>
              )}
            </div>
          </div>
        </Card>
      </div>
    );
  }

  // Create/Edit Form
  return (
    <div className="space-y-4">
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-slate-900">
            {viewMode === 'create' ? 'New Supervision Report' : 'Edit Supervision Report'}
          </h2>
          <button
            onClick={() => {
              resetForm();
              setViewMode('list');
            }}
            className="text-slate-600 hover:text-slate-900 focus:outline-none"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {error && <ErrorMessage message={error} />}

        <form className="space-y-6" onSubmit={(e) => {
          e.preventDefault();
          viewMode === 'create' ? handleCreate() : handleUpdate();
        }}>
          {/* Supervisee */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Supervisee <span className="text-rose-600">*</span></span>
            <input
              type="text"
              value={supervisee}
              onChange={(e) => setSupervisee(e.target.value)}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              required
              placeholder="Username of supervisee"
            />
          </label>

          {/* Visit Date */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Visit Date <span className="text-rose-600">*</span></span>
            <input
              type="date"
              value={visitDate}
              onChange={(e) => setVisitDate(e.target.value)}
              max={new Date().toISOString().split('T')[0]}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              required
            />
          </label>

          {/* Facility */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Facility <span className="text-rose-600">*</span></span>
            <input
              type="text"
              value={facility}
              onChange={(e) => setFacility(e.target.value)}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              required
              placeholder="Facility name"
            />
          </label>

          {/* Topics Covered */}
          <div className="block">
            <span className="block text-sm font-medium mb-1">Topics Covered</span>
            <div className="flex gap-2 mb-2">
              <input
                type="text"
                value={topicInput}
                onChange={(e) => setTopicInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTopic())}
                className="flex-1 border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                placeholder="Add topic"
              />
              <button
                type="button"
                onClick={addTopic}
                className="px-4 py-2 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 transition-colors"
              >
                Add
              </button>
            </div>
            {topicsCovered.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {topicsCovered.map((topic, idx) => (
                  <span key={idx} className="inline-flex items-center gap-1 px-3 py-1 bg-indigo-100 text-indigo-800 rounded-full text-sm">
                    {topic}
                    <button
                      type="button"
                      onClick={() => removeTopic(idx)}
                      className="hover:text-indigo-900"
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Observations */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Observations</span>
            <textarea
              value={observations}
              onChange={(e) => setObservations(e.target.value)}
              rows={3}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              placeholder="General observations during visit"
            />
          </label>

          {/* Strengths */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Strengths</span>
            <textarea
              value={strengths}
              onChange={(e) => setStrengths(e.target.value)}
              rows={3}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              placeholder="Identified strengths"
            />
          </label>

          {/* Areas for Improvement */}
          <label className="block">
            <span className="block text-sm font-medium mb-1">Areas for Improvement</span>
            <textarea
              value={areasForImprovement}
              onChange={(e) => setAreasForImprovement(e.target.value)}
              rows={3}
              className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              placeholder="Areas needing improvement"
            />
          </label>

          {/* Action Items */}
          <div className="block">
            <div className="flex items-center justify-between mb-2">
              <span className="block text-sm font-medium">Action Items</span>
              <button
                type="button"
                onClick={addActionItem}
                className="text-sm text-indigo-600 hover:text-indigo-800 font-medium"
              >
                + Add Action Item
              </button>
            </div>
            {actionItems.map((item, idx) => (
              <div key={idx} className="p-3 border border-slate-200 rounded-lg mb-2 space-y-2">
                <div className="flex items-start gap-2">
                  <input
                    type="text"
                    value={item.description}
                    onChange={(e) => updateActionItem(idx, 'description', e.target.value)}
                    className="flex-1 border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                    placeholder="Action item description"
                  />
                  <button
                    type="button"
                    onClick={() => removeActionItem(idx)}
                    className="text-rose-600 hover:text-rose-800"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
                <input
                  type="date"
                  value={item.due_date || ''}
                  onChange={(e) => updateActionItem(idx, 'due_date', e.target.value)}
                  className="block w-full border border-slate-300 rounded-lg p-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                  placeholder="Due date (optional)"
                />
              </div>
            ))}
          </div>

          {/* Submit Button */}
          <div className="flex gap-3">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 bg-indigo-600 text-white rounded-lg px-4 py-2 font-medium hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed min-h-[44px]"
            >
              {loading ? 'Saving...' : (viewMode === 'create' ? 'Create Report' : 'Update Report')}
            </button>
            <button
              type="button"
              onClick={() => {
                resetForm();
                setViewMode('list');
              }}
              className="px-6 py-2 border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:ring-offset-2 transition-colors min-h-[44px]"
            >
              Cancel
            </button>
          </div>
        </form>
      </Card>
    </div>
  );
}
