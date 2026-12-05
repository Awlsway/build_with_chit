"""Clinical KPI calculation engine.

Main entry point for calculating clinical KPIs (R.No 1-98).
Phase 5 Batch 1: R.No 1-10
Phase 5 Batch 2: R.No 11-20
Phase 5 Batch 3: R.No 21-30
Phase 5 Batch 4: R.No 31-40
Phase 5 Batch 5: R.No 41-50
Phase 5 Batch 6: R.No 51-60
Phase 5 Batch 7: R.No 61-70
Phase 5 Batch 8: R.No 71-80
Phase 5 Batch 9: R.No 81-90
Phase 5 Batch 10: R.No 91-98
"""

from typing import Dict, List, Optional
from datetime import datetime
from ..data_sources.snapshot import DataSnapshot
from .kpis import reach, hts, hiv_plus, batch_03, rdt_sti, batch_05, hepatitis, batch_07, batch_08, batch_09, batch_10


def calculate_kpi(
    r_no: int,
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026,
    cutoff: Optional[datetime] = None
) -> Dict:
    """Calculate a single KPI by R.No.

    Args:
        r_no: KPI number (1-98)
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year
        cutoff: Optional cutoff date for filtering MIS data

    Returns:
        Result dict with value and breakdown

    Raises:
        ValueError: If R.No is not implemented
    """
    # Dispatch to appropriate module
    # Batch 1: R.No 1-10
    if r_no == 1:
        return reach.calculate_r_no_1(snapshot, period, year, cutoff)
    elif r_no == 2:
        return reach.calculate_r_no_2(snapshot, period, year, cutoff)
    elif r_no == 3:
        return reach.calculate_r_no_3(snapshot, period, year, cutoff)
    elif r_no == 4:
        return reach.calculate_r_no_4(snapshot, period, year, cutoff)
    elif r_no == 5:
        return reach.calculate_r_no_5(snapshot, period, year, cutoff)
    elif r_no == 6:
        return hts.calculate_r_no_6(snapshot, period, year, cutoff)
    elif r_no == 7:
        return hts.calculate_r_no_7(snapshot, period, year, cutoff)
    elif r_no == 8:
        return hts.calculate_r_no_8(snapshot, period, year, cutoff)
    elif r_no == 9:
        return hts.calculate_r_no_9(snapshot, period, year, cutoff)
    elif r_no == 10:
        return hts.calculate_r_no_10(snapshot, period, year, cutoff)
    # Batch 2: R.No 11-20
    elif r_no == 11:
        return hiv_plus.calculate_r_no_11(snapshot, period, year, cutoff)
    elif r_no == 12:
        return hiv_plus.calculate_r_no_12(snapshot, period, year, cutoff)
    elif r_no == 13:
        return hiv_plus.calculate_r_no_13(snapshot, period, year, cutoff)
    elif r_no == 14:
        return hiv_plus.calculate_r_no_14(snapshot, period, year, cutoff)
    elif r_no == 15:
        return hiv_plus.calculate_r_no_15(snapshot, period, year, cutoff)
    elif r_no == 16:
        return hiv_plus.calculate_r_no_16(snapshot, period, year, cutoff)
    elif r_no == 17:
        return hiv_plus.calculate_r_no_17(snapshot, period, year, cutoff)
    elif r_no == 18:
        return hiv_plus.calculate_r_no_18(snapshot, period, year, cutoff)
    elif r_no == 19:
        return hiv_plus.calculate_r_no_19(snapshot, period, year, cutoff)
    elif r_no == 20:
        return hiv_plus.calculate_r_no_20(snapshot, period, year, cutoff)
    # Batch 3: R.No 21-30
    elif r_no == 21:
        return batch_03.calculate_r_no_21(snapshot, period, year, cutoff)
    elif r_no == 22:
        return batch_03.calculate_r_no_22(snapshot, period, year, cutoff)
    elif r_no == 23:
        return batch_03.calculate_r_no_23(snapshot, period, year, cutoff)
    elif r_no == 24:
        return batch_03.calculate_r_no_24(snapshot, period, year, cutoff)
    elif r_no == 25:
        return batch_03.calculate_r_no_25(snapshot, period, year, cutoff)
    elif r_no == 26:
        return batch_03.calculate_r_no_26(snapshot, period, year, cutoff)
    elif r_no == 27:
        return batch_03.calculate_r_no_27(snapshot, period, year, cutoff)
    elif r_no == 28:
        return batch_03.calculate_r_no_28(snapshot, period, year, cutoff)
    elif r_no == 29:
        return batch_03.calculate_r_no_29(snapshot, period, year, cutoff)
    elif r_no == 30:
        return batch_03.calculate_r_no_30(snapshot, period, year, cutoff)
    # Batch 4: R.No 31-40
    elif r_no == 31:
        return rdt_sti.calculate_r_no_31(snapshot, period, year, cutoff)
    elif r_no == 32:
        return rdt_sti.calculate_r_no_32(snapshot, period, year, cutoff)
    elif r_no == 33:
        return rdt_sti.calculate_r_no_33(snapshot, period, year, cutoff)
    elif r_no == 34:
        return rdt_sti.calculate_r_no_34(snapshot, period, year, cutoff)
    elif r_no == 35:
        return rdt_sti.calculate_r_no_35(snapshot, period, year, cutoff)
    elif r_no == 36:
        return rdt_sti.calculate_r_no_36(snapshot, period, year, cutoff)
    elif r_no == 37:
        return rdt_sti.calculate_r_no_37(snapshot, period, year, cutoff)
    elif r_no == 38:
        return rdt_sti.calculate_r_no_38(snapshot, period, year, cutoff)
    elif r_no == 39:
        return rdt_sti.calculate_r_no_39(snapshot, period, year, cutoff)
    elif r_no == 40:
        return rdt_sti.calculate_r_no_40(snapshot, period, year, cutoff)
    # Batch 5: R.No 41-50
    elif r_no == 41:
        return batch_05.calculate_r_no_41(snapshot, period, year, cutoff)
    elif r_no == 42:
        return batch_05.calculate_r_no_42(snapshot, period, year, cutoff)
    elif r_no == 43:
        return batch_05.calculate_r_no_43(snapshot, period, year, cutoff)
    elif r_no == 44:
        return batch_05.calculate_r_no_44(snapshot, period, year, cutoff)
    elif r_no == 45:
        return batch_05.calculate_r_no_45(snapshot, period, year, cutoff)
    elif r_no == 46:
        return batch_05.calculate_r_no_46(snapshot, period, year, cutoff)
    elif r_no == 47:
        return batch_05.calculate_r_no_47(snapshot, period, year, cutoff)
    elif r_no == 48:
        return batch_05.calculate_r_no_48(snapshot, period, year, cutoff)
    elif r_no == 49:
        return batch_05.calculate_r_no_49(snapshot, period, year, cutoff)
    elif r_no == 50:
        return batch_05.calculate_r_no_50(snapshot, period, year, cutoff)
    # Batch 6: R.No 51-60
    elif r_no == 51:
        return hepatitis.calculate_r_no_51(snapshot, period, year, cutoff)
    elif r_no == 52:
        return hepatitis.calculate_r_no_52(snapshot, period, year, cutoff)
    elif r_no == 53:
        return hepatitis.calculate_r_no_53(snapshot, period, year, cutoff)
    elif r_no == 54:
        return hepatitis.calculate_r_no_54(snapshot, period, year, cutoff)
    elif r_no == 55:
        return hepatitis.calculate_r_no_55(snapshot, period, year, cutoff)
    elif r_no == 56:
        return hepatitis.calculate_r_no_56(snapshot, period, year, cutoff)
    elif r_no == 57:
        return hepatitis.calculate_r_no_57(snapshot, period, year, cutoff)
    elif r_no == 58:
        return hepatitis.calculate_r_no_58(snapshot, period, year, cutoff)
    elif r_no == 59:
        return hepatitis.calculate_r_no_59(snapshot, period, year, cutoff)
    elif r_no == 60:
        return hepatitis.calculate_r_no_60(snapshot, period, year, cutoff)
    # Batch 7: R.No 61-70
    elif r_no == 61:
        return batch_07.calculate_r_no_61(snapshot, period, year, cutoff)
    elif r_no == 62:
        return batch_07.calculate_r_no_62(snapshot, period, year, cutoff)
    elif r_no == 63:
        return batch_07.calculate_r_no_63(snapshot, period, year, cutoff)
    elif r_no == 64:
        return batch_07.calculate_r_no_64(snapshot, period, year, cutoff)
    elif r_no == 65:
        return batch_07.calculate_r_no_65(snapshot, period, year, cutoff)
    elif r_no == 66:
        return batch_07.calculate_r_no_66(snapshot, period, year, cutoff)
    elif r_no == 67:
        return batch_07.calculate_r_no_67(snapshot, period, year, cutoff)
    elif r_no == 68:
        return batch_07.calculate_r_no_68(snapshot, period, year, cutoff)
    elif r_no == 69:
        return batch_07.calculate_r_no_69(snapshot, period, year, cutoff)
    elif r_no == 70:
        return batch_07.calculate_r_no_70(snapshot, period, year, cutoff)
    # Batch 8: R.No 71-80
    elif r_no == 71:
        return batch_08.calculate_r_no_71(snapshot, period, year, cutoff)
    elif r_no == 72:
        return batch_08.calculate_r_no_72(snapshot, period, year, cutoff)
    elif r_no == 73:
        return batch_08.calculate_r_no_73(snapshot, period, year, cutoff)
    elif r_no == 74:
        return batch_08.calculate_r_no_74(snapshot, period, year, cutoff)
    elif r_no == 75:
        return batch_08.calculate_r_no_75(snapshot, period, year, cutoff)
    elif r_no == 76:
        return batch_08.calculate_r_no_76(snapshot, period, year, cutoff)
    elif r_no == 77:
        return batch_08.calculate_r_no_77(snapshot, period, year, cutoff)
    elif r_no == 78:
        return batch_08.calculate_r_no_78(snapshot, period, year, cutoff)
    elif r_no == 79:
        return batch_08.calculate_r_no_79(snapshot, period, year, cutoff)
    elif r_no == 80:
        return batch_08.calculate_r_no_80(snapshot, period, year, cutoff)
    # Batch 9: R.No 81-90
    elif r_no == 81:
        return batch_09.calculate_r_no_81(snapshot, period, year, cutoff)
    elif r_no == 82:
        return batch_09.calculate_r_no_82(snapshot, period, year, cutoff)
    elif r_no == 83:
        return batch_09.calculate_r_no_83(snapshot, period, year, cutoff)
    elif r_no == 84:
        return batch_09.calculate_r_no_84(snapshot, period, year, cutoff)
    elif r_no == 85:
        return batch_09.calculate_r_no_85(snapshot, period, year, cutoff)
    elif r_no == 86:
        return batch_09.calculate_r_no_86(snapshot, period, year, cutoff)
    elif r_no == 87:
        return batch_09.calculate_r_no_87(snapshot, period, year, cutoff)
    elif r_no == 88:
        return batch_09.calculate_r_no_88(snapshot, period, year, cutoff)
    elif r_no == 89:
        return batch_09.calculate_r_no_89(snapshot, period, year, cutoff)
    elif r_no == 90:
        return batch_09.calculate_r_no_90(snapshot, period, year, cutoff)
    # Batch 10: R.No 91-98
    elif r_no == 91:
        return batch_10.calculate_r_no_91(snapshot, period, year, cutoff)
    elif r_no == 92:
        return batch_10.calculate_r_no_92(snapshot, period, year, cutoff)
    elif r_no == 93:
        return batch_10.calculate_r_no_93(snapshot, period, year, cutoff)
    elif r_no == 94:
        return batch_10.calculate_r_no_94(snapshot, period, year, cutoff)
    elif r_no == 95:
        return batch_10.calculate_r_no_95(snapshot, period, year, cutoff)
    elif r_no == 96:
        return batch_10.calculate_r_no_96(snapshot, period, year, cutoff)
    elif r_no == 97:
        return batch_10.calculate_r_no_97(snapshot, period, year, cutoff)
    elif r_no == 98:
        return batch_10.calculate_r_no_98(snapshot, period, year, cutoff)
    else:
        raise ValueError(f"R.No {r_no} not implemented (valid range: 1-98)")


