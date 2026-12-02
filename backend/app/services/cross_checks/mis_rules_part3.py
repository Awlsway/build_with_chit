"""MIS cross-check rules (CCIDs 31-50, 64-71).

Part 3: Final MIS data quality checks.
"""

from typing import Dict, List, Any
from collections import defaultdict
from ..data_sources.snapshot import DataSnapshot
from .engine import register_rule, create_check_result
from .helpers import (
    parse_date, is_date_in_period, is_hiv_testing_code,
    format_date_for_display
)


@register_rule(31)
def ccid_31_incomplete_previous_status(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 31: Registered without full information of previous status(HIV,B,C,ART,MMT)."""
    if not snapshot.has_mis():
        return create_check_result(31, "Registered without full information of previous status(HIV,B,C,ART,MMT)", "MIS - Contact", [])

    clients = snapshot.mis_data.get('01Client', [])

    failures = []
    for client in clients:
        ccode = client.get('CCode')
        if not ccode:
            continue

        # Check required status fields
        htc = client.get('Previous HTC Status')
        hbv = client.get('Previous HBV Status')
        hcv = client.get('Previous HCV Status')
        art = client.get('ART Status')
        mmt = client.get('MMT Status')

        # Flag if any are null/undefined
        if htc is None or hbv is None or hcv is None or art is None or mmt is None:
            failures.append({
                'clue': f"Client {ccode}: Incomplete historical registry details (HTC:{htc}, HBV:{hbv}, HCV:{hcv}, ART:{art}, MMT:{mmt})"
            })

    return create_check_result(31, "Registered without full information of previous status(HIV,B,C,ART,MMT)", "MIS - Contact", failures)


@register_rule(32)
def ccid_32_pe_training_no_participants(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 32: PE training Participants different between Service and Meeting & Session."""
    if not snapshot.has_mis():
        return create_check_result(32, "PE training Participants different between Service and Meeting & Session", "MIS - Session", [])

    he_services = snapshot.mis_data.get('04HEService', [])

    failures = []
    for he in he_services:
        service = he.get('Service')
        if service != 2:  # Peer Education Training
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
                'clue': f"PE Training ID {gsid} on {format_date_for_display(gs_date)}: 0 participants recorded"
            })

    return create_check_result(32, "PE training Participants different between Service and Meeting & Session", "MIS - Session", failures)


