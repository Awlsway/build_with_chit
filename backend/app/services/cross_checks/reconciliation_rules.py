"""MIS-LMIS reconciliation rules (CCIDs 51-63).

Compare clinical consumption with logistics data.
Uses reconciliation month (selected-month logic).
"""

from typing import Dict, List, Any
from ..data_sources.snapshot import DataSnapshot
from .engine import register_rule, create_check_result
from .helpers import (
    is_in_reconciliation_month, get_lmis_qty, get_lmis_qty_by_essential
)


def filter_reconciliation_month(records: List[Dict[str, Any]], date_field: str, reconciliation_month: str) -> List[Dict[str, Any]]:
    """Filter records to reconciliation month only."""
    if not reconciliation_month:
        return records

    filtered = []
    for record in records:
        date_value = record.get(date_field)
        if is_in_reconciliation_month(date_value, reconciliation_month):
            filtered.append(record)
    return filtered


@register_rule(51)
def ccid_51_determine_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 51: different between MIS and LMIS (Determine)."""
    if not snapshot.has_pair():
        return create_check_result(51, "different between MIS and LMIS (Determine)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(51, "different between MIS and LMIS (Determine)", "MIS-LMIS Reconciliation", [])

    # MIS: Count Determine tests in reconciliation month
    test_logs = snapshot.mis_data.get('05HIV', [])
    test_logs_filtered = filter_reconciliation_month(test_logs, 'Testing Date', reconciliation_month)

    clinical_count = sum(1 for log in test_logs_filtered if log.get('Determine') == 1)

    # LMIS: Sum consumption for items with "determine"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['determine']))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(51, "different between MIS and LMIS (Determine)", "MIS-LMIS Reconciliation", failures)


@register_rule(52)
def ccid_52_combo_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 52: different between MIS and LMIS (Combo/Dual)."""
    if not snapshot.has_pair():
        return create_check_result(52, "different between MIS and LMIS (Combo/Dual)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(52, "different between MIS and LMIS (Combo/Dual)", "MIS-LMIS Reconciliation", [])

    # MIS: Count combo tests
    test_logs = snapshot.mis_data.get('05HIV', [])
    test_logs_filtered = filter_reconciliation_month(test_logs, 'Testing Date', reconciliation_month)

    clinical_count = 0
    for log in test_logs_filtered:
        # Check various combo field names
        if (log.get('HIV/Syphillis_combo') == 1 or
            log.get('HIV/Syphilis_combo') == 1 or
            log.get('HIV_Syphilis_combo') == 1):
            clinical_count += 1

    # LMIS: Sum consumption for items with "combo"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['combo']))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(52, "different between MIS and LMIS (Combo/Dual)", "MIS-LMIS Reconciliation", failures)


@register_rule(53)
def ccid_53_unigold_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 53: different between MIS and LMIS (Uni-gold)."""
    if not snapshot.has_pair():
        return create_check_result(53, "different between MIS and LMIS (Uni-gold)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(53, "different between MIS and LMIS (Uni-gold)", "MIS-LMIS Reconciliation", [])

    # MIS: Count Uni-gold tests
    test_logs = snapshot.mis_data.get('05HIV', [])
    test_logs_filtered = filter_reconciliation_month(test_logs, 'Testing Date', reconciliation_month)

    clinical_count = 0
    for log in test_logs_filtered:
        if log.get('Uni-gold') == 1 or log.get('Unigold') == 1:
            clinical_count += 1

    # LMIS: Sum consumption for items with "uni-gold"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['uni-gold', 'unigold']))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(53, "different between MIS and LMIS (Uni-gold)", "MIS-LMIS Reconciliation", failures)


@register_rule(54)
def ccid_54_statpak_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 54: different between MIS and LMIS (Stat pak)."""
    if not snapshot.has_pair():
        return create_check_result(54, "different between MIS and LMIS (Stat pak)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(54, "different between MIS and LMIS (Stat pak)", "MIS-LMIS Reconciliation", [])

    # MIS: Count Stat-pak tests
    test_logs = snapshot.mis_data.get('05HIV', [])
    test_logs_filtered = filter_reconciliation_month(test_logs, 'Testing Date', reconciliation_month)

    clinical_count = 0
    for log in test_logs_filtered:
        if log.get('Stat-pak') == 1 or log.get('Statpak') == 1:
            clinical_count += 1

    # LMIS: Sum consumption for items with "stat-pak"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['stat-pak', 'statpak']))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(54, "different between MIS and LMIS (Stat pak)", "MIS-LMIS Reconciliation", failures)


@register_rule(55)
def ccid_55_syphilis_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 55: different between MIS and LMIS (Syphillis)."""
    if not snapshot.has_pair():
        return create_check_result(55, "different between MIS and LMIS (Syphillis)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(55, "different between MIS and LMIS (Syphillis)", "MIS-LMIS Reconciliation", [])

    # MIS: Count syphilis RDT tests
    test_logs = snapshot.mis_data.get('05HIV', [])
    test_logs_filtered = filter_reconciliation_month(test_logs, 'Testing Date', reconciliation_month)

    clinical_count = 0
    for log in test_logs_filtered:
        if log.get('syphillisRDT') == 1 or log.get('syphilisRDT') == 1:
            clinical_count += 1

    # LMIS: Sum consumption for items with EID = 8 (Syphilis)
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(consumptions_filtered, descriptions, essentials, 8))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(55, "different between MIS and LMIS (Syphillis)", "MIS-LMIS Reconciliation", failures)


@register_rule(56)
def ccid_56_hbv_test_kit_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 56: different between MIS and LMIS (B test kit)."""
    if not snapshot.has_pair():
        return create_check_result(56, "different between MIS and LMIS (B test kit)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(56, "different between MIS and LMIS (B test kit)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum Testing_B from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = sum(svc.get('Testing_B', 0) for svc in services_filtered if svc.get('Testing_B'))

    # LMIS: Sum consumption for items with EID = 6 (HBV) and Otype = 1
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(consumptions_filtered, descriptions, essentials, 6, required_otype=1))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(56, "different between MIS and LMIS (B test kit)", "MIS-LMIS Reconciliation", failures)


@register_rule(57)
def ccid_57_hcv_test_kit_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 57: different between MIS and LMIS (C test kit)."""
    if not snapshot.has_pair():
        return create_check_result(57, "different between MIS and LMIS (C test kit)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(57, "different between MIS and LMIS (C test kit)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum Testing_C from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = sum(svc.get('Testing_C', 0) for svc in services_filtered if svc.get('Testing_C'))

    # LMIS: Sum consumption for items with EID = 7 (HCV) and Otype = 1
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(consumptions_filtered, descriptions, essentials, 7, required_otype=1))

    failures = []
    if clinical_count != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {clinical_count} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(57, "different between MIS and LMIS (C test kit)", "MIS-LMIS Reconciliation", failures)


@register_rule(58)
def ccid_58_condom_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 58: different between MIS and LMIS (Condom)."""
    if not snapshot.has_pair():
        return create_check_result(58, "different between MIS and LMIS (Condom)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(58, "different between MIS and LMIS (Condom)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum Condom from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            clinical_count += float(svc.get('Condom', 0))
        except (ValueError, TypeError):
            pass

    # LMIS: Sum consumption for items with "condom"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['condom']))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(58, "different between MIS and LMIS (Condom)", "MIS-LMIS Reconciliation", failures)


@register_rule(59)
def ccid_59_syringe_3cc_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 59: different between MIS and LMIS (3 cc)."""
    if not snapshot.has_pair():
        return create_check_result(59, "different between MIS and LMIS (3 cc)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(59, "different between MIS and LMIS (3 cc)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum NSDist_3cc from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            clinical_count += float(svc.get('NSDist_3cc', 0))
        except (ValueError, TypeError):
            pass

    # LMIS: EID = 1, Otype = 1, include keywords, exclude keywords
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(
        consumptions_filtered, descriptions, essentials, 1,
        required_otype=1,
        include_keywords=['3cc', '3 ml', '3ml'],
        exclude_keywords=['low dead', 'lds', '1 ml', '1ml']
    ))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(59, "different between MIS and LMIS (3 cc)", "MIS-LMIS Reconciliation", failures)


@register_rule(60)
def ccid_60_syringe_1cc_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 60: different between MIS and LMIS (1 cc)."""
    if not snapshot.has_pair():
        return create_check_result(60, "different between MIS and LMIS (1 cc)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(60, "different between MIS and LMIS (1 cc)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum NSD 1cc from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            val = svc.get('NSD 1cc') or svc.get('NSD_1cc', 0)
            clinical_count += float(val)
        except (ValueError, TypeError):
            pass

    # LMIS: EID = 1, Otype = 1, include keywords, exclude keywords
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(
        consumptions_filtered, descriptions, essentials, 1,
        required_otype=1,
        include_keywords=['1cc', '1 ml', '1ml'],
        exclude_keywords=['low dead', 'lds']
    ))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(60, "different between MIS and LMIS (1 cc)", "MIS-LMIS Reconciliation", failures)


@register_rule(61)
def ccid_61_syringe_lds_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 61: different between MIS and LMIS (low deadspace)."""
    if not snapshot.has_pair():
        return create_check_result(61, "different between MIS and LMIS (low deadspace)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(61, "different between MIS and LMIS (low deadspace)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum NSDist_lds from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            clinical_count += float(svc.get('NSDist_lds', 0))
        except (ValueError, TypeError):
            pass

    # LMIS: EID = 1, Otype = 1, include keywords
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])
    essentials = snapshot.lmis_data.get('Essential', []) or snapshot.lmis_data.get('3Essential', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty_by_essential(
        consumptions_filtered, descriptions, essentials, 1,
        required_otype=1,
        include_keywords=['low dead', 'lds']
    ))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(61, "different between MIS and LMIS (low deadspace)", "MIS-LMIS Reconciliation", failures)


@register_rule(62)
def ccid_62_water_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 62: different between MIS and LMIS (Water)."""
    if not snapshot.has_pair():
        return create_check_result(62, "different between MIS and LMIS (Water)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(62, "different between MIS and LMIS (Water)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum DWater from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            clinical_count += float(svc.get('DWater', 0))
        except (ValueError, TypeError):
            pass

    # LMIS: Sum consumption for items with "water"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['water']))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(62, "different between MIS and LMIS (Water)", "MIS-LMIS Reconciliation", failures)


@register_rule(63)
def ccid_63_alcohol_swab_reconciliation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 63: different between MIS and LMIS (Alcohol Swab)."""
    if not snapshot.has_pair():
        return create_check_result(63, "different between MIS and LMIS (Alcohol Swab)", "MIS-LMIS Reconciliation", [])

    reconciliation_month = context.get('reconciliation_month')
    if not reconciliation_month:
        return create_check_result(63, "different between MIS and LMIS (Alcohol Swab)", "MIS-LMIS Reconciliation", [])

    # MIS: Sum AlcoSwab from services
    services = snapshot.mis_data.get('02IService', [])
    services_filtered = filter_reconciliation_month(services, 'ISDate', reconciliation_month)

    clinical_count = 0
    for svc in services_filtered:
        try:
            clinical_count += float(svc.get('AlcoSwab', 0))
        except (ValueError, TypeError):
            pass

    # LMIS: Sum consumption for items with "swab"
    consumptions = snapshot.lmis_data.get('7Consumption', [])
    descriptions = snapshot.lmis_data.get('2Description', [])

    consumptions_filtered = filter_reconciliation_month(consumptions, 'ConDate', reconciliation_month)
    lmis_count = int(get_lmis_qty(consumptions_filtered, descriptions, ['swab']))

    failures = []
    if int(clinical_count) != lmis_count:
        failures.append({
            'clue': f"Discrepancy: Clinical MIS reported consumption of {int(clinical_count)} vs. LMIS Logistics reported consumption of {lmis_count}"
        })

    return create_check_result(63, "different between MIS and LMIS (Alcohol Swab)", "MIS-LMIS Reconciliation", failures)
