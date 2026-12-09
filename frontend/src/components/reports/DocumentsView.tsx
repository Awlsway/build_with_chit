import React, {useState, useEffect} from 'react';
import {DocumentUpload} from './DocumentUpload';

interface Document {
  id: string;
  filename: string;
  category: string;
  description: string | null;
  uploader: string;
  upload_date: string;
  file_size: number;
  mime_type: string;
  tags: string[];
}

interface DocumentsViewProps {
  request: (path: string, init?: RequestInit) => Promise<any>;
}

export function DocumentsView({request}: DocumentsViewProps) {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [total, setTotal] = useState(0);

  // Filters
  const [category, setCategory] = useState<string>('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [uploader, setUploader] = useState('');
  const [sortBy, setSortBy] = useState('upload_date');
  const [sortOrder, setSortOrder] = useState('desc');

  // Search
  const [searchQuery, setSearchQuery] = useState('');
  const [searchMode, setSearchMode] = useState(false);

  // Pagination
  const [page, setPage] = useState(0);
  const limit = 20;

  // Preview modal
  const [previewDoc, setPreviewDoc] = useState<Document | null>(null);

  // Upload modal
  const [showUpload, setShowUpload] = useState(false);

  // Load documents
  useEffect(() => {
    loadDocuments();
  }, [category, dateFrom, dateTo, uploader, sortBy, sortOrder, page]);

  async function loadDocuments() {
    try {
      setLoading(true);
      setError('');

      const params = new URLSearchParams();
      if (category) params.append('category', category);
      if (dateFrom) params.append('date_from', dateFrom);
      if (dateTo) params.append('date_to', dateTo);
      if (uploader) params.append('uploader', uploader);
      params.append('sort_by', sortBy);
      params.append('sort_order', sortOrder);
      params.append('limit', String(limit));
      params.append('offset', String(page * limit));

      const result = await request(`/api/documents?${params}`);
      setDocuments(result.documents);
      setTotal(result.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load documents');
      setDocuments([]);
    } finally {
      setLoading(false);
    }
  }

  async function handleSearch() {
    if (!searchQuery.trim()) {
      setSearchMode(false);
      loadDocuments();
      return;
    }

    try {
      setLoading(true);
      setError('');
      setSearchMode(true);

      const params = new URLSearchParams();
      params.append('q', searchQuery);
      params.append('limit', String(limit));
      params.append('offset', String(page * limit));

      const result = await request(`/api/documents/search?${params}`);
      setDocuments(result.documents);
      setTotal(result.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Search failed');
      setDocuments([]);
    } finally {
      setLoading(false);
    }
  }

  function clearFilters() {
    setCategory('');
    setDateFrom('');
    setDateTo('');
    setUploader('');
    setSearchQuery('');
    setSearchMode(false);
    setPage(0);
  }

  function formatFileSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  function formatDate(isoDate: string): string {
    const date = new Date(isoDate);
    return date.toLocaleDateString('en-US', {year: 'numeric', month: 'short', day: 'numeric'});
  }

  function handleDownload(doc: Document) {
    const link = document.createElement('a');
    link.href = `/api/documents/${doc.id}/download`;
    link.download = doc.filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  function canPreview(mimeType: string): boolean {
    return ['application/pdf', 'image/png', 'image/jpeg'].includes(mimeType);
  }

  function handleUploadComplete() {
    setShowUpload(false);
    setPage(0);
    loadDocuments();
  }

  const totalPages = Math.ceil(total / limit);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <h2 className="text-xl font-bold text-slate-900">Documents</h2>
        <div className="flex items-center gap-3">
          <div className="text-sm text-slate-500">
            {searchMode ? `${total} search results` : `${total} total documents`}
          </div>
          <button
            onClick={() => setShowUpload(true)}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px] flex items-center gap-2"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <span className="hidden sm:inline">Upload</span>
          </button>
        </div>
      </div>

      {/* Search Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex gap-2">
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSearch()}
            placeholder="Search by filename, description, or tags..."
            className="flex-1 border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
          />
          <button
            onClick={handleSearch}
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px]"
          >
            Search
          </button>
          {searchMode && (
            <button
              onClick={() => {setSearchQuery(''); setSearchMode(false); setPage(0); loadDocuments();}}
              className="px-4 py-2 bg-slate-200 text-slate-700 rounded-lg hover:bg-slate-300 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:ring-offset-2 transition-colors min-h-[44px]"
            >
              Clear
            </button>
          )}
        </div>
      </div>

      {/* Filters (collapsed in search mode) */}
      {!searchMode && (
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <label className="block">
              <span className="text-sm font-medium text-slate-700 mb-1 block">Category</span>
              <select
                value={category}
                onChange={e => {setCategory(e.target.value); setPage(0);}}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
              >
                <option value="">All categories</option>
                <option value="reports">Reports</option>
                <option value="policies">Policies</option>
                <option value="forms">Forms</option>
                <option value="other">Other</option>
              </select>
            </label>

            <label className="block">
              <span className="text-sm font-medium text-slate-700 mb-1 block">Date from</span>
              <input
                type="date"
                value={dateFrom}
                onChange={e => {setDateFrom(e.target.value); setPage(0);}}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
              />
            </label>

            <label className="block">
              <span className="text-sm font-medium text-slate-700 mb-1 block">Date to</span>
              <input
                type="date"
                value={dateTo}
                onChange={e => {setDateTo(e.target.value); setPage(0);}}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
              />
            </label>

            <label className="block">
              <span className="text-sm font-medium text-slate-700 mb-1 block">Sort by</span>
              <select
                value={sortBy}
                onChange={e => {setSortBy(e.target.value); setPage(0);}}
                className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent min-h-[44px]"
              >
                <option value="upload_date">Upload date</option>
                <option value="filename">Filename</option>
                <option value="category">Category</option>
                <option value="file_size">File size</option>
              </select>
            </label>
          </div>

          <div className="flex gap-2 mt-3">
            <button
              onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
              className="text-sm text-indigo-600 hover:text-indigo-800 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded px-2 py-1"
            >
              {sortOrder === 'asc' ? '↑ Ascending' : '↓ Descending'}
            </button>
            {(category || dateFrom || dateTo || uploader) && (
              <button
                onClick={clearFilters}
                className="text-sm text-slate-600 hover:text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-slate-500 rounded px-2 py-1"
              >
                Clear filters
              </button>
            )}
          </div>
        </div>
      )}

      {/* Loading State */}
      {loading && (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600 mx-auto"></div>
          <p className="mt-2 text-slate-600">Loading documents...</p>
        </div>
      )}

      {/* Error State */}
      {error && !loading && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4">
          <p className="text-rose-700">{error}</p>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && documents.length === 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
          <svg className="w-12 h-12 text-slate-400 mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <h3 className="text-lg font-medium text-slate-900 mb-1">No documents found</h3>
          <p className="text-slate-600">
            {searchMode ? 'Try a different search query' : 'No documents have been uploaded yet'}
          </p>
        </div>
      )}

      {/* Documents List - Desktop Table */}
      {!loading && !error && documents.length > 0 && (
        <>
          <div className="hidden md:block bg-white border border-slate-200 rounded-xl overflow-hidden">
            <table className="w-full">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Filename</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Category</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Size</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Uploaded</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {documents.map(doc => (
                  <tr key={doc.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="text-sm font-medium text-slate-900">{doc.filename}</div>
                      {doc.description && (
                        <div className="text-xs text-slate-500 mt-0.5">{doc.description}</div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 capitalize">
                        {doc.category}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">{formatFileSize(doc.file_size)}</td>
                    <td className="px-4 py-3">
                      <div className="text-sm text-slate-900">{formatDate(doc.upload_date)}</div>
                      <div className="text-xs text-slate-500">by {doc.uploader}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        {canPreview(doc.mime_type) && (
                          <button
                            onClick={() => setPreviewDoc(doc)}
                            className="text-sm text-indigo-600 hover:text-indigo-800 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded px-2 py-1"
                          >
                            Preview
                          </button>
                        )}
                        <button
                          onClick={() => handleDownload(doc)}
                          className="text-sm text-indigo-600 hover:text-indigo-800 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded px-2 py-1"
                        >
                          Download
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Documents List - Mobile Cards */}
          <div className="md:hidden space-y-3">
            {documents.map(doc => (
              <div key={doc.id} className="bg-white border border-slate-200 rounded-xl p-4">
                <div className="flex items-start justify-between mb-2">
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-slate-900 truncate">{doc.filename}</h3>
                    {doc.description && (
                      <p className="text-xs text-slate-500 mt-1">{doc.description}</p>
                    )}
                  </div>
                  <span className="ml-2 inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 capitalize shrink-0">
                    {doc.category}
                  </span>
                </div>
                <div className="flex items-center gap-4 text-xs text-slate-600 mb-3">
                  <span>{formatFileSize(doc.file_size)}</span>
                  <span>•</span>
                  <span>{formatDate(doc.upload_date)}</span>
                  <span>•</span>
                  <span>{doc.uploader}</span>
                </div>
                <div className="flex gap-2">
                  {canPreview(doc.mime_type) && (
                    <button
                      onClick={() => setPreviewDoc(doc)}
                      className="flex-1 px-3 py-2 text-sm font-medium text-indigo-600 bg-indigo-50 rounded-lg hover:bg-indigo-100 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-colors min-h-[44px]"
                    >
                      Preview
                    </button>
                  )}
                  <button
                    onClick={() => handleDownload(doc)}
                    className="flex-1 px-3 py-2 text-sm font-medium text-indigo-600 bg-indigo-50 rounded-lg hover:bg-indigo-100 focus:outline-none focus:ring-2 focus:ring-indigo-500 transition-colors min-h-[44px]"
                  >
                    Download
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between bg-white border border-slate-200 rounded-xl p-4">
              <div className="text-sm text-slate-600">
                Page {page + 1} of {totalPages}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setPage(Math.max(0, page - 1))}
                  disabled={page === 0}
                  className="px-3 py-1 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-indigo-500 min-h-[44px]"
                >
                  Previous
                </button>
                <button
                  onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
                  disabled={page >= totalPages - 1}
                  className="px-3 py-1 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-indigo-500 min-h-[44px]"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </>
      )}

      {/* Upload Modal */}
      {showUpload && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black bg-opacity-50" onClick={() => setShowUpload(false)}>
          <div onClick={e => e.stopPropagation()}>
            <DocumentUpload
              request={request}
              onUploadComplete={handleUploadComplete}
              onCancel={() => setShowUpload(false)}
            />
          </div>
        </div>
      )}

      {/* Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black bg-opacity-50" onClick={() => setPreviewDoc(null)}>
          <div className="bg-white rounded-xl max-w-4xl w-full max-h-[90vh] flex flex-col" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4 border-b border-slate-200">
              <h3 className="text-lg font-medium text-slate-900 truncate pr-4">{previewDoc.filename}</h3>
              <button
                onClick={() => setPreviewDoc(null)}
                className="text-slate-400 hover:text-slate-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded p-1"
                aria-label="Close preview"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="flex-1 overflow-auto p-4">
              {previewDoc.mime_type === 'application/pdf' ? (
                <iframe
                  src={`/api/documents/${previewDoc.id}/download`}
                  className="w-full h-full min-h-[600px] border-0"
                  title={previewDoc.filename}
                />
              ) : (
                <img
                  src={`/api/documents/${previewDoc.id}/download`}
                  alt={previewDoc.filename}
                  className="max-w-full h-auto mx-auto"
                />
              )}
            </div>
            <div className="p-4 border-t border-slate-200">
              <button
                onClick={() => handleDownload(previewDoc)}
                className="w-full px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 transition-colors min-h-[44px]"
              >
                Download
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