@register_rule(33)
def ccid_33_dropout_incomplete(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 33: Drop Out information Incomplete in Referral Service."""
    if not snapshot.has_mis():
        return create_check_result(33, "Drop Out information Incomplete in Referral Service", "MIS - Refer", [])

    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for ref in referrals:
        ccode = ref.get('CCode')

        # Check if CCode is blank
        if ccode and str(ccode).strip():
            continue

        # CCode is blank, check D-columns
        blank_d_columns = []
        for key in ref.keys():
            if key.startswith('D'):
                val = ref.get(key)
                if not val or str(val).strip() == '':
                    blank_d_columns.append(key)

        if blank_d_columns:
            ssid = ref.get('SSID', '')
            failures.append({
                'clue': f"Referral {ssid}: Dropout info incomplete — CCode blank, and D-columns missing: {', '.join(blank_d_columns)}"
            })

    return create_check_result(33, "Drop Out information Incomplete in Referral Service", "MIS - Refer", failures)


@register_rule(37)
def ccid_37_dateto_not_in_year(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 37: DateTo is not within 2026."""
    if not snapshot.has_mis():
        return create_check_result(37, "DateTo is not within 2026", "MIS - Refer", [])

    referrals = snapshot.mis_data.get('03RService', [])
    year = context.get('year', 2026)

    failures = []
    for ref in referrals:
        date_to = ref.get('DateTo')
        if not date_to:
            continue

        parsed = parse_date(date_to)
        if not parsed:
            continue

        if parsed.year != year:
            ccode = ref.get('CCode')
            ssid = ref.get('SSID')
            failures.append({
                'clue': f"Client {ccode} Referral {ssid}: DateTo ({format_date_for_display(date_to)}) is not in active year {year}"
            })

    return create_check_result(37, "DateTo is not within 2026", "MIS - Refer", failures)


@register_rule(38)
def ccid_38_not_registered_in_service(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 38: Not Registered but in Service table."""
    if not snapshot.has_mis():
        return create_check_result(38, "Not Registered but in Service table", "MIS - Contact", [])

    services = snapshot.mis_data.get('02IService', [])
    client_map = context.get('client_map', {})

    failures = []
    for svc in services:
        ccode = svc.get('CCode')
        if not ccode:
            continue

        if ccode not in client_map:
            isid = svc.get('ISID')
            failures.append({
                'clue': f"Visit ID {isid}: Client Code {ccode} not found in registration table"
            })

    return create_check_result(38, "Not Registered but in Service table", "MIS - Contact", failures)


@register_rule(39)
def ccid_39_not_registered_in_testing(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 39: Not Registered but in Testing & Result table."""
    if not snapshot.has_mis():
        return create_check_result(39, "Not Registered but in Testing & Result table", "MIS - Contact", [])

    test_logs = snapshot.mis_data.get('05HIV', [])
    client_map = context.get('client_map', {})

    failures = []
    for log in test_logs:
        ccode = log.get('CCode')
        if not ccode:
            continue

        if ccode not in client_map:
            # Try to get a record ID (various possible field names)
            record_id = log.get('TID') or log.get('ID') or log.get('RecordID') or 'unknown'
            failures.append({
                'clue': f"Test ID {record_id}: Client Code {ccode} not found in registration table"
            })

    return create_check_result(39, "Not Registered but in Testing & Result table", "MIS - Contact", failures)


@register_rule(40)
def ccid_40_not_registered_in_pe(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 40: Not Registered but in PE table."""
    if not snapshot.has_mis():
        return create_check_result(40, "Not Registered but in PE table", "MIS - Contact", [])

    pe_logs = snapshot.mis_data.get('PE', [])
    client_map = context.get('client_map', {})

    failures = []
    for pe in pe_logs:
        pe_code = pe.get('PECode')
        if not pe_code:
            continue

        if pe_code not in client_map:
            failures.append({
                'clue': f"PE Code {pe_code} in active PEs list not found in registration table"
            })

    return create_check_result(40, "Not Registered but in PE table", "MIS - Contact", failures)


@register_rule(41)
def ccid_41_not_registered_in_icg(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 41: Not Registered but in ICG table."""
    if not snapshot.has_mis():
        return create_check_result(41, "Not Registered but in ICG table", "MIS - Contact", [])

    icg_logs = snapshot.mis_data.get('ICG', [])
    client_map = context.get('client_map', {})

    failures = []
    for icg in icg_logs:
        icg_code = icg.get('ICGCode')
        if not icg_code:
            continue

        if icg_code not in client_map:
            failures.append({
                'clue': f"ICG Code {icg_code} in active ICG members list not found in registration table"
            })

    return create_check_result(41, "Not Registered but in ICG table", "MIS - Contact", failures)


@register_rule(42)
def ccid_42_recollected_higher_than_distributed(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 42: Recollected is higher than Distributed."""
    if not snapshot.has_mis():
        return create_check_result(42, "Recollected is higher than Distributed", "MIS - Distribution", [])

    services = snapshot.mis_data.get('02IService', [])

    # Aggregate per client
    client_totals = defaultdict(lambda: {'distributed': 0.0, 'returned': 0.0})

    for svc in services:
        ccode = svc.get('CCode')
        if not ccode:
            continue

        # Sum distributed
        dist_total = 0.0
        for field in ['NSDist_3cc', 'NSDist_lds', 'NSD 1cc', 'NSD_1cc']:
            val = svc.get(field, 0)
            try:
                dist_total += float(val)
            except (ValueError, TypeError):
                pass

        # Sum returned
        ret_total = 0.0
        for field in ['NSReturn_3cc', 'NSReturn_lds', 'NR 1cc', 'NR_1cc']:
            val = svc.get(field, 0)
            try:
                ret_total += float(val)
            except (ValueError, TypeError):
                pass

        client_totals[ccode]['distributed'] += dist_total
        client_totals[ccode]['returned'] += ret_total

    failures = []
    for ccode, totals in client_totals.items():
        if totals['returned'] > totals['distributed']:
            failures.append({
                'clue': f"Client {ccode}: Total recollected ({totals['returned']}) > total distributed ({totals['distributed']})"
            })

    return create_check_result(42, "Recollected is higher than Distributed", "MIS - Distribution", failures)


@register_rule(48)
def ccid_48_cbs_tested_not_in_log(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 48: Different between CBS tested count in Testing and CBS testing by date."""
    if not snapshot.has_mis():
        return create_check_result(48, "Different between CBS tested count in Testing and CBS testing by date", "MIS - CBS", [])

    test_logs = snapshot.mis_data.get('05HIV', [])
    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])

    # Build set of CCodes from CBS testing
    cbs_ccodes = set()
    for cbs in cbs_testing:
        # Handle both CCode and Ccode variants
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        if ccode:
            cbs_ccodes.add(ccode)

    failures = []
    for log in test_logs:
        cbs_flag = log.get('cbs')
        if cbs_flag != 1:
            continue

        ccode = log.get('CCode')
        if not ccode:
            continue

        if ccode not in cbs_ccodes:
            failures.append({
                'clue': f"Client {ccode}: HIV test log has CBS = 1, but no corresponding community testing log entry exists"
            })

    return create_check_result(48, "Different between CBS tested count in Testing and CBS testing by date", "MIS - CBS", failures)


@register_rule(49)
def ccid_49_no_pe_data(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 49: No Data Entry in PE table."""
    if not snapshot.has_mis():
        return create_check_result(49, "No Data Entry in PE table", "MIS - Peer", [])

    pe_logs = snapshot.mis_data.get('PE', [])

    failures = []
    if len(pe_logs) == 0:
        failures.append({
            'clue': "PE table is empty — no Peer Educator records have been entered"
        })

    return create_check_result(49, "No Data Entry in PE table", "MIS - Peer", failures)


@register_rule(50)
def ccid_50_no_icg_data(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 50: No Data Entry in ICG table."""
    if not snapshot.has_mis():
        return create_check_result(50, "No Data Entry in ICG table", "MIS - ICG", [])

    icg_logs = snapshot.mis_data.get('ICG', [])

    failures = []
    if len(icg_logs) == 0:
        failures.append({
            'clue': "ICG table is empty — no ICG records have been entered"
        })

    return create_check_result(50, "No Data Entry in ICG table", "MIS - ICG", failures)


@register_rule(64)
def ccid_64_tb_refer_no_investigation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 64: Refer for HIV-TB or TB but no CXR/Sputum."""
    if not snapshot.has_mis():
        return create_check_result(64, "Refer for HIV-TB or TB but no CXR/Sputum", "MIS - Refer", [])

    referrals = snapshot.mis_data.get('03RService', [])

    failures = []
    for ref in referrals:
        service = ref.get('Service')
        if service not in [4, 5]:  # TB or HIV/TB
            continue

        cxr = ref.get('CXR')
        sputum = ref.get('Sputum')

        # Flag if both are not true/checked
        if cxr != True and sputum != True:
            ccode = ref.get('CCode')
            date_fr = ref.get('DateFr')
            failures.append({
                'clue': f"Client {ccode}: Referred for TB/HIV-TB on {format_date_for_display(date_fr)} but CXR and Sputum are both unchecked"
            })

    return create_check_result(64, "Refer for HIV-TB or TB but no CXR/Sputum", "MIS - Refer", failures)


@register_rule(65)
def ccid_65_cbs_test_not_flagged(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 65: CBS test recorded but 05HIV.cbs not flagged."""
    if not snapshot.has_mis():
        return create_check_result(65, "CBS test recorded but 05HIV.cbs not flagged", "MIS - CBS", [])

    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Build map of CCode -> cbs flag from test logs (case-insensitive)
    test_log_cbs = {}
    for log in test_logs:
        ccode = log.get('CCode')
        cbs_flag = log.get('cbs')
        if ccode:
            test_log_cbs[ccode.upper()] = cbs_flag

    failures = []
    for cbs in cbs_testing:
        # Handle both CCode and Ccode variants
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        if not ccode:
            continue

        cbs_test_date = cbs.get('CBS_Test_Date')

        # Check if 05HIV has cbs = 1
        cbs_flag = test_log_cbs.get(ccode.upper())
        if cbs_flag != 1:
            failures.append({
                'clue': f"Client {ccode}: CBS test recorded on {format_date_for_display(cbs_test_date)} in 34CBS_testing but 05HIV.cbs is not marked as 1"
            })

    return create_check_result(65, "CBS test recorded but 05HIV.cbs not flagged", "MIS - CBS", failures)


@register_rule(66)
def ccid_66_duplicate_cbs_records(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 66: Duplicate CBS testing records."""
    if not snapshot.has_mis():
        return create_check_result(66, "Duplicate CBS testing records", "MIS - CBS", [])

    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])

    # Group by CCode + CBS_Test_Date
    groups = defaultdict(list)
    for cbs in cbs_testing:
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        test_date = cbs.get('CBS_Test_Date')

        if not ccode or not test_date:
            continue

        date_str = format_date_for_display(test_date)
        key = (ccode.upper(), date_str)
        groups[key].append(cbs)

    failures = []
    for (ccode, date_str), records in groups.items():
        if len(records) > 1:
            failures.append({
                'clue': f"Client {ccode}: Duplicate CBS test record on {date_str} ({len(records)} entries)"
            })

    return create_check_result(66, "Duplicate CBS testing records", "MIS - CBS", failures)


@register_rule(67)
def ccid_67_cbs_date_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 67: Date mismatch between CBS testing and 05HIV."""
    if not snapshot.has_mis():
        return create_check_result(67, "Date mismatch between CBS testing and 05HIV", "MIS - CBS", [])

    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])
    test_logs = snapshot.mis_data.get('05HIV', [])

    # Build map of CCode -> Testing Date from HIV logs
    hiv_dates = {}
    for log in test_logs:
        ccode = log.get('CCode')
        testing_date = parse_date(log.get('Testing Date'))
        if ccode and testing_date:
            hiv_dates[ccode.upper()] = testing_date

    failures = []
    for cbs in cbs_testing:
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        if not ccode:
            continue

        cbs_test_date = parse_date(cbs.get('CBS_Test_Date'))
        if not cbs_test_date:
            continue

        hiv_date = hiv_dates.get(ccode.upper())
        if not hiv_date:
            continue

        # Check if dates differ by more than 1 day
        diff_days = abs((cbs_test_date - hiv_date).days)
        if diff_days > 1:
            failures.append({
                'clue': f"Client {ccode}: CBS test date ({format_date_for_display(cbs_test_date)}) differs from 05HIV test date ({format_date_for_display(hiv_date)})"
            })

    return create_check_result(67, "Date mismatch between CBS testing and 05HIV", "MIS - CBS", failures)


@register_rule(68)
def ccid_68_cbs_demographic_mismatch(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 68: Demographic mismatch between CBS testing and client registry."""
    if not snapshot.has_mis():
        return create_check_result(68, "Demographic mismatch between CBS testing and client registry", "MIS - CBS", [])

    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])
    client_map = context.get('client_map', {})

    failures = []
    for cbs in cbs_testing:
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Compare demographics
        mismatches = []

        cbs_age = cbs.get('Age')
        client_age = client.get('Age')
        if cbs_age != client_age:
            mismatches.append(f"Age(CBS={cbs_age}, Reg={client_age})")

        cbs_gender = cbs.get('Gender')
        client_gender = client.get('Genders')
        if cbs_gender != client_gender:
            mismatches.append(f"Gender(CBS={cbs_gender}, Reg={client_gender})")

        cbs_township = cbs.get('Township')
        client_township = client.get('Township')
        if cbs_township != client_township:
            mismatches.append(f"Township(CBS={cbs_township}, Reg={client_township})")

        if mismatches:
            failures.append({
                'clue': f"Client {ccode}: {', '.join(mismatches)}"
            })

    return create_check_result(68, "Demographic mismatch between CBS testing and client registry", "MIS - CBS", failures)


@register_rule(69)
def ccid_69_cbs_tester_validation(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 69: CBS tester code validation."""
    if not snapshot.has_mis():
        return create_check_result(69, "CBS tester code validation", "MIS - CBS", [])

    cbs_testing = snapshot.mis_data.get('34CBS_testing', [])
    cbs_testers = snapshot.mis_data.get('35CBS_tester', [])

    # Build tester map
    tester_map = {}
    for tester in cbs_testers:
        code = tester.get('CBS_tester_code')
        if code:
            tester_map[code] = tester

    failures = []
    for cbs in cbs_testing:
        ccode = cbs.get('CCode') or cbs.get('Ccode')
        tester_code = cbs.get('TesterCode')

        # Missing tester code
        if not tester_code or str(tester_code).strip() == '':
            failures.append({
                'clue': f"Client {ccode}: CBS tester code is missing/blank"
            })
            continue

        # Check if exists in registry
        tester = tester_map.get(tester_code)
        if not tester:
            failures.append({
                'clue': f"Client {ccode}: CBS tester code '{tester_code}' not found in tester registry"
            })
            continue

        # Check if active
        active = tester.get('Active')
        if active != 1:
            tester_name = tester.get('Name', 'Unknown')
            failures.append({
                'clue': f"Client {ccode}: CBS tester '{tester_code}' ({tester_name}) is not active (Active={active})"
            })

    return create_check_result(69, "CBS tester code validation", "MIS - CBS", failures)


@register_rule(70)
def ccid_70_hiv_positive_already_known(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 70: HIV positive result for client already known HIV-positive."""
    if not snapshot.has_mis():
        return create_check_result(70, "HIV positive result for client already known HIV-positive", "MIS - HIV and ART", [])

    test_logs = snapshot.mis_data.get('05HIV', [])
    client_map = context.get('client_map', {})
    excluded = context.get('remark_exclusion_set', set())

    # Build prior positive dates map
    prior_positive = {}
    for log in test_logs:
        ccode = log.get('CCode')
        testing_for = log.get('Testing_for')
        results = log.get('Results')
        testing_date = parse_date(log.get('Testing Date'))

        if not ccode or ccode in excluded:
            continue

        if is_hiv_testing_code(testing_for) and results == 1 and testing_date:
            if ccode not in prior_positive or testing_date < prior_positive[ccode]:
                prior_positive[ccode] = testing_date

    failures = []
    for log in test_logs:
        ccode = log.get('CCode')
        testing_for = log.get('Testing_for')
        results = log.get('Results')
        testing_date = parse_date(log.get('Testing Date'))

        if not ccode or ccode in excluded:
            continue

        # Check if this is a positive result
        if not (is_hiv_testing_code(testing_for) and results == 1):
            continue

        if not testing_date:
            continue

        # Check if already known positive
        was_known_positive = False
        source = None

        # Check client registry
        client = client_map.get(ccode)
        if client and client.get('Previous HTC Status') == 1:
            was_known_positive = True
            source = "Previous HTC Status = 1 at registration"

        # Check prior test results
        if ccode in prior_positive:
            prior_date = prior_positive[ccode]
            if prior_date < testing_date:
                was_known_positive = True
                source = f"earlier positive result on {format_date_for_display(prior_date)}"

        if was_known_positive:
            failures.append({
                'clue': f"Client {ccode}: HIV-positive result on {format_date_for_display(testing_date)} (Testing_for={testing_for}) but already known HIV-positive ({source})"
            })

    return create_check_result(70, "HIV positive result for client already known HIV-positive", "MIS - HIV and ART", failures)


@register_rule(71)
def ccid_71_repeated_hiv_not_marked_nap(snapshot: DataSnapshot, context: Dict[str, Any]) -> Dict[str, Any]:
    """CCID 71: Repeated HIV testing not marked as NAP retesting."""
    if not snapshot.has_mis():
        return create_check_result(71, "Repeated HIV testing not marked as NAP retesting", "MIS - HIV and ART", [])

    services = snapshot.mis_data.get('02IService', [])
    year = context.get('year', 2026)
    period = context.get('period', 'annual')

    # Group by CCode where Testing = 1 and within period
    client_tests = defaultdict(list)
    for svc in services:
        testing = svc.get('Testing')
        if testing != 1:
            continue

        ccode = svc.get('CCode')
        is_date = parse_date(svc.get('ISDate'))
        retesting_nap = svc.get('Retesting NAP')

        if not ccode or not is_date:
            continue

        if not is_date_in_period(is_date, year, period):
            continue

        client_tests[ccode].append({
            'date': is_date,
            'retesting_nap': retesting_nap,
            'isdate_str': format_date_for_display(is_date)
        })

    failures = []
    for ccode, tests in client_tests.items():
        if len(tests) < 2:
            continue

        # Sort by date
        tests.sort(key=lambda x: x['date'])

        # First test can have Retesting NAP = 0/blank (acceptable)
        # All later tests MUST have Retesting NAP = 1
        invalid_dates = []
        for i in range(1, len(tests)):
            if tests[i]['retesting_nap'] != 1:
                invalid_dates.append(tests[i]['isdate_str'])

        if invalid_dates:
            first_date = tests[0]['isdate_str']
            failures.append({
                'clue': f"Client {ccode}: first HIV testing row on {first_date}; later HIV testing row(s) not marked as NAP retesting: {', '.join(invalid_dates)}"
            })

    return create_check_result(71, "Repeated HIV testing not marked as NAP retesting", "MIS - HIV and ART", failures)
