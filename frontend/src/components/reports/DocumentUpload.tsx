import React, {useState, useRef, DragEvent, ChangeEvent} from 'react';

interface DocumentUploadProps {
  request: (path: string, init?: RequestInit) => Promise<any>;
  onUploadComplete: () => void;
  onCancel: () => void;
}

interface UploadState {
  file: File | null;
  uploading: boolean;
  progress: number;
  error: string;
  success: boolean;
}

const ALLOWED_TYPES = [
  'application/pdf',
  'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'application/vnd.ms-excel',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'image/png',
  'image/jpeg',
];

const ALLOWED_EXTENSIONS = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.png', '.jpg', '.jpeg'];
const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50 MB

export function DocumentUpload({request, onUploadComplete, onCancel}: DocumentUploadProps) {
  const [state, setState] = useState<UploadState>({
    file: null,
    uploading: false,
    progress: 0,
    error: '',
    success: false,
  });

  const [category, setCategory] = useState('reports');
  const [description, setDescription] = useState('');
  const [tags, setTags] = useState('');
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  function validateFile(file: File): string | null {
    // Check file type
    if (!ALLOWED_TYPES.includes(file.type)) {
      const ext = `.${file.name.split('.').pop()?.toLowerCase()}`;
      if (!ALLOWED_EXTENSIONS.includes(ext)) {
        return `File type not allowed. Allowed types: ${ALLOWED_EXTENSIONS.join(', ')}`;
      }
    }

    // Check file size
    if (file.size > MAX_FILE_SIZE) {
      const maxMB = MAX_FILE_SIZE / (1024 * 1024);
      return `File size exceeds maximum allowed size of ${maxMB}MB`;
    }

    return null;
  }

  function handleFileSelect(file: File) {
    const error = validateFile(file);
    if (error) {
      setState(prev => ({...prev, file: null, error, success: false}));
      return;
    }

    setState(prev => ({...prev, file, error: '', success: false}));
  }

  function handleDragOver(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);

    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
      handleFileSelect(files[0]);
    }
  }

  function handleFileInputChange(e: ChangeEvent<HTMLInputElement>) {
    const files = e.target.files;
    if (files && files.length > 0) {
      handleFileSelect(files[0]);
    }
  }

  function handleBrowseClick() {
    fileInputRef.current?.click();
  }

  function formatFileSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  async function handleUpload() {
    if (!state.file) {
      setState(prev => ({...prev, error: 'Please select a file'}));
      return;
    }

    if (!category) {
      setState(prev => ({...prev, error: 'Please select a category'}));
      return;
    }

    setState(prev => ({...prev, uploading: true, progress: 0, error: '', success: false}));

    try {
      // Create FormData
      const formData = new FormData();
      formData.append('file', state.file);
      formData.append('category', category);
      if (description.trim()) {
        formData.append('description', description.trim());
      }
      if (tags.trim()) {
        formData.append('tags', tags.trim());
      }

      // Upload with XMLHttpRequest for progress tracking
      await new Promise<void>((resolve, reject) => {
        const xhr = new XMLHttpRequest();

        xhr.upload.addEventListener('progress', (e) => {
          if (e.lengthComputable) {
            const percentComplete = Math.round((e.loaded / e.total) * 100);
            setState(prev => ({...prev, progress: percentComplete}));
          }
        });

        xhr.addEventListener('load', () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            resolve();
          } else {
            try {
              const errorData = JSON.parse(xhr.responseText);
              reject(new Error(errorData.detail || 'Upload failed'));
            } catch {
              reject(new Error(`Upload failed with status ${xhr.status}`));
            }
          }
        });

        xhr.addEventListener('error', () => {
          reject(new Error('Network error during upload'));
        });

        xhr.addEventListener('abort', () => {
          reject(new Error('Upload cancelled'));
        });

        xhr.open('POST', '/api/documents/upload');

        // Get auth cookie from document.cookie
        const cookies = document.cookie.split(';').map(c => c.trim());
        const sessionCookie = cookies.find(c => c.startsWith('session='));
        if (sessionCookie) {
          xhr.setRequestHeader('Cookie', sessionCookie);
        }

        xhr.send(formData);
      });

      setState(prev => ({...prev, uploading: false, progress: 100, success: true}));

      // Wait a moment to show success state, then callback
      setTimeout(() => {
        onUploadComplete();
      }, 1000);

    } catch (error) {
      setState(prev => ({
        ...prev,
        uploading: false,
        progress: 0,
        error: error instanceof Error ? error.message : 'Upload failed',
        success: false,
      }));
    }
  }

  function handleRemoveFile() {
    setState(prev => ({...prev, file: null, error: '', success: false}));
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  }

  return (
    <div className="bg-white rounded-xl max-w-2xl w-full max-h-[90vh] overflow-auto">
      {/* Header */}
      <div className="flex items-center justify-between p-4 sm:p-6 border-b border-slate-200">
        <h3 className="text-lg sm:text-xl font-bold text-slate-900">Upload Document</h3>
        <button
          onClick={onCancel}
          disabled={state.uploading}
          className="text-slate-400 hover:text-slate-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded p-1 disabled:opacity-50"
          aria-label="Close"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* Content */}
      <div className="p-4 sm:p-6 space-y-4">
        {/* File Drop Zone */}
        {!state.file && (
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`
              border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer
              ${isDragging ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 hover:border-indigo-400'}
            `}
            onClick={handleBrowseClick}
          >
            <input
              ref={fileInputRef}
              type="file"
              onChange={handleFileInputChange}
              accept={ALLOWED_EXTENSIONS.join(',')}
              className="hidden"
            />
            <svg className="w-12 h-12 text-slate-400 mx-auto mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <p className="text-sm font-medium text-slate-900 mb-1">
              Drop file here or click to browse
            </p>
            <p className="text-xs text-slate-500">
              PDF, DOC, DOCX, XLS, XLSX, PNG, JPG (max 50MB)
            </p>
          </div>
        )}

        {/* Selected File */}
        {state.file && (
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
            <div className="flex items-start gap-3">
              <svg className="w-8 h-8 text-indigo-600 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-slate-900 truncate">{state.file.name}</p>
                <p className="text-xs text-slate-500 mt-0.5">{formatFileSize(state.file.size)}</p>
              </div>
              {!state.uploading && (
                <button
                  onClick={handleRemoveFile}
                  className="text-slate-400 hover:text-slate-600 focus:outline-none focus:ring-2 focus:ring-indigo-500 rounded p-1 shrink-0"
                  aria-label="Remove file"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              )}
            </div>
          </div>
        )}

        {/* Metadata Form */}
        <div className="space-y-4">
          <label className="block">
            <span className="text-sm font-medium text-slate-700 mb-1 block">
              Category <span className="text-rose-500">*</span>
            </span>
            <select
              value={category}
              onChange={e => setCategory(e.target.value)}
              disabled={state.uploading}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent disabled:bg-slate-100 disabled:cursor-not-allowed min-h-[44px]"
            >
              <option value="reports">Reports</option>
              <option value="policies">Policies</option>
              <option value="forms">Forms</option>
              <option value="other">Other</option>
            </select>
          </label>

          <label className="block">
            <span className="text-sm font-medium text-slate-700 mb-1 block">Description</span>
            <textarea
              value={description}
              onChange={e => setDescription(e.target.value)}
              disabled={state.uploading}
              rows={3}
              placeholder="Optional description of the document..."
              className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent disabled:bg-slate-100 disabled:cursor-not-allowed resize-none"
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium text-slate-700 mb-1 block">Tags</span>
            <input
              type="text"
              value={tags}
              onChange={e => setTags(e.target.value)}
              disabled={state.uploading}
              placeholder="Comma-separated tags (e.g., quarterly, 2024, health)"
              className="w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent disabled:bg-slate-100 disabled:cursor-not-allowed min-h-[44px]"
            />
          </label>
        </div>

        {/* Progress Bar */}
        {state.uploading && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-700 font-medium">Uploading...</span>
              <span className="text-slate-600">{state.progress}%</span>
            </div>
            <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
              <div
                className="bg-indigo-600 h-full transition-all duration-300 ease-out"
                style={{width: `${state.progress}%`}}
              />
            </div>
          </div>
        )}

        {/* Success Message */}
        {state.success && (
          <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 flex items-center gap-2">
            <svg className="w-5 h-5 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            <span className="text-sm text-emerald-700 font-medium">Document uploaded successfully!</span>
          </div>
        )}

        {/* Error Message */}
        {state.error && (
          <div className="bg-rose-50 border border-rose-200 rounded-lg p-3">
            <p className="text-sm text-rose-700">{state.error}</p>
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 sm:p-6 border-t border-slate-200 flex gap-3">
        <button
          onClick={onCancel}
          disabled={state.uploading}
          className="flex-1 px-4 py-2 bg-white border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50 focus:outline-none focus:ring-2 focus:ring-slate-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors min-h-[44px]"
        >
          Cancel
        </button>
        <button
          onClick={handleUpload}
          disabled={!state.file || state.uploading || state.success}
          className="flex-1 px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors min-h-[44px]"
        >
          {state.uploading ? 'Uploading...' : 'Upload'}
        </button>
      </div>
    </div>
  );
}
