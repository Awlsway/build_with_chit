/**
 * Error Message Component
 *
 * Displays user-friendly error messages with optional retry action.
 * Consistent error UI across the application.
 */

import React from 'react';

interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
  title?: string;
}

export function ErrorMessage({ message, onRetry, title = 'Error' }: ErrorMessageProps) {
  return (
    <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 sm:p-6" role="alert">
      <div className="flex items-start gap-3">
        <svg
          className="w-5 h-5 text-rose-600 flex-shrink-0 mt-0.5"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-semibold text-rose-900 mb-1">{title}</h3>
          <p className="text-sm text-rose-700 break-words">{message}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="mt-3 inline-flex items-center gap-2 text-sm font-medium text-rose-700 hover:text-rose-900 underline focus:outline-none focus:ring-2 focus:ring-rose-500 focus:ring-offset-2 rounded px-1 py-0.5 transition-colors min-h-[44px] sm:min-h-0"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
