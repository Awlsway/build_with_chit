/**
 * Excel Export Utilities
 *
 * Functions to export report data to Excel format using the xlsx library.
 * Each function handles a specific report type with appropriate formatting.
 */

import * as XLSX from 'xlsx';
import type { KPI, LogisticsItem, Alert, Check, SohItem } from '../types';

/**
 * Generate a filename with metadata
 */
function generateFilename(reportName: string, year: number, extension: string = 'xlsx'): string {
  const date = new Date().toISOString().split('T')[0]; // YYYY-MM-DD
  return `${reportName}_${year}_${date}.${extension}`;
}

/**
 * Export Clinical KPIs to Excel
 *
 * Creates a spreadsheet with:
 * - Summary sheet with key KPIs
 * - Full KPI listing with actual/target/achievement
 */
export function exportClinicalToExcel(data: any, year: number, period: string): void {
  if (!data?.kpis) {
    console.error('No KPI data to export');
    return;
  }

  const workbook = XLSX.utils.book_new();

  // Prepare KPI data for export
  const kpiRows = data.kpis.map((kpi: KPI) => ({
    'R.No': kpi.r_no,
    'Indicator': kpi.indicator,
    'Value': kpi.value ?? 0,
    'Target': kpi.target ?? '',
    'Achievement %': kpi.achievement_pct ? `${kpi.achievement_pct.toFixed(1)}%` : '',
    'Remaining': kpi.remaining ?? '',
    'Status': kpi.status ?? ''
  }));

  // Create main KPI sheet
  const kpiSheet = XLSX.utils.json_to_sheet(kpiRows);

  // Set column widths
  kpiSheet['!cols'] = [
    { wch: 8 },  // R.No
    { wch: 60 }, // Indicator
    { wch: 12 }, // Value
    { wch: 12 }, // Target
    { wch: 15 }, // Achievement %
    { wch: 12 }, // Remaining
    { wch: 15 }  // Status
  ];

  XLSX.utils.book_append_sheet(workbook, kpiSheet, 'Clinical KPIs');

  // Add metadata sheet
  const metadata = [
    ['Report', 'Clinical KPIs Report'],
    ['Reporting Year', year],
    ['Period', period],
    ['Generated', new Date().toLocaleString()],
    ['Total Indicators', data.kpis.length]
  ];
  const metaSheet = XLSX.utils.aoa_to_sheet(metadata);
  metaSheet['!cols'] = [{ wch: 20 }, { wch: 30 }];
  XLSX.utils.book_append_sheet(workbook, metaSheet, 'Report Info');

  // Write file
  const filename = generateFilename('clinical_kpis', year);
  XLSX.writeFile(workbook, filename);
}

/**
 * Export Logistics Dashboard to Excel
 *
 * Creates a spreadsheet with:
 * - Items with stock levels, MOS, and status
 * - Alerts listing
 */
export function exportLogisticsToExcel(data: any, year: number, period: string): void {
  if (!data?.items) {
    console.error('No logistics data to export');
    return;
  }

  const workbook = XLSX.utils.book_new();

  // Prepare items data
  const itemRows = data.items.map((item: LogisticsItem) => ({
    'Des ID': item.desID,
    'Description': item.description,
    'Combined SOH': item.combinedSoh,
    'Avg Consumption': item.avgConsumption?.toFixed(1) ?? '0.0',
    'MOS': item.mos?.toFixed(1) ?? '0.0',
    'Status': item.status
  }));

  const itemSheet = XLSX.utils.json_to_sheet(itemRows);
  itemSheet['!cols'] = [
    { wch: 10 }, // Des ID
    { wch: 50 }, // Description
    { wch: 15 }, // Combined SOH
    { wch: 18 }, // Avg Consumption
    { wch: 10 }, // MOS
    { wch: 15 }  // Status
  ];
  XLSX.utils.book_append_sheet(workbook, itemSheet, 'Logistics Items');

  // Prepare alerts data
  if (data.alerts && data.alerts.length > 0) {
    const alertRows = data.alerts.map((alert: Alert) => ({
      'Severity': alert.severity,
      'Type': alert.type,
      'Des ID': alert.desID,
      'Description': alert.description,
      'Message': alert.message
    }));

    const alertSheet = XLSX.utils.json_to_sheet(alertRows);
    alertSheet['!cols'] = [
      { wch: 12 }, // Severity
      { wch: 20 }, // Type
      { wch: 10 }, // Des ID
      { wch: 40 }, // Description
      { wch: 50 }  // Message
    ];
    XLSX.utils.book_append_sheet(workbook, alertSheet, 'Alerts');
  }

  // Add metadata
  const metadata = [
    ['Report', 'Logistics Dashboard'],
    ['Reporting Year', year],
    ['Period', period],
    ['Generated', new Date().toLocaleString()],
    ['Total Items', data.items.length],
    ['Total Alerts', data.alerts?.length ?? 0]
  ];
  const metaSheet = XLSX.utils.aoa_to_sheet(metadata);
  metaSheet['!cols'] = [{ wch: 20 }, { wch: 30 }];
  XLSX.utils.book_append_sheet(workbook, metaSheet, 'Report Info');

  // Write file
  const filename = generateFilename('logistics_dashboard', year);
  XLSX.writeFile(workbook, filename);
}

