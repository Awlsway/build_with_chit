/**
 * API Configuration
 *
 * Centralized API base URL configuration using environment variables.
 * - In development: Uses empty string for relative URLs (goes through Vite proxy)
 * - In production/UAT: Set VITE_API_BASE_URL to the actual backend URL
 */

// Read from Vite environment variable, default to empty string for relative URLs
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

/**
 * Construct full API URL from path
 * @param path - API path (should start with /)
 * @returns Full URL or relative path
 */
export function getApiUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }

  if (API_BASE_URL) {
    return `${API_BASE_URL}${path}`;
  }

  // Relative URL - will go through Vite proxy in dev
  return path;
}