def calculate_batch(
    r_nos: List[int],
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026,
    cutoff: Optional[datetime] = None
) -> Dict[int, Dict]:
    """Calculate multiple KPIs.

    Args:
        r_nos: List of KPI numbers to calculate
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year
        cutoff: Optional cutoff date for filtering MIS data

    Returns:
        Dict mapping R.No to result dict
    """
    results = {}
    for r_no in r_nos:
        try:
            results[r_no] = calculate_kpi(r_no, snapshot, period, year, cutoff)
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


def calculate_all_batch_3(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 3 KPIs (R.No 21-30).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(21, 31)), snapshot, period, year)


def calculate_all_batch_4(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 4 KPIs (R.No 31-40).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(31, 41)), snapshot, period, year)


def calculate_all_batch_5(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 5 KPIs (R.No 41-50).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(41, 51)), snapshot, period, year)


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


def calculate_all_batch_7(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 7 KPIs (R.No 61-70).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(61, 71)), snapshot, period, year)


def calculate_all_batch_8(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 8 KPIs (R.No 71-80).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(71, 81)), snapshot, period, year)


def calculate_all_batch_9(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 9 KPIs (R.No 81-90).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(81, 91)), snapshot, period, year)


def calculate_all_batch_10(
    snapshot: DataSnapshot,
    period: str = 'annual',
    year: int = 2026
) -> Dict[int, Dict]:
    """Calculate all Batch 10 KPIs (R.No 91-98).

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Dict mapping R.No to result dict
    """
    return calculate_batch(list(range(91, 99)), snapshot, period, year)
