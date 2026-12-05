"""MIS cross-check rules (CCIDs 16-30).

Part 2: Continuation of MIS data quality checks.
"""

from typing import Dict, List, Any
from collections import defaultdict
from ..data_sources.snapshot import DataSnapshot
from .engine import register_rule, create_check_result
from .helpers import (
    parse_date, is_date_in_period, is_syphilis_testing_code,
    dates_within_tolerance, format_date_for_display
)


@register_rule(16)
def ccid_16_nap_repeater_clients(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 16: NAP Repeater clients."""
    if not snapshot.has_mis():
        return create_check_result(16, "NAP Repeater clients", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    excluded = context.get('remark_exclusion_set', set())

    failures = []
    nap_repeaters = set()

    for svc in services:
        retesting_nap = svc.get('Retesting NAP')
        ccode = svc.get('CCode')

        if retesting_nap == 1 and ccode and ccode not in excluded:
            nap_repeaters.add(ccode)

    for ccode in nap_repeaters:
        failures.append({
            'clue': f"Client {ccode} is recorded as a NAP Repeater"
        })

    return create_check_result(16, "NAP Repeater clients", "MIS - HIV and ART", failures)


@register_rule(17)
def ccid_17_nap_repeater_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 17: Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(17, "Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service NAP repeaters
    service_counts = defaultdict(int)
    for svc in services:
        retesting_nap = svc.get('Retesting NAP')
        ccode = svc.get('CCode')
        if retesting_nap == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log NAP repeaters
    test_counts = defaultdict(int)
    for log in test_logs:
        retesting_nap = log.get('Retesting NAP')
        ccode = log.get('CCode')
        if retesting_nap == 1 and ccode:
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: NAP repeater count in services ({svc_count}) !== in testing logs ({test_count})"
            })

    return create_check_result(17, "Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results", "MIS - HIV and ART", failures)


@register_rule(18)
def ccid_18_gf_repeater_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 18: Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(18, "Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service GF repeaters
    service_counts = defaultdict(int)
    for svc in services:
        retesting_gf = svc.get('Retesting GF')
        ccode = svc.get('CCode')
        if retesting_gf == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log GF repeaters
    test_counts = defaultdict(int)
    for log in test_logs:
        retesting_gf = log.get('Retesting GF')
        ccode = log.get('CCode')
        if retesting_gf == 1 and ccode:
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: GF repeater count in services ({svc_count}) !== in testing logs ({test_count})"
            })

    return create_check_result(18, "Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results", "MIS - HIV and ART", failures)


@register_rule(19)
def ccid_19_hiv_retested_within_3_months(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 19: HIV retested within 3 months."""
    if not snapshot.has_mis():
        return create_check_result(19, "HIV retested within 3 months", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    excluded = context.get('remark_exclusion_set', set())

    # Group testing visits by client
    client_tests = defaultdict(list)
    for svc in services:
        testing = svc.get('Testing')
        ccode = svc.get('CCode')
        is_date = parse_date(svc.get('ISDate'))

        if testing == 1 and ccode and ccode not in excluded and is_date:
            client_tests[ccode].append(is_date)

    failures = []
    for ccode, dates in client_tests.items():
        if len(dates) < 2:
            continue

        # Sort dates
        sorted_dates = sorted(dates)

        # Check consecutive pairs
        for i in range(len(sorted_dates) - 1):
            date1 = sorted_dates[i]
            date2 = sorted_dates[i + 1]
            diff_days = (date2 - date1).days

            if diff_days < 90:
                failures.append({
                    'clue': f"Client {ccode}: Retested for HIV within {diff_days} days ({format_date_for_display(date1)} & {format_date_for_display(date2)})"
                })
                break  # Only report first violation per client

    return create_check_result(19, "HIV retested within 3 months", "MIS - HIV and ART", failures)


@register_rule(20)
def ccid_20_vaccination_without_test(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 20: B is not tested but First time vaccination is done."""
    if not snapshot.has_mis():
        return create_check_result(20, "B is not tested but First time vaccination is done", "MIS - Hep B", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Find clients with first time vaccination
    clients_with_vacc = set()
    for svc in services:
        first_time_vacc = svc.get('First Time Vacc')
        ccode = svc.get('CCode')
        if first_time_vacc == 1 and ccode:
            clients_with_vacc.add(ccode)

    # Check if they have HBV tests
    from .helpers import is_hbv_testing_code
    failures = []

    for ccode in clients_with_vacc:
        # Check services for Testing_B
        has_test_in_services = any(
            svc.get('Testing_B') == 1 and svc.get('CCode') == ccode
            for svc in services
        )

        # Check test logs for HBV tests
        has_test_in_logs = any(
            is_hbv_testing_code(log.get('Testing_for')) and log.get('CCode') == ccode
            for log in test_logs
        )

        if not has_test_in_services and not has_test_in_logs:
            failures.append({
                'clue': f"Client {ccode}: Administered 1st dose Hep B vaccine without any Hep B test in history"
            })

    return create_check_result(20, "B is not tested but First time vaccination is done", "MIS - Hep B", failures)


@register_rule(23)
def ccid_23_vaccination_to_positive(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 23: Vaccination service to B Positive client."""
    if not snapshot.has_mis():
        return create_check_result(23, "Vaccination service to B Positive client", "MIS - Hep B", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        # Check any vaccination flag
        first_vacc = svc.get('First Time Vacc')
        second_vacc = svc.get('Second Time Vacc')
        third_vacc = svc.get('Third Time Vacc')

        if not (first_vacc == 1 or second_vacc == 1 or third_vacc == 1):
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check if previously HBV positive
        prev_hbv = client.get('Previous HBV Status')
        if prev_hbv == 1:
            failures.append({
                'clue': f"Client {ccode}: Received Hep B vaccination on {format_date_for_display(is_date)} but is previously Hep B Positive"
            })

    return create_check_result(23, "Vaccination service to B Positive client", "MIS - Hep B", failures)


@register_rule(24)
def ccid_24_known_status_gf_zero(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 24: Previously HIV status is known and HIV testing done but 0 in GF Retesting."""
    if not snapshot.has_mis():
        return create_check_result(24, "Previously HIV status is known and HIV testing done but 0 in GF Retesting", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        testing = svc.get('Testing')
        retesting_gf = svc.get('Retesting GF')

        # Testing = 1 and Retesting GF is 0 or null
        if testing != 1:
            continue
        if retesting_gf not in [0, None, '']:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check if status is known (not 3 and not null)
        prev_htc = client.get('Previous HTC Status')
        if prev_htc is not None and prev_htc != 3:
            status_labels = {0: 'Negative', 1: 'Positive', 2: 'Indeterminate'}
            status_label = status_labels.get(prev_htc, f'Status {prev_htc}')
            failures.append({
                'clue': f"Client {ccode}: HIV status is known ({status_label}), but GF retesting is recorded as 0/null during test on {format_date_for_display(is_date)}"
            })

    return create_check_result(24, "Previously HIV status is known and HIV testing done but 0 in GF Retesting", "MIS - HIV and ART", failures)


@register_rule(25)
def ccid_25_art_refer_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 25: ART refer date in Service different ART refer date in Referral Service."""
    if not snapshot.has_mis():
        return create_check_result(25, "ART refer date in Service different ART refer date in Referral Service", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for svc in services:
        ref_art = svc.get('Ref_ART')
        if ref_art != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode or not is_date:
            continue

        # Look for matching referral
        found_match = False
        for ref in referrals:
            if ref.get('CCode') != ccode:
                continue
            if ref.get('Service') != 2:  # ART service
                continue

            date_fr = ref.get('DateFr')
            if dates_within_tolerance(is_date, date_fr, 24):
                found_match = True
                break

        if not found_match:
            failures.append({
                'clue': f"Client {ccode}: ART referral in services on {format_date_for_display(is_date)} has no matching referral service log entry"
            })

    return create_check_result(25, "ART refer date in Service different ART refer date in Referral Service", "MIS - HIV and ART", failures)


@register_rule(26)
def ccid_26_mmt_refer_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 26: MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)."""
    if not snapshot.has_mis():
        return create_check_result(26, "MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)", "MIS - Methadone", [])

    services = snapshot.mis_data.get('02IService', [])
    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for svc in services:
        ref_mmt = svc.get('Ref_MMT')
        if ref_mmt != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode or not is_date:
            continue

        # Look for matching referral
        found_match = False
        for ref in referrals:
            if ref.get('CCode') != ccode:
                continue
            if ref.get('Service') != 1:  # MMT service
                continue

            date_fr = ref.get('DateFr')
            if dates_within_tolerance(is_date, date_fr, 24):
                found_match = True
                break

        if not found_match:
            failures.append({
                'clue': f"Client {ccode}: MMT referral in services on {format_date_for_display(is_date)} has no matching referral service log entry"
            })

    return create_check_result(26, "MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)", "MIS - Methadone", failures)


@register_rule(27)
def ccid_27_tb_refer_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 27: TB refer date in Service is different TB refer date in Referral Service."""
    if not snapshot.has_mis():
        return create_check_result(27, "TB refer date in Service is different TB refer date in Referral Service", "MIS - TB & HIV/TB", [])

    services = snapshot.mis_data.get('02IService', [])
    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for svc in services:
        ref_tb = svc.get('Ref_TB')
        if ref_tb != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode or not is_date:
            continue

        # Look for matching referral
        found_match = False
        for ref in referrals:
            if ref.get('CCode') != ccode:
                continue
            if ref.get('Service') != 4:  # TB service
                continue

            date_fr = ref.get('DateFr')
            if dates_within_tolerance(is_date, date_fr, 24):
                found_match = True
                break

        if not found_match:
            failures.append({
                'clue': f"Client {ccode}: TB referral in services on {format_date_for_display(is_date)} has no matching referral service log entry"
            })

    return create_check_result(27, "TB refer date in Service is different TB refer date in Referral Service", "MIS - TB & HIV/TB", failures)


@register_rule(28)
def ccid_28_hiv_tb_refer_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 28: HIV/TB refer date in Service different HIV/TB refer date in Referral Service."""
    if not snapshot.has_mis():
        return create_check_result(28, "HIV/TB refer date in Service different HIV/TB refer date in Referral Service", "MIS - TB & HIV/TB", [])

    services = snapshot.mis_data.get('02IService', [])
    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for svc in services:
        ref_hiv_tb = svc.get('Ref_HIV_TB')
        if ref_hiv_tb != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode or not is_date:
            continue

        # Look for matching referral
        found_match = False
        for ref in referrals:
            if ref.get('CCode') != ccode:
                continue
            if ref.get('Service') != 5:  # HIV/TB service
                continue

            date_fr = ref.get('DateFr')
            if dates_within_tolerance(is_date, date_fr, 24):
                found_match = True
                break

        if not found_match:
            failures.append({
                'clue': f"Client {ccode}: HIV/TB referral in services on {format_date_for_display(is_date)} has no matching referral service log entry"
            })

    return create_check_result(28, "HIV/TB refer date in Service different HIV/TB refer date in Referral Service", "MIS - TB & HIV/TB", failures)


@register_rule(29)
def ccid_29_syphilis_testing_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 29: Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(29, "Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results", "MIS - Syphilis", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service tests
    service_counts = defaultdict(int)
    for svc in services:
        syphilis_testing = svc.get('Syphilis Testing')
        ccode = svc.get('CCode')
        if syphilis_testing == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log tests
    test_counts = defaultdict(int)
    for log in test_logs:
        testing_for = log.get('Testing_for')
        ccode = log.get('CCode')
        if ccode and is_syphilis_testing_code(testing_for):
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: Syphilis tests in services ({svc_count}) !== tests in testing logs ({test_count})"
            })

    return create_check_result(29, "Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results", "MIS - Syphilis", failures)


@register_rule(30)
def ccid_30_he_session_no_participants(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 30: HE Session Participants different between Service and Meeting & Session."""
    if not snapshot.has_mis():
        return create_check_result(30, "HE Session Participants different between Service and Meeting & Session", "MIS - Session", [])

    he_services = snapshot.mis_data.get('04HEService', [])

    failures = []
    for he in he_services:
        service = he.get('Service')
        if service != 1:  # Health Education
            continue

        male = he.get('Male', 0)
        female = he.get('Female', 0)

        try:
            total = float(male) + float(female)
        except (ValueError, TypeError):
            total = 0

        if total == 0:
            gsid = he.get('GSID')
            gs_date = he.get('GSDate')
            failures.append({
                'clue': f"HE Session ID {gsid} on {format_date_for_display(gs_date)}: 0 participants recorded"
            })

    return create_check_result(30, "HE Session Participants different between Service and Meeting & Session", "MIS - Session", failures)
