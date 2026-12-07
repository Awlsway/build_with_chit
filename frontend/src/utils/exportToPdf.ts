/**
 * PDF Export Utilities
 *
 * Functions to export reports to PDF format using the browser's print functionality.
 * Leverages existing print.css styles from WP-06F.
 */

/**
 * Export current view to PDF using browser's print dialog
 *
 * This function triggers the browser's native print dialog.
 * Users should select "Save as PDF" or "Microsoft Print to PDF" as the destination.
 *
 * The PDF will use the print styles already defined in print.css,
 * ensuring consistent, professional output.
 *
 * @param reportName - Name of the report (used in suggested filename via document title)
 * @param year - Reporting year
 */
export function exportToPdf(reportName: string, year: number): void {
  // Store original title
  const originalTitle = document.title;

  // Set document title to suggest filename (browsers often use this as default PDF name)
  const date = new Date().toISOString().split('T')[0];
  document.title = `${reportName}_${year}_${date}`;

  // Trigger print dialog
  window.print();

  // Restore original title after a short delay
  // (allowing time for print dialog to capture the title)
  setTimeout(() => {
    document.title = originalTitle;
  }, 100);
}

/**
 * Alternative: Export to PDF using jsPDF library (for future enhancement)
 *
 * This would provide programmatic PDF generation with full filename control,
 * but requires the jspdf library and manual layout recreation.
 *
 * To implement:
 * 1. npm install jspdf jspdf-autotable
 * 2. Import jsPDF and autoTable plugin
 * 3. Create PDF document programmatically
 * 4. Add tables, text, and formatting
 * 5. Save with specific filename using doc.save()
 *
 * Example structure:
 * ```
 * import jsPDF from 'jspdf';
 * import autoTable from 'jspdf-autotable';
 *
 * export function exportClinicalToPdf(data: any, year: number) {
 *   const doc = new jsPDF();
 *   doc.text('Clinical KPIs Report', 14, 15);
 *   autoTable(doc, {
 *     head: [['R.No', 'Indicator', 'Value', 'Target', 'Achievement']],
 *     body: data.kpis.map(kpi => [kpi.r_no, kpi.indicator, ...])
 *   });
 *   doc.save(`clinical_kpis_${year}_${date}.pdf`);
 * }
 * ```
 */
