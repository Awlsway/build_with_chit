/**
 * Backup API Client
 *
 * Provides typed functions for backup operations API endpoints.
 */

import { getApiUrl } from '../config/api';

// Types matching backend Pydantic models

export interface BackupMetadata {
  backup_id: string;
  filename: string;
  created_at: string;
  file_size: number;
  sha256_checksum: string;
  verified: boolean;
  verification_result?: string;
  retention_bucket?: 'daily' | 'weekly' | 'monthly' | 'prunable';

  // Entity counts
  mis_present: boolean;
  lmis_present: boolean;
  accounts_count: number;
  documents_count: number;
  supervision_count: number;
  registry_count: number;
  outreach_count: number;
}

export interface JobStatusResponse {
  status: string;
  backup_id?: string;
  started_at?: string;
  progress_percent: number;
  error_message?: string;
  is_running: boolean;
}

export interface BackupStatusResponse {
  current_job: JobStatusResponse;
  latest_backup?: BackupMetadata;
  next_scheduled?: string;
  total_backups: number;
  setup_required: boolean;
}

export interface TriggerResponse {
  success: boolean;
  backup_id: string;
  message: string;
}

export interface BackupListResponse {
  backups: BackupMetadata[];
  total: number;
  daily_count: number;
  weekly_count: number;
  monthly_count: number;
  prunable_count: number;
}

export interface ScheduleResponse {
  next_scheduled?: string;
  schedule_hour: number;
  schedule_minute: number;
  timezone: string;
}

export interface DeleteResponse {
  success: boolean;
  message: string;
  deleted_backup_id: string;
}

/**
 * Generic API request function
 */
async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const url = getApiUrl(path);
  const response = await fetch(url, {
    credentials: 'include',
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {})
    }
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

/**
 * Trigger manual backup
 */
export async function triggerBackup(): Promise<TriggerResponse> {
  return apiRequest<TriggerResponse>('/api/backup/trigger', {
    method: 'POST'
  });
}

/**
 * Get current backup system status
 */
export async function getBackupStatus(): Promise<BackupStatusResponse> {
  return apiRequest<BackupStatusResponse>('/api/backup/status');
}

/**
 * List all backups with metadata
 */
export async function listBackups(limit: number = 50, offset: number = 0): Promise<BackupListResponse> {
  return apiRequest<BackupListResponse>(`/api/backup/list?limit=${limit}&offset=${offset}`);
}

/**
 * Get next scheduled backup time
 */
export async function getSchedule(): Promise<ScheduleResponse> {
  return apiRequest<ScheduleResponse>('/api/backup/schedule');
}

/**
 * Delete specific backup
 */
export async function deleteBackup(backupId: string): Promise<DeleteResponse> {
  return apiRequest<DeleteResponse>(`/api/backup/${backupId}`, {
    method: 'DELETE'
  });
}

/**
 * Format file size for display
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B';

  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${units[i]}`;
}

/**
 * Format date for display
 */
export function formatBackupDate(isoString: string): string {
  const date = new Date(isoString);
  return date.toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}

/**
 * Get retention bucket display name
 */
export function getRetentionBucketLabel(bucket?: string): string {
  switch (bucket) {
    case 'daily':
      return 'Daily';
    case 'weekly':
      return 'Weekly';
    case 'monthly':
      return 'Monthly';
    case 'prunable':
      return 'Prunable';
    default:
      return 'Unknown';
  }
}

/**
 * Get retention bucket color class
 */
export function getRetentionBucketColor(bucket?: string): string {
  switch (bucket) {
    case 'daily':
      return 'bg-green-100 text-green-800';
    case 'weekly':
      return 'bg-blue-100 text-blue-800';
    case 'monthly':
      return 'bg-purple-100 text-purple-800';
    case 'prunable':
      return 'bg-red-100 text-red-800';
    default:
      return 'bg-gray-100 text-gray-800';
  }
}
