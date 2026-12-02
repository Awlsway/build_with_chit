"""Cross-check validation engine.

Main orchestrator for running all 60 CCID rules.
"""

from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
from ..data_sources.snapshot import DataSnapshot
from .helpers import build_client_map, build_remark_exclusion_set


# Type alias for a cross-check rule function
CrossCheckRule = Callable[[DataSnapshot, Dict[str, Any]], Dict[str, Any]]


# Registry of all cross-check rules
_RULE_REGISTRY: Dict[int, CrossCheckRule] = {}


def register_rule(ccid: int):
    """Decorator to register a cross-check rule.

    Args:
        ccid: Cross-check ID (1-71, excluding gaps)

    Returns:
        Decorator function
    """
    def decorator(func: CrossCheckRule) -> CrossCheckRule:
        _RULE_REGISTRY[ccid] = func
        return func
    return decorator


def run_all_checks(
    snapshot: DataSnapshot,
    year: int = 2026,
    period: str = 'annual',
    reconciliation_month: Optional[str] = None
) -> Dict[str, Any]:
    """Run all 60 cross-check rules.

    Args:
        snapshot: DataSnapshot with MIS and/or LMIS data
        year: Reporting year (default 2026)
        period: Reporting period ('annual', 'jan-jun', 'jul-dec')
        reconciliation_month: Optional month for CCIDs 51-63 (format: "YYYY-MM")

    Returns:
        Dict with structure:
        {
            'checks': [check_results],
            'summary': {summary_stats},
            'timestamp': ISO timestamp
        }
    """
    # Build context for all rules
    context = {
        'year': year,
        'period': period,
        'reconciliation_month': reconciliation_month,
        'client_map': {},
        'remark_exclusion_set': set()
    }

    # Pre-build client map and exclusion set if MIS data available
    if snapshot.has_mis():
        clients = snapshot.mis_data.get('01Client', [])
        test_logs = snapshot.mis_data.get('05HIV', [])
        context['client_map'] = build_client_map(clients)
        context['remark_exclusion_set'] = build_remark_exclusion_set(test_logs)

    # Run all registered checks
    check_results = []
    for ccid in sorted(_RULE_REGISTRY.keys()):
        try:
            result = _RULE_REGISTRY[ccid](snapshot, context)
            check_results.append(result)
        except Exception as e:
            # Record error but continue with other checks
            check_results.append({
                'ccid': ccid,
                'description': f'CCID {ccid}',
                'category': 'Unknown',
                'status': 'error',
                'error': str(e),
                'failureCount': 0,
                'failures': []
            })

    # Calculate summary statistics
    summary = {
        'totalChecks': len(check_results),
        'passed': sum(1 for c in check_results if c.get('status') == 'pass'),
        'failed': sum(1 for c in check_results if c.get('status') == 'fail'),
        'errors': sum(1 for c in check_results if c.get('status') == 'error'),
        'totalFailures': sum(c.get('failureCount', 0) for c in check_results)
    }

    return {
        'checks': check_results,
        'summary': summary,
        'timestamp': datetime.now().isoformat()
    }


def run_check(
    ccid: int,
    snapshot: DataSnapshot,
    year: int = 2026,
    period: str = 'annual',
    reconciliation_month: Optional[str] = None
) -> Dict[str, Any]:
    """Run a single cross-check rule by CCID.

    Args:
        ccid: Cross-check ID to run
        snapshot: DataSnapshot with MIS and/or LMIS data
        year: Reporting year
        period: Reporting period
        reconciliation_month: Optional month for MIS-LMIS reconciliation

    Returns:
        Check result dict

    Raises:
        ValueError: If CCID not registered
    """
    if ccid not in _RULE_REGISTRY:
        raise ValueError(f"CCID {ccid} not implemented")

    # Build context
    context = {
        'year': year,
        'period': period,
        'reconciliation_month': reconciliation_month,
        'client_map': {},
        'remark_exclusion_set': set()
    }

    if snapshot.has_mis():
        clients = snapshot.mis_data.get('01Client', [])
        test_logs = snapshot.mis_data.get('05HIV', [])
        context['client_map'] = build_client_map(clients)
        context['remark_exclusion_set'] = build_remark_exclusion_set(test_logs)

    return _RULE_REGISTRY[ccid](snapshot, context)


def create_check_result(
    ccid: int,
    description: str,
    category: str,
    failures: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Create a standardized check result.

    Args:
        ccid: Cross-check ID
        description: Rule description
        category: Rule category
        failures: List of failure records with 'clue' field

    Returns:
        Standardized check result dict
    """
    return {
        'ccid': ccid,
        'description': description,
        'category': category,
        'status': 'fail' if failures else 'pass',
        'failureCount': len(failures),
        'failures': failures
    }
