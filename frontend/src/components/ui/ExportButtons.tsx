/**
 * Export Buttons Component
 *
 * Provides Excel and PDF export buttons for reports.
 * Designed to be placed alongside PrintButton in report headers.
 */

import React from 'react';

interface ExportButtonsProps {
  onExportExcel: () => void;
  onExportPdf: () => void;
  disabled?: boolean;
}

export function ExportButtons({ onExportExcel, onExportPdf, disabled = false }: ExportButtonsProps) {
  return (
    <div className="flex items-center gap-2 print:hidden">
      {/* Excel Export Button */}
      <button
        onClick={onExportExcel}
        disabled={disabled}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-green-300 text-green-700 bg-green-50 rounded hover:bg-green-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        title="Export to Excel"
      >
        <svg
          className="w-4 h-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
        <span>Excel</span>
      </button>

      {/* PDF Export Button */}
      <button
        onClick={onExportPdf}
        disabled={disabled}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm border border-red-300 text-red-700 bg-red-50 rounded hover:bg-red-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        title="Export to PDF (opens print dialog - select 'Save as PDF')"
      >
        <svg
          className="w-4 h-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"
          />
        </svg>
        <span>PDF</span>
      </button>
    </div>
  );
}
