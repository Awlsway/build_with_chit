"""MIS cross-check rules (CCIDs 1-50, 64-71).

Data quality validation within clinical tables.
Part 1: CCIDs 1-30
"""

from typing import Dict, List, Any
from collections import defaultdict
from ..data_sources.snapshot import DataSnapshot
from .engine import register_rule, create_check_result
from .helpers import (
    parse_date, is_date_in_period, is_hbv_testing_code, is_hcv_testing_code,
    is_hiv_testing_code, is_syphilis_testing_code, dates_within_tolerance,
    format_date_for_display
)


@register_rule(1)
def ccid_01_service_at_registered_date(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 1: Not get Service at Registered Date."""
    if not snapshot.has_mis():
        return create_check_result(1, "Not get Service at Registered Date", "MIS - Contact", [])

    clients = snapshot.mis_data.get('01Client', [])
    services = snapshot.mis_data.get('02IService', [])

    # Group services by CCode to find earliest service date
    service_dates = defaultdict(list)
    for svc in services:
        ccode = svc.get('CCode')
        is_date = parse_date(svc.get('ISDate'))
        if ccode and is_date:
            service_dates[ccode].append(is_date)

    failures = []
    for client in clients:
        ccode = client.get('CCode')
        rdate = parse_date(client.get('RDate'))

        if not ccode or not rdate:
            continue

        if ccode not in service_dates:
            continue

        # Find earliest service date
        earliest_service = min(service_dates[ccode])

        # Check if dates differ by more than 24 hours
        diff_hours = abs((rdate - earliest_service).total_seconds()) / 3600
        if diff_hours > 24:
            failures.append({
                'clue': f"Client {ccode}: Reg Date ({format_date_for_display(rdate)}) vs Service Date ({format_date_for_display(earliest_service)})"
            })

    return create_check_result(1, "Not get Service at Registered Date", "MIS - Contact", failures)


@register_rule(2)
def ccid_02_no_condom_distributed(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 2: No Condom Distributed."""
    if not snapshot.has_mis():
        return create_check_result(2, "No Condom Distributed", "MIS - Distribution", [])

    services = snapshot.mis_data.get('02IService', [])

    # Sum condoms per client
    condom_totals = defaultdict(float)
    for svc in services:
        ccode = svc.get('CCode')
        condom = svc.get('Condom', 0)
        if ccode:
            try:
                condom_totals[ccode] += float(condom)
            except (ValueError, TypeError):
                pass

    failures = []
    for ccode, total in condom_totals.items():
        if total == 0:
            failures.append({
                'clue': f"Client {ccode}: Total condom distributed across all visits is 0"
            })

    return create_check_result(2, "No Condom Distributed", "MIS - Distribution", failures)


@register_rule(3)
def ccid_03_no_syringe_distributed(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 3: No NS(3cc,1cc,LDS) Distributed."""
    if not snapshot.has_mis():
        return create_check_result(3, "No NS(3cc,1cc,LDS) Distributed", "MIS - Distribution", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    # Sum syringes per PWID client
    syringe_totals = defaultdict(float)
    for svc in services:
        ccode = svc.get('CCode')
        if not ccode:
            continue

        # Check if PWID (Risk1 = 1)
        client = client_map.get(ccode)
        if not client or client.get('Risk1') != 1:
            continue

        # Sum all syringe types
        total = 0
        for field in ['NSDist_3cc', 'NSDist_lds', 'NSD 1cc', 'NSD_1cc']:
            val = svc.get(field, 0)
            try:
                total += float(val)
            except (ValueError, TypeError):
                pass

        syringe_totals[ccode] += total

    failures = []
    for ccode, total in syringe_totals.items():
        if total == 0:
            failures.append({
                'clue': f"Client {ccode}: PWID client received service but total syringes distributed is 0"
            })

    return create_check_result(3, "No NS(3cc,1cc,LDS) Distributed", "MIS - Distribution", failures)


@register_rule(4)
def ccid_04_b_testing_to_positive(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 4: B testing to previously B Positive or Vaccinated."""
    if not snapshot.has_mis():
        return create_check_result(4, "B testing to previously B Positive or Vaccinated", "MIS - Hep B", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        testing_b = svc.get('Testing_B')
        if testing_b != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check if previously HBV positive/vaccinated
        prev_hbv = client.get('Previous HBV Status')
        if prev_hbv == 1:
            failures.append({
                'clue': f"Client {ccode}: Screened for Hep B on {format_date_for_display(is_date)} but previously recorded Hep B Positive"
            })

    return create_check_result(4, "B testing to previously B Positive or Vaccinated", "MIS - Hep B", failures)


@register_rule(5)
def ccid_05_c_testing_to_positive(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 5: C testing to previously C Positive."""
    if not snapshot.has_mis():
        return create_check_result(5, "C testing to previously C Positive", "MIS - Hep C", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        testing_c = svc.get('Testing_C')
        if testing_c != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check if previously HCV positive
        prev_hcv = client.get('Previous HCV Status')
        if prev_hcv == 1:
            failures.append({
                'clue': f"Client {ccode}: Screened for Hep C on {format_date_for_display(is_date)} but previously recorded Hep C Positive"
            })

    return create_check_result(5, "C testing to previously C Positive", "MIS - Hep C", failures)


@register_rule(6)
def ccid_06_hiv_testing_to_positive(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 6: HIV testing to previously HIV Positive."""
    if not snapshot.has_mis():
        return create_check_result(6, "HIV testing to previously HIV Positive", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})
    excluded = context.get('remark_exclusion_set', set())

    failures = []
    for svc in services:
        testing = svc.get('Testing')
        if testing != 1:
            continue

        ccode = svc.get('CCode')
        is_date = svc.get('ISDate')
        if not ccode or ccode in excluded:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check if previously HIV positive
        prev_htc = client.get('Previous HTC Status')
        if prev_htc == 1:
            failures.append({
                'clue': f"Client {ccode}: Screened for HIV on {format_date_for_display(is_date)} but previously recorded HIV Positive"
            })

    return create_check_result(6, "HIV testing to previously HIV Positive", "MIS - HIV and ART", failures)


@register_rule(7)
def ccid_07_art_no_code(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 7: ART still taking but no ART Code."""
    if not snapshot.has_mis():
        return create_check_result(7, "ART still taking but no ART Code", "MIS - HIV and ART", [])

    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for ref in referrals:
        service = ref.get('Service')
        current_status = ref.get('CurrentStatus')

        if service == 2 and current_status == 1:
            art_code = ref.get('ARTCode')
            if not art_code or str(art_code).strip() == '':
                ccode = ref.get('CCode')
                failures.append({
                    'clue': f"Client {ccode}: On ART treatment but ART code is missing"
                })

    return create_check_result(7, "ART still taking but no ART Code", "MIS - HIV and ART", failures)


@register_rule(8)
def ccid_08_mmt_no_code(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 8: MMT Still taking but no MMT Code."""
    if not snapshot.has_mis():
        return create_check_result(8, "MMT Still taking but no MMT Code", "MIS - Methadone", [])

    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for ref in referrals:
        service = ref.get('Service')
        current_status = ref.get('CurrentStatus')

        if service == 1 and current_status == 1:
            mmt_code = ref.get('MMTCode')
            if not mmt_code or str(mmt_code).strip() == '':
                ccode = ref.get('CCode')
                failures.append({
                    'clue': f"Client {ccode}: On MMT treatment but MMT code is missing"
                })

    return create_check_result(8, "MMT Still taking but no MMT Code", "MIS - Methadone", failures)


@register_rule(9)
def ccid_09_demographic_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 9: Risk, Age, Gender and Township difference among tables."""
    if not snapshot.has_mis():
        return create_check_result(9, "Risk, Age, Gender and Township difference among tables", "MIS - Contact", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        ccode = svc.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Compare gender and age
        svc_gender = svc.get('Genders')
        cli_gender = client.get('Genders')
        svc_age = svc.get('Age')
        cli_age = client.get('Age')

        gender_mismatch = svc_gender is not None and cli_gender is not None and svc_gender != cli_gender

        age_mismatch = False
        if svc_age is not None and cli_age is not None:
            try:
                age_diff = abs(float(svc_age) - float(cli_age))
                age_mismatch = age_diff > 5
            except (ValueError, TypeError):
                pass

        if gender_mismatch or age_mismatch:
            failures.append({
                'clue': f"Client {ccode}: Gender/Age mismatch in Daily Service (Gender:{svc_gender}, Age:{svc_age}) vs Register (Gender:{cli_gender}, Age:{cli_age})"
            })

    return create_check_result(9, "Risk, Age, Gender and Township difference among tables", "MIS - Contact", failures)


@register_rule(10)
def ccid_10_plha_needs_screening(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 10: PLHA who need HIV/TB Screening."""
    if not snapshot.has_mis():
        return create_check_result(10, "PLHA who need HIV/TB Screening", "MIS - TB & HIV/TB", [])

    clients = snapshot.mis_data.get('01Client', [])
    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Build set of HIV-positive clients
    hiv_positive = set()

    # From client registry
    for client in clients:
        ccode = client.get('CCode')
        if not ccode:
            continue
        prev_htc = client.get('Previous HTC Status')
        art_status = client.get('ART Status')
        if prev_htc == 1 or art_status == 1:
            hiv_positive.add(ccode)

    # From test logs
    for log in test_logs:
        testing_for = log.get('Testing_for')
        results = log.get('Results')
        ccode = log.get('CCode')

        if ccode and is_hiv_testing_code(testing_for) and results == 1:
            hiv_positive.add(ccode)

    # Check if HIV-positive clients have HIV/TB screening
    client_screenings = defaultdict(list)
    for svc in services:
        ccode = svc.get('CCode')
        screening = svc.get('Screening', '')
        if ccode and screening:
            client_screenings[ccode].append(str(screening))

    failures = []
    for ccode in hiv_positive:
        screenings = client_screenings.get(ccode, [])
        has_hiv_tb = any('HIV/TB' in s for s in screenings)
        if not has_hiv_tb:
            failures.append({
                'clue': f'Client {ccode}: HIV positive client but no "HIV/TB" screening recorded in any visit'
            })

    return create_check_result(10, "PLHA who need HIV/TB Screening", "MIS - TB & HIV/TB", failures)


@register_rule(11)
def ccid_11_no_tb_screening(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 11: Registered but no TB screening."""
    if not snapshot.has_mis():
        return create_check_result(11, "Registered but no TB screening", "MIS - TB & HIV/TB", [])

    services = snapshot.mis_data.get('02IService', [])

    # Check screening per client
    client_screenings = defaultdict(list)
    for svc in services:
        ccode = svc.get('CCode')
        screening = svc.get('Screening', '')
        if ccode:
            client_screenings[ccode].append(str(screening).strip())

    failures = []
    for ccode, screenings in client_screenings.items():
        # Check if all screenings are blank
        has_any = any(s for s in screenings)
        if not has_any:
            failures.append({
                'clue': f"Client {ccode}: Registered but no TB screening documented in service visits"
            })

    return create_check_result(11, "Registered but no TB screening", "MIS - TB & HIV/TB", failures)


@register_rule(12)
def ccid_12_b_testing_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 12: Count of B testing in Service different with count of B testing in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(12, "Count of B testing in Service different with count of B testing in Testing & Results", "MIS - Hep B", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service tests
    service_counts = defaultdict(int)
    for svc in services:
        testing_b = svc.get('Testing_B')
        ccode = svc.get('CCode')
        if testing_b == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log tests
    test_counts = defaultdict(int)
    for log in test_logs:
        testing_for = log.get('Testing_for')
        ccode = log.get('CCode')
        if ccode and is_hbv_testing_code(testing_for):
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: Hep B tests in services ({svc_count}) !== tests in testing logs ({test_count})"
            })

    return create_check_result(12, "Count of B testing in Service different with count of B testing in Testing & Results", "MIS - Hep B", failures)


@register_rule(13)
def ccid_13_c_testing_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 13: Count of C testing in Service different with count of C testing in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(13, "Count of C testing in Service different with count of C testing inTesting & Results", "MIS - Hep C", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service tests
    service_counts = defaultdict(int)
    for svc in services:
        testing_c = svc.get('Testing_C')
        ccode = svc.get('CCode')
        if testing_c == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log tests
    test_counts = defaultdict(int)
    for log in test_logs:
        testing_for = log.get('Testing_for')
        ccode = log.get('CCode')
        if ccode and is_hcv_testing_code(testing_for):
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: Hep C tests in services ({svc_count}) !== tests in testing logs ({test_count})"
            })

    return create_check_result(13, "Count of C testing in Service different with count of C testing inTesting & Results", "MIS - Hep C", failures)


@register_rule(14)
def ccid_14_hiv_testing_count_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 14: Count of HIV testing in Service different with count of HIV testing in Testing & Results."""
    if not snapshot.has_mis():
        return create_check_result(14, "Count of HIV testing in Service different with count of HIV testing in Testing & Results", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Count service tests
    service_counts = defaultdict(int)
    for svc in services:
        testing = svc.get('Testing')
        ccode = svc.get('CCode')
        if testing == 1 and ccode:
            service_counts[ccode] += 1

    # Count test log tests
    test_counts = defaultdict(int)
    for log in test_logs:
        testing_for = log.get('Testing_for')
        ccode = log.get('CCode')
        if ccode and is_hiv_testing_code(testing_for):
            test_counts[ccode] += 1

    # Find mismatches
    all_ccodes = set(service_counts.keys()) | set(test_counts.keys())
    failures = []
    for ccode in all_ccodes:
        svc_count = service_counts.get(ccode, 0)
        test_count = test_counts.get(ccode, 0)
        if svc_count != test_count:
            failures.append({
                'clue': f"Client {ccode}: HIV tests in services ({svc_count}) !== tests in testing logs ({test_count})"
            })

    return create_check_result(14, "Count of HIV testing in Service different with count of HIV testing in Testing & Results", "MIS - HIV and ART", failures)
