/**
 * Custom hook for managing reporting year configuration.
 *
 * Features:
 * - Fetches current reporting year from backend
 * - Persists year in localStorage
 * - Allows admin users to change reporting year
 * - Provides loading and error states
 */

import { useState, useEffect } from 'react';

interface ReportingYearState {
  year: number | null;
  source: 'runtime' | 'config' | null;
  loading: boolean;
  error: string;
}

interface UseReportingYearReturn {
  year: number | null;
  source: 'runtime' | 'config' | null;
  loading: boolean;
  error: string;
  setYear: (newYear: number) => Promise<void>;
  refreshYear: () => Promise<void>;
}

const STORAGE_KEY = 'lan_reporting_year';

/**
 * Hook to manage reporting year configuration.
 *
 * @param enabled - Whether to fetch the year (default: true). Set to false before authentication.
 * @returns Object with year, loading state, error, and setter function
 */
export function useReportingYear(enabled: boolean = true): UseReportingYearReturn {
  const [state, setState] = useState<ReportingYearState>({
    year: null,
    source: null,
    loading: true,
    error: ''
  });

  // Load year from backend
  const fetchYear = async () => {
    setState(prev => ({ ...prev, loading: true, error: '' }));

    try {
      const response = await fetch('/api/config/reporting-year', {
        credentials: 'include'
      });

      if (response.ok) {
        const data = await response.json();
        const newYear = data.year;
        const source = data.source;

        // Update state and localStorage
        setState({
          year: newYear,
          source: source,
          loading: false,
          error: ''
        });

        localStorage.setItem(STORAGE_KEY, String(newYear));
      } else {
        const result = await response.json();
        setState(prev => ({
          ...prev,
          loading: false,
          error: result.detail?.message || 'Failed to load reporting year'
        }));
      }
    } catch (e) {
      // On network error, try to load from localStorage
      const cached = localStorage.getItem(STORAGE_KEY);
      if (cached) {
        setState({
          year: parseInt(cached, 10),
          source: null,
          loading: false,
          error: 'Using cached year (offline)'
        });
      } else {
        setState(prev => ({
          ...prev,
          loading: false,
          error: 'Cannot connect to server'
        }));
      }
    }
  };

  // Set new year (admin only)
  const setYear = async (newYear: number): Promise<void> => {
    if (newYear < 2020 || newYear > 2030) {
      throw new Error('Year must be between 2020 and 2030');
    }

    setState(prev => ({ ...prev, loading: true, error: '' }));

    try {
      const response = await fetch('/api/config/reporting-year', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ year: newYear })
      });

      if (response.ok) {
        const data = await response.json();
        setState({
          year: data.year,
          source: data.source,
          loading: false,
          error: ''
        });

        localStorage.setItem(STORAGE_KEY, String(data.year));
      } else {
        const result = await response.json();
        const errorMsg = result.detail?.message || 'Failed to update reporting year';
        setState(prev => ({ ...prev, loading: false, error: errorMsg }));
        throw new Error(errorMsg);
      }
    } catch (e) {
      const errorMsg = e instanceof Error ? e.message : 'Network error';
      setState(prev => ({ ...prev, loading: false, error: errorMsg }));
      throw e;
    }
  };

  // Load year on mount (only if enabled)
  useEffect(() => {
    if (enabled) {
      fetchYear();
    }
  }, [enabled]);

  return {
    year: state.year,
    source: state.source,
    loading: state.loading,
    error: state.error,
    setYear,
    refreshYear: fetchYear
  };
}
