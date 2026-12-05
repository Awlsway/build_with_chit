"""State ownership and lifecycle definitions.

Explicit ownership for memory vs persistent state following 03 Target Architecture.
"""
from enum import Enum
from typing import NamedTuple


class StateOwner(Enum):
    """State ownership boundaries."""
    DATA_SOURCE = "data_source"      # Parsed pairs, indexes, caches, cutoff
    IDENTITY = "identity"             # Sessions, permission cache
    ACCOUNTS_REPO = "accounts_repo"   # Account records
    FRONTEND = "frontend"             # Browser preferences (not authoritative)
    RESOURCES = "resources"           # Immutable catalogs, targets (EDB dropped)


class StateLifecycle(NamedTuple):
    """State lifecycle definition."""
    owner: StateOwner
    persists: bool  # True = survives restart; False = memory only
    description: str


# State ownership map
STATE_OWNERSHIP = {
    "parsed_pair": StateLifecycle(
        StateOwner.DATA_SOURCE,
        False,
        "Memory, rebuilt from configured sources. Publication/invalidation in Phase 4."
    ),
    "indexes_caches": StateLifecycle(
        StateOwner.DATA_SOURCE,
        False,
        "Memory, derived from parsed pair. Invalidated with source changes."
    ),
    "cutoff": StateLifecycle(
        StateOwner.DATA_SOURCE,
        False,
        "Memory. Manual cutoff persistence decided in Phase 4."
    ),
    "sessions": StateLifecycle(
        StateOwner.IDENTITY,
        False,
        "Memory, cleared on restart. Full policy in Phase 3."
    ),
    "permission_cache": StateLifecycle(
        StateOwner.IDENTITY,
        False,
        "Memory, invalidated per Phase 3 policy."
    ),
    "accounts": StateLifecycle(
        StateOwner.ACCOUNTS_REPO,
        True,
        "SQLite persistent store. Shared with backup."
    ),
    "browser_preferences": StateLifecycle(
        StateOwner.FRONTEND,
        False,
        "Frontend preference only. Never authoritative data."
    ),
    "catalogs": StateLifecycle(
        StateOwner.RESOURCES,
        True,
        "Immutable versioned resources. Distinct from executable KPI."
    ),
}
