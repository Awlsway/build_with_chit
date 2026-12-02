"""Logistics calculation services.

Implements LMIS transaction replay and stock calculations following
PHASE_05_LOGISTICS_SPECIFICATIONS.md.

Main entry point: get_logistics_report() - Complete LMIS pipeline orchestration
"""

# Batch 1: Transaction Replay & SOH
from .transaction_replay import replay_transactions
from .stock import calculate_soh, get_item_soh, get_lot_soh
from .helpers import build_descriptions_map, build_essentials_map

# Batch 2: Consumption & MOS
from .consumption import calculate_consumption, get_essential_consumption
from .mos import calculate_mos, get_critical_items, get_warning_items

# Batch 3: Expiry & Alerts
from .expiry import track_expiry, get_six_month_window, determine_expiry_severity
from .alerts import generate_all_alerts, sort_alerts_by_severity, get_alert_summary

# Batch 4: Integration & Reports (MAIN ENTRY POINT)
from .integration import (
    get_logistics_report,
    calculate_summary,
    get_items_list,
    get_essentials_list
)
from .reports import (
    format_soh_report,
    format_consumption_report,
    format_alert_summary,
    format_expiry_report,
    format_category_aggregates
)

__all__ = [
    # Main entry point (use this!)
    'get_logistics_report',

    # Batch 1: Transaction Replay & SOH
    'replay_transactions',
    'calculate_soh',
    'get_item_soh',
    'get_lot_soh',
    'build_descriptions_map',
    'build_essentials_map',

    # Batch 2: Consumption & MOS
    'calculate_consumption',
    'get_essential_consumption',
    'calculate_mos',
    'get_critical_items',
    'get_warning_items',

    # Batch 3: Expiry & Alerts
    'track_expiry',
    'get_six_month_window',
    'determine_expiry_severity',
    'generate_all_alerts',
    'sort_alerts_by_severity',
    'get_alert_summary',

    # Batch 4: Integration & Reports
    'calculate_summary',
    'get_items_list',
    'get_essentials_list',
    'format_soh_report',
    'format_consumption_report',
    'format_alert_summary',
    'format_expiry_report',
    'format_category_aggregates',
]
