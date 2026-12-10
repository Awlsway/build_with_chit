/**
 * Backups Dialog Component
 *
 * Displays backup list, status, and management controls for admin users.
 * Features:
 * - Current backup job progress
 * - List of all backups with retention status
 * - Manual backup trigger
 * - Next scheduled time
 * - Delete individual backups
 */

import React, { useState, useEffect } from 'react';
import {
  BackupMetadata,
  BackupStatusResponse,
  BackupListResponse,
  triggerBackup,
  getBackupStatus,
  listBackups,
  deleteBackup,
  formatFileSize,
  formatBackupDate,
  getRetentionBucketLabel,
  getRetentionBucketColor
} from '../../api/backup';

interface BackupsDialogProps {
  isOpen: boolean;
  onClose: () => void;
}

export function BackupsDialog({ isOpen, onClose }: BackupsDialogProps) {
  const [status, setStatus] = useState<BackupStatusResponse | null>(null);
  const [backupList, setBackupList] = useState<BackupListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [triggering, setTriggering] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);

  // Load data on mount and when dialog opens
  useEffect(() => {
    if (isOpen) {
      loadData();
      // Poll for updates if backup is running
      const interval = setInterval(() => {
        if (status?.current_job.is_running) {
          loadData();
        }
      }, 2000); // Poll every 2 seconds

      return () => clearInterval(interval);
    }
  }, [isOpen, status?.current_job.is_running]);

  async function loadData() {
    try {
      setError(null);
      const [statusData, listData] = await Promise.all([
        getBackupStatus(),
        listBackups(50, 0)
      ]);
      setStatus(statusData);
      setBackupList(listData);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load backup data');
    } finally {
      setLoading(false);
    }
  }

  async function handleTriggerBackup() {
    try {
      setTriggering(true);
      setError(null);
      await triggerBackup();
      // Reload data to show new job
      await loadData();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to trigger backup');
    } finally {
      setTriggering(false);
    }
  }

  async function handleDeleteBackup(backupId: string) {
    if (!confirm('Are you sure you want to delete this backup? This cannot be undone.')) {
      return;
    }

    try {
      setDeleting(backupId);
      setError(null);
      await deleteBackup(backupId);
      // Reload data to remove deleted backup
      await loadData();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to delete backup');
    } finally {
      setDeleting(null);
    }
  }

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-4xl w-full max-h-[90vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-slate-200">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">Backups</h2>
            <p className="text-sm text-slate-500 mt-1">
              Manage encrypted dashboard backups
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 transition-colors"
            aria-label="Close dialog"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-sm text-red-800">{error}</p>
            </div>
          )}

          {loading ? (
            <div className="flex items-center justify-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
            </div>
          ) : (
            <>
              {/* Current Job Status */}
              {status && (
                <div className="bg-slate-50 rounded-lg p-4 space-y-3">
                  <h3 className="font-semibold text-slate-900">Current Status</h3>

                  {status.current_job.is_running ? (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-slate-600">
                          Backup in progress... ({status.current_job.status})
                        </span>
                        <span className="font-medium text-indigo-600">
                          {status.current_job.progress_percent}%
                        </span>
                      </div>
                      <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-indigo-600 h-full transition-all duration-300"
                          style={{ width: `${status.current_job.progress_percent}%` }}
                        />
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center justify-between">
                      <div className="text-sm text-slate-600">
                        {status.latest_backup ? (
                          <span>
                            Last backup: {formatBackupDate(status.latest_backup.created_at)}
                          </span>
                        ) : (
                          <span>No backups yet</span>
                        )}
                      </div>
                      <button
                        onClick={handleTriggerBackup}
                        disabled={triggering || status.current_job.is_running}
                        className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:bg-slate-300 disabled:cursor-not-allowed transition-colors"
                      >
                        {triggering ? 'Starting...' : 'Back Up Now'}
                      </button>
                    </div>
                  )}

                  {status.current_job.error_message && (
                    <div className="text-sm text-red-600 bg-red-50 rounded p-2">
                      Error: {status.current_job.error_message}
                    </div>
                  )}

                  {status.next_scheduled && (
                    <div className="text-sm text-slate-600">
                      Next scheduled: {formatBackupDate(status.next_scheduled)}
                    </div>
                  )}
                </div>
              )}

              {/* Retention Summary */}
              {backupList && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="bg-green-50 rounded-lg p-4">
                    <div className="text-2xl font-bold text-green-800">
                      {backupList.daily_count}
                    </div>
                    <div className="text-sm text-green-600">Daily backups</div>
                  </div>
                  <div className="bg-blue-50 rounded-lg p-4">
                    <div className="text-2xl font-bold text-blue-800">
                      {backupList.weekly_count}
                    </div>
                    <div className="text-sm text-blue-600">Weekly backups</div>
                  </div>
                  <div className="bg-purple-50 rounded-lg p-4">
                    <div className="text-2xl font-bold text-purple-800">
                      {backupList.monthly_count}
                    </div>
                    <div className="text-sm text-purple-600">Monthly backups</div>
                  </div>
                  <div className="bg-slate-50 rounded-lg p-4">
                    <div className="text-2xl font-bold text-slate-800">
                      {backupList.total}
                    </div>
                    <div className="text-sm text-slate-600">Total backups</div>
                  </div>
                </div>
              )}

              {/* Backup List */}
              {backupList && backupList.backups.length > 0 ? (
                <div>
                  <h3 className="font-semibold text-slate-900 mb-3">Backup History</h3>
                  <div className="space-y-2">
                    {backupList.backups.map((backup) => (
                      <div
                        key={backup.backup_id}
                        className="border border-slate-200 rounded-lg p-4 hover:bg-slate-50 transition-colors"
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1 space-y-2">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-slate-900">
                                {formatBackupDate(backup.created_at)}
                              </span>
                              <span
                                className={`px-2 py-1 rounded-full text-xs font-medium ${getRetentionBucketColor(
                                  backup.retention_bucket
                                )}`}
                              >
                                {getRetentionBucketLabel(backup.retention_bucket)}
                              </span>
                              {backup.verified && (
                                <span className="px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                                  ✓ Verified
                                </span>
                              )}
                            </div>

                            <div className="text-sm text-slate-600 space-y-1">
                              <div>Size: {formatFileSize(backup.file_size)}</div>
                              <div className="flex flex-wrap gap-2">
                                {backup.mis_present && (
                                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
                                    MIS
                                  </span>
                                )}
                                {backup.lmis_present && (
                                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-0.5 rounded">
                                    LMIS
                                  </span>
                                )}
                                {backup.accounts_count > 0 && (
                                  <span className="text-xs bg-purple-100 text-purple-800 px-2 py-0.5 rounded">
                                    {backup.accounts_count} accounts
                                  </span>
                                )}
                                {backup.documents_count > 0 && (
                                  <span className="text-xs bg-orange-100 text-orange-800 px-2 py-0.5 rounded">
                                    {backup.documents_count} documents
                                  </span>
                                )}
                                {backup.outreach_count > 0 && (
                                  <span className="text-xs bg-green-100 text-green-800 px-2 py-0.5 rounded">
                                    {backup.outreach_count} outreach
                                  </span>
                                )}
                              </div>
                            </div>
                          </div>

                          <button
                            onClick={() => handleDeleteBackup(backup.backup_id)}
                            disabled={deleting === backup.backup_id}
                            className="ml-4 text-red-600 hover:text-red-800 disabled:text-slate-400 disabled:cursor-not-allowed transition-colors"
                            title="Delete backup"
                          >
                            {deleting === backup.backup_id ? (
                              <span className="text-sm">Deleting...</span>
                            ) : (
                              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path
                                  strokeLinecap="round"
                                  strokeLinejoin="round"
                                  strokeWidth={2}
                                  d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                                />
                              </svg>
                            )}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="text-center py-12 text-slate-500">
                  <svg
                    className="w-16 h-16 mx-auto mb-4 text-slate-300"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
                    />
                  </svg>
                  <p>No backups yet</p>
                  <p className="text-sm mt-2">Click "Back Up Now" to create your first backup</p>
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="border-t border-slate-200 p-6 bg-slate-50 rounded-b-xl">
          <div className="flex items-center justify-between text-sm text-slate-600">
            <div>
              Daily backups at 17:00 local time • 14 daily + 8 weekly + 6 monthly retention
            </div>
            <button
              onClick={onClose}
              className="px-4 py-2 bg-slate-200 text-slate-700 rounded-lg font-medium hover:bg-slate-300 transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
