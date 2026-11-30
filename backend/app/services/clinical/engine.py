"""Clinical KPI calculation engine.

Main entry point for calculating clinical KPIs (R.No 1-98).
Phase 5 Batch 1: R.No 1-10
"""

from typing import Dict, List, Optional
from ..data_sources.snapshot import DataSnapshot
from .kpis import reach, hts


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
    else:
        raise ValueError(f"R.No {r_no} not implemented in Batch 1 (R.No 1-10)")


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