/**
 * Export Cross-Checks to Excel
 *
 * Creates a spreadsheet with:
 * - All 60 rules with pass/fail status
 * - Failure details where applicable
 */
export function exportCrossChecksToExcel(data: any, year: number, period: string): void {
  if (!data?.checks) {
    console.error('No cross-check data to export');
    return;
  }

  const workbook = XLSX.utils.book_new();

  // Prepare checks data
  const checkRows = data.checks.map((check: Check) => ({
    'S.No': check.s_no,
    'Description': check.description,
    'Category': check.category,
    'Status': check.status,
    'Failure Count': check.failureCount ?? 0
  }));

  const checkSheet = XLSX.utils.json_to_sheet(checkRows);
  checkSheet['!cols'] = [
    { wch: 8 },  // S.No
    { wch: 60 }, // Description
    { wch: 25 }, // Category
    { wch: 12 }, // Status
    { wch: 15 }  // Failure Count
  ];
  XLSX.utils.book_append_sheet(workbook, checkSheet, 'Cross-Checks');

  // Add detailed failures sheet for failed checks
  const failedChecks = data.checks.filter((check: Check) =>
    check.status === 'FAILED' && check.failures && check.failures.length > 0
  );

  if (failedChecks.length > 0) {
    const failureRows: any[] = [];
    failedChecks.forEach((check: Check) => {
      check.failures?.forEach((failure: any) => {
        failureRows.push({
          'Check ID': check.ccid,
          'Check Description': check.description,
          ...failure // Spread all failure details
        });
      });
    });

    if (failureRows.length > 0) {
      const failureSheet = XLSX.utils.json_to_sheet(failureRows);
      XLSX.utils.book_append_sheet(workbook, failureSheet, 'Failure Details');
    }
  }

  // Add metadata
  const passedCount = data.checks.filter((c: Check) => c.status === 'PASSED').length;
  const failedCount = data.checks.filter((c: Check) => c.status === 'FAILED').length;

  const metadata = [
    ['Report', 'Cross-Checks Report'],
    ['Reporting Year', year],
    ['Period', period],
    ['Generated', new Date().toLocaleString()],
    ['Total Checks', data.checks.length],
    ['Passed', passedCount],
    ['Failed', failedCount]
  ];
  const metaSheet = XLSX.utils.aoa_to_sheet(metadata);
  metaSheet['!cols'] = [{ wch: 20 }, { wch: 30 }];
  XLSX.utils.book_append_sheet(workbook, metaSheet, 'Report Info');

  // Write file
  const filename = generateFilename('cross_checks', year);
  XLSX.writeFile(workbook, filename);
}

/**
 * Export SOH Report to Excel
 *
 * Creates a spreadsheet with:
 * - Items with lot details and expiry tracking
 * - Separate sheets for essential and non-essential items
 */
