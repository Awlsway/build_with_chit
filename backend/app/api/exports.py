"""
Export API endpoints for generating downloadable report files.

Provides endpoints for exporting combined reports in Excel format,
particularly for supervisor/pilot review purposes.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Response, Query
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from io import BytesIO
from datetime import datetime

from ..core.guards import get_current_user
from ..services.clinical.engine import calculate_batch
from ..services.logistics.integration import get_logistics_report
from ..services.cross_checks.engine import run_all_checks
from ..services.logistics.reports import format_soh_report
from ..services.data_sources.state_manager import get_state_manager
from ..services.targets.comparisons import compare_all_kpis_against_targets
from ..api.config_api import get_reporting_year

router = APIRouter(prefix="/api/export", tags=["exports"])


def create_styled_workbook():
    """Create a workbook with common styling"""
    wb = Workbook()
    return wb


def apply_header_style(cell):
    """Apply header styling to a cell"""
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )


def auto_size_columns(ws):
    """Auto-size columns based on content"""
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max_length + 2, 60)
        ws.column_dimensions[column_letter].width = adjusted_width


@router.get("/pilot-review.xlsx")
async def export_pilot_review(
    year: Optional[int] = Query(None, ge=2020, le=2030, description="Reporting year"),
    period: str = Query("annual", description="Reporting period"),
    _auth = Depends(get_current_user)
):
    """
    Export combined pilot/main review report in Excel format.

    Creates a multi-sheet Excel file with:
    - Summary sheet with key metrics
    - Clinical KPIs sheet
    - Logistics sheet
    - Cross-checks sheet
    - SOH sheet

    Args:
        year: Reporting year
        period: Reporting period (annual, jan-jun, jul-dec)

    Returns:
        Excel file as downloadable attachment
    """

    # Get data from all services
    state_mgr = get_state_manager()
    snapshot = state_mgr.get_current_snapshot()

    if not snapshot:
        # Return empty workbook with error message
        wb = create_styled_workbook()
        ws = wb.active
        ws.title = "Error"
        ws['A1'] = "No data available. Please ensure data sources are loaded."

        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"pilot_review_{year}_error.xlsx"
        return Response(
            content=output.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )

    # Fetch all data
    # Get reporting year and cutoff date
    if year is None:
        year = get_reporting_year()

    cutoff_date = None
    if snapshot.cutoff and 'date' in snapshot.cutoff:
        from ..services.clinical.helpers import parse_date
        cutoff_date = parse_date(snapshot.cutoff['date'])

    # Calculate clinical KPIs (all 98 indicators)
    r_nos = list(range(1, 99))
    kpi_results = calculate_batch(r_nos, snapshot, period, year, cutoff_date)
    target_results = compare_all_kpis_against_targets(snapshot, year, period)

    # Merge KPI results with targets
    target_lookup = {t['r_no']: t for t in target_results}
    clinical_kpis = []
    for r_no in r_nos:
        kpi_data = kpi_results.get(r_no, {})
        target_data = target_lookup.get(r_no, {})
        clinical_kpis.append({
            'r_no': r_no,
            'indicator': kpi_data.get('indicator', f'KPI {r_no}'),
            'value': kpi_data.get('value'),
            'breakdown': kpi_data.get('breakdown', {}),
            'target': target_data.get('target'),
            'achievement_pct': target_data.get('achievement_pct'),
            'remaining': target_data.get('remaining'),
            'status': target_data.get('status')
        })
    clinical_data = {'kpis': clinical_kpis}

    logistics_data = get_logistics_report(snapshot)
    cross_checks_data = run_all_checks(snapshot, year)
    soh_data = format_soh_report(snapshot)

    # Create workbook
    wb = create_styled_workbook()

    # === Summary Sheet ===
    ws_summary = wb.active
    ws_summary.title = "Summary"

    ws_summary['A1'] = "Pilot Review Report"
    ws_summary['A1'].font = Font(bold=True, size=16)
    ws_summary['A2'] = f"Reporting Year: {year}"
    ws_summary['A3'] = f"Period: {period}"
    ws_summary['A4'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws_summary['A5'] = f"Snapshot Version: {snapshot.version}"

    # Key metrics summary
    ws_summary['A7'] = "Key Metrics Overview"
    ws_summary['A7'].font = Font(bold=True, size=14)

    row = 9
    ws_summary[f'A{row}'] = "Clinical KPIs"
    ws_summary[f'A{row}'].font = Font(bold=True)
    ws_summary[f'B{row}'] = f"{len(clinical_data.get('kpis', []))} indicators"

    row += 1
    ws_summary[f'A{row}'] = "Logistics Items"
    ws_summary[f'A{row}'].font = Font(bold=True)
    ws_summary[f'B{row}'] = f"{len(logistics_data.get('items', []))} items"

    row += 1
    ws_summary[f'A{row}'] = "Logistics Alerts"
    ws_summary[f'A{row}'].font = Font(bold=True)
    ws_summary[f'B{row}'] = f"{len(logistics_data.get('alerts', []))} alerts"

    row += 1
    ws_summary[f'A{row}'] = "Cross-Checks"
    ws_summary[f'A{row}'].font = Font(bold=True)
    checks = cross_checks_data.get('checks', [])
    passed = len([c for c in checks if c.get('status') == 'PASSED'])
    failed = len([c for c in checks if c.get('status') == 'FAILED'])
    ws_summary[f'B{row}'] = f"{passed} passed, {failed} failed"

    row += 1
    ws_summary[f'A{row}'] = "SOH Items"
    ws_summary[f'A{row}'].font = Font(bold=True)
    ws_summary[f'B{row}'] = f"{len(soh_data.get('items', []))} items"

    # === Clinical KPIs Sheet ===
    ws_clinical = wb.create_sheet("Clinical KPIs")
    headers = ['R.No', 'Indicator', 'Value', 'Target', 'Achievement %', 'Status']
    ws_clinical.append(headers)
    for cell in ws_clinical[1]:
        apply_header_style(cell)

    for kpi in clinical_data.get('kpis', []):
        ws_clinical.append([
            kpi.get('r_no'),
            kpi.get('indicator'),
            kpi.get('value'),
            kpi.get('target'),
            f"{kpi.get('achievement_pct', 0):.1f}%" if kpi.get('achievement_pct') is not None else '',
            kpi.get('status', '')
        ])

    auto_size_columns(ws_clinical)

    # === Logistics Sheet ===
    ws_logistics = wb.create_sheet("Logistics")
    headers = ['Des ID', 'Description', 'Combined SOH', 'Avg Consumption', 'MOS', 'Status']
    ws_logistics.append(headers)
    for cell in ws_logistics[1]:
        apply_header_style(cell)

    for item in logistics_data.get('items', []):
        ws_logistics.append([
            item.get('desID'),
            item.get('description'),
            item.get('combinedSoh'),
            round(item.get('avgConsumption', 0), 1),
            round(item.get('mos', 0), 1),
            item.get('status')
        ])

    auto_size_columns(ws_logistics)

    # === Logistics Alerts Sheet ===
    ws_alerts = wb.create_sheet("Logistics Alerts")
    headers = ['Severity', 'Type', 'Des ID', 'Description', 'Message']
    ws_alerts.append(headers)
    for cell in ws_alerts[1]:
        apply_header_style(cell)

    for alert in logistics_data.get('alerts', []):
        ws_alerts.append([
            alert.get('severity'),
            alert.get('type'),
            alert.get('desID'),
            alert.get('description'),
            alert.get('message')
        ])

    auto_size_columns(ws_alerts)

    # === Cross-Checks Sheet ===
    ws_checks = wb.create_sheet("Cross-Checks")
    headers = ['S.No', 'Description', 'Category', 'Status', 'Failure Count']
    ws_checks.append(headers)
    for cell in ws_checks[1]:
        apply_header_style(cell)

    for check in cross_checks_data.get('checks', []):
        ws_checks.append([
            check.get('s_no'),
            check.get('description'),
            check.get('category'),
            check.get('status'),
            check.get('failureCount', 0)
        ])

    auto_size_columns(ws_checks)

    # === SOH Sheet ===
    ws_soh = wb.create_sheet("Stock on Hand")
    headers = ['Des ID', 'Description', 'Essential', 'Main Store', 'Sub Store', 'Combined', 'Lots']
    ws_soh.append(headers)
    for cell in ws_soh[1]:
        apply_header_style(cell)

    for item in soh_data.get('items', []):
        ws_soh.append([
            item.get('desID'),
            item.get('description'),
            item.get('essentialName'),
            item.get('mainStoreSoh'),
            item.get('subStoreSoh'),
            item.get('combinedSoh'),
            item.get('lotCount')
        ])

    auto_size_columns(ws_soh)

    # Save to BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    # Generate filename
    date_str = datetime.now().strftime('%Y-%m-%d')
    filename = f"pilot_review_{year}_{period}_{date_str}.xlsx"

    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
