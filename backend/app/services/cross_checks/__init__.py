"""Cross-check validation services.

WP-05C: Implements 60 cross-check rules (CCIDs 1-71 excluding gaps) that validate
data consistency between clinical (MIS) and logistics (LMIS) systems.

Main entry point: run_all_checks()
"""

# Import engine first
from .engine import run_all_checks, run_check

# Import all rule modules to register them
# These imports trigger the @register_rule decorators
from . import mis_rules_part1
from . import mis_rules_part2
from . import mis_rules_part3
from . import reconciliation_rules

__all__ = ['run_all_checks', 'run_check']