export function exportSohToExcel(data: any, year: number, referenceDate: string): void {
  if (!data?.items) {
    console.error('No SOH data to export');
    return;
  }

  const workbook = XLSX.utils.book_new();

  // Prepare main items data
  const itemRows = data.items.map((item: SohItem) => ({
    'Des ID': item.desID,
    'Description': item.description,
    'Essential': item.essentialName,
    'Main Store SOH': item.mainStoreSoh,
    'Sub Store SOH': item.subStoreSoh,
    'Combined SOH': item.combinedSoh,
    'Lot Count': item.lotCount
  }));

  const itemSheet = XLSX.utils.json_to_sheet(itemRows);
  itemSheet['!cols'] = [
    { wch: 10 }, // Des ID
    { wch: 50 }, // Description
    { wch: 15 }, // Essential
    { wch: 15 }, // Main Store SOH
    { wch: 15 }, // Sub Store SOH
    { wch: 15 }, // Combined SOH
    { wch: 12 }  // Lot Count
  ];
  XLSX.utils.book_append_sheet(workbook, itemSheet, 'SOH Summary');

  // Create detailed lot information sheet
  const lotRows: any[] = [];
  data.items.forEach((item: SohItem) => {
    item.lots.forEach((lot: any) => {
      lotRows.push({
        'Des ID': item.desID,
        'Description': item.description,
        'Lot No': lot.lotNo,
        'Expiry Date': lot.exDate ?? 'N/A',
        'Main Store': lot.mainStoreSoh,
        'Sub Store': lot.subStoreSoh,
        'Total Quantity': lot.quantity,
        'Expiry Status': lot.expiry_severity ?? 'OK'
      });
    });
  });

  if (lotRows.length > 0) {
    const lotSheet = XLSX.utils.json_to_sheet(lotRows);
    lotSheet['!cols'] = [
      { wch: 10 }, // Des ID
      { wch: 40 }, // Description
      { wch: 20 }, // Lot No
      { wch: 12 }, // Expiry Date
      { wch: 12 }, // Main Store
      { wch: 12 }, // Sub Store
      { wch: 15 }, // Total Quantity
      { wch: 15 }  // Expiry Status
    ];
    XLSX.utils.book_append_sheet(workbook, lotSheet, 'Lot Details');
  }

  // Add metadata
  const metadata = [
    ['Report', 'Stock on Hand (SOH) Report'],
    ['Reporting Year', year],
    ['Reference Date', referenceDate],
    ['Generated', new Date().toLocaleString()],
    ['Total Items', data.items.length],
    ['Total Lots', lotRows.length]
  ];
  const metaSheet = XLSX.utils.aoa_to_sheet(metadata);
  metaSheet['!cols'] = [{ wch: 20 }, { wch: 30 }];
  XLSX.utils.book_append_sheet(workbook, metaSheet, 'Report Info');

  // Write file
  const filename = generateFilename('soh_report', year);
  XLSX.writeFile(workbook, filename);
}

/**
 * Export Targets View to Excel
 *
 * Creates a spreadsheet with:
 * - Target vs actual comparison for all KPIs
 * - Achievement metrics and remaining-to-target calculations
 */
export function exportTargetsToExcel(data: any, year: number, period: string): void {
  if (!data?.kpis) {
    console.error('No target data to export');
    return;
  }

  const workbook = XLSX.utils.book_new();

  // Filter KPIs that have targets
  const kpisWithTargets = data.kpis.filter((kpi: KPI) => kpi.target !== null && kpi.target !== undefined);

  // Prepare target comparison data
  const targetRows = kpisWithTargets.map((kpi: KPI) => ({
    'R.No': kpi.r_no,
    'Indicator': kpi.indicator,
    'Actual': kpi.value ?? 0,
    'Target': kpi.target ?? 0,
    'Achievement %': kpi.achievement_pct ? `${kpi.achievement_pct.toFixed(1)}%` : '0.0%',
    'Remaining': kpi.remaining ?? 0,
    'Status': kpi.status ?? 'N/A'
  }));

  const targetSheet = XLSX.utils.json_to_sheet(targetRows);
  targetSheet['!cols'] = [
    { wch: 8 },  // R.No
    { wch: 60 }, // Indicator
    { wch: 12 }, // Actual
    { wch: 12 }, // Target
    { wch: 15 }, // Achievement %
    { wch: 12 }, // Remaining
    { wch: 15 }  // Status
  ];
  XLSX.utils.book_append_sheet(workbook, targetSheet, 'Target Comparison');

  // Add metadata
  const aboveTarget = kpisWithTargets.filter((kpi: KPI) =>
    (kpi.achievement_pct ?? 0) >= 100
  ).length;
  const belowTarget = kpisWithTargets.filter((kpi: KPI) =>
    (kpi.achievement_pct ?? 0) < 100
  ).length;

  const metadata = [
    ['Report', 'Targets/Mx-ID Comparison'],
    ['Reporting Year', year],
    ['Period', period],
    ['Generated', new Date().toLocaleString()],
    ['Total KPIs with Targets', kpisWithTargets.length],
    ['Above/On Target', aboveTarget],
    ['Below Target', belowTarget]
  ];
  const metaSheet = XLSX.utils.aoa_to_sheet(metadata);
  metaSheet['!cols'] = [{ wch: 25 }, { wch: 30 }];
  XLSX.utils.book_append_sheet(workbook, metaSheet, 'Report Info');

  // Write file
  const filename = generateFilename('targets_comparison', year);
  XLSX.writeFile(workbook, filename);
}
