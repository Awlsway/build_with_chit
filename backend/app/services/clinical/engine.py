"""Clinical KPI calculation engine.

Main entry point for calculating clinical KPIs (R.No 1-98).
Phase 5 Batch 1: R.No 1-10
Phase 5 Batch 2: R.No 11-20
Phase 5 Batch 6: R.No 51-60
"""

from typing import Dict, List, Optional
from ..data_sources.snapshot import DataSnapshot
from .kpis import reach, hts, hiv_plus, hepatitis


def calculate_kpi(
    r_no: int,
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict:
    """Calculate a single KPI by R.No.

    Args:
        r_no: KPI number (1-98)
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown

    Raises:
        ValueError: If R.No is not implemented
    """
    # Dispatch to appropriate module
    # Batch 1: R.No 1-10
    if r_no == 1:
        return reach.calculate_r_no_1(snapshot, period, year)
    elif r_no == 2:
        return reach.calculate_r_no_2(snapshot, period, year)
    elif r_no == 3:
        return reach.calculate_r_no_3(snapshot, period, year)
    elif r_no == 4:
        return reach.calculate_r_no_4(snapshot, period, year)
    elif r_no == 5:
        return reach.calculate_r_no_5(snapshot, period, year)
    elif r_no == 6:
        return hts.calculate_r_no_6(snapshot, period, year)
    elif r_no == 7:
        return hts.calculate_r_no_7(snapshot, period, year)
    elif r_no == 8:
        return hts.calculate_r_no_8(snapshot, period, year)
    elif r_no == 9:
        return hts.calculate_r_no_9(snapshot, period, year)
    elif r_no == 10:
        return hts.calculate_r_no_10(snapshot, period, year)
    # Batch 2: R.No 11-20
    elif r_no == 11:
        return hiv_plus.calculate_r_no_11(snapshot, period, year)
    elif r_no == 12:
        return hiv_plus.calculate_r_no_12(snapshot, period, year)
    elif r_no == 13:
        return hiv_plus.calculate_r_no_13(snapshot, period, year)
    elif r_no == 14:
        return hiv_plus.calculate_r_no_14(snapshot, period, year)
    elif r_no == 15:
        return hiv_plus.calculate_r_no_15(snapshot, period, year)
    elif r_no == 16:
        return hiv_plus.calculate_r_no_16(snapshot, period, year)
    elif r_no == 17:
        return hiv_plus.calculate_r_no_17(snapshot, period, year)
    elif r_no == 18:
        return hiv_plus.calculate_r_no_18(snapshot, period, year)
    elif r_no == 19:
        return hiv_plus.calculate_r_no_19(snapshot, period, year)
    elif r_no == 20:
        return hiv_plus.calculate_r_no_20(snapshot, period, year)
    # Batch 6: R.No 51-60
    elif r_no == 51:
        return hepatitis.calculate_r_no_51(snapshot, period, year)
    elif r_no == 52:
        return hepatitis.calculate_r_no_52(snapshot, period, year)
    elif r_no == 53:
        return hepatitis.calculate_r_no_53(snapshot, period, year)
    elif r_no == 54:
        return hepatitis.calculate_r_no_54(snapshot, period, year)
    elif r_no == 55:
        return hepatitis.calculate_r_no_55(snapshot, period, year)
    elif r_no == 56:
        return hepatitis.calculate_r_no_56(snapshot, period, year)
    elif r_no == 57:
        return hepatitis.calculate_r_no_57(snapshot, period, year)
    elif r_no == 58:
        return hepatitis.calculate_r_no_58(snapshot, period, year)
    elif r_no == 59:
        return hepatitis.calculate_r_no_59(snapshot, period, year)
    elif r_no == 60:
        return hepatitis.calculate_r_no_60(snapshot, period, year)
    else:
        raise ValueError(f"R.No {r_no} not implemented (Batches 1-2: R.No 1-20, Batch 6: R.No 51-60)")


def calculate_batch(
    r_nos: List[int],
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate multiple KPIs.

    Args:
        r_nos: List of KPI numbers to calculate
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    results = {}
    for r_no in r_nos:
        try:
            results[r_no] = calculate_kpi(r_no, snapshot, period, year)
        except Exception as e:
            results[r_no] = {
                'error': str(e),
                'r_no': r_no
            }
    return results


def calculate_all_batch_1(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 1 KPIs (R.No 1-10).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(1, 11)), snapshot, period, year)


def calculate_all_batch_2(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 2 KPIs (R.No 11-20).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(11, 21)), snapshot, period, year)


def calculate_all_batch_6(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 6 KPIs (R.No 51-60).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(51, 61)), snapshot, period, year)
