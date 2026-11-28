"""Immutable data snapshot model.

A snapshot represents a point-in-time view of loaded MIS/LMIS data with
evidence and metadata. Snapshots are immutable and versioned for concurrent
access without locks.
"""
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DataSnapshot:
    """Immutable versioned snapshot of loaded data.

    Attributes:
        version: Monotonically increasing version number
        timestamp: When this snapshot was created
        mis_data: MIS tables as {canonical_name: [row_dicts]}, None if not loaded
        lmis_data: LMIS tables as {canonical_name: [row_dicts]}, None if not loaded
        mis_evidence: MIS metadata (sha256, schema, counts, warnings), None if not loaded
        lmis_evidence: LMIS metadata (sha256, schema, counts, warnings), None if not loaded
        cutoff: Cutoff state (future: WP-04D), None if not set
    """
    version: int
    timestamp: datetime
    mis_data: Optional[Dict[str, List[Dict[str, Any]]]]
    lmis_data: Optional[Dict[str, List[Dict[str, Any]]]]
    mis_evidence: Optional[Dict[str, Any]]
    lmis_evidence: Optional[Dict[str, Any]]
    cutoff: Optional[Dict[str, Any]] = None

    def has_mis(self) -> bool:
        """Check if MIS data is loaded."""
        return self.mis_data is not None

    def has_lmis(self) -> bool:
        """Check if LMIS data is loaded."""
        return self.lmis_data is not None

    def has_pair(self) -> bool:
        """Check if both MIS and LMIS are loaded."""
        return self.has_mis() and self.has_lmis()

    def is_empty(self) -> bool:
        """Check if no data is loaded."""
        return not self.has_mis() and not self.has_lmis()

    def get_mis_source_identity(self) -> Optional[str]:
        """Get MIS source identity (SHA256) if available."""
        if self.mis_evidence:
            return self.mis_evidence.get('sha256')
        return None

    def get_lmis_source_identity(self) -> Optional[str]:
        """Get LMIS source identity (SHA256) if available."""
        if self.lmis_evidence:
            return self.lmis_evidence.get('sha256')
        return None

    def get_total_row_count(self) -> int:
        """Get total row count across all loaded tables."""
        total = 0

        if self.mis_evidence and 'counts' in self.mis_evidence:
            total += sum(self.mis_evidence['counts'].values())

        if self.lmis_evidence and 'counts' in self.lmis_evidence:
            total += sum(self.lmis_evidence['counts'].values())

        return total


def create_empty_snapshot(version: int = 0) -> DataSnapshot:
    """Create an empty snapshot (no data loaded).

    Args:
        version: Version number (default 0 for initial state)

    Returns:
        Empty immutable snapshot
    """
    return DataSnapshot(
        version=version,
        timestamp=datetime.now(),
        mis_data=None,
        lmis_data=None,
        mis_evidence=None,
        lmis_evidence=None,
        cutoff=None
    )


def create_snapshot_with_pair(
    version: int,
    mis_data: Dict[str, List[Dict[str, Any]]],
    lmis_data: Dict[str, List[Dict[str, Any]]],
    mis_evidence: Dict[str, Any],
    lmis_evidence: Dict[str, Any],
    cutoff: Optional[Dict[str, Any]] = None
) -> DataSnapshot:
    """Create snapshot with both MIS and LMIS loaded.

    Args:
        version: Version number
        mis_data: MIS tables
        lmis_data: LMIS tables
        mis_evidence: MIS metadata
        lmis_evidence: LMIS metadata
        cutoff: Optional cutoff state

    Returns:
        Immutable snapshot with pair loaded
    """
    return DataSnapshot(
        version=version,
        timestamp=datetime.now(),
        mis_data=mis_data,
        lmis_data=lmis_data,
        mis_evidence=mis_evidence,
        lmis_evidence=lmis_evidence,
        cutoff=cutoff
    )


def create_snapshot_with_mis(
    version: int,
    mis_data: Dict[str, List[Dict[str, Any]]],
    mis_evidence: Dict[str, Any],
    preserve_lmis_from: Optional[DataSnapshot] = None,
    cutoff: Optional[Dict[str, Any]] = None
) -> DataSnapshot:
    """Create snapshot with MIS loaded, optionally preserving LMIS from previous.

    Args:
        version: Version number
        mis_data: MIS tables
        mis_evidence: MIS metadata
        preserve_lmis_from: Previous snapshot to preserve LMIS from
        cutoff: Optional cutoff state

    Returns:
        Immutable snapshot with MIS loaded
    """
    lmis_data = None
    lmis_evidence = None

    if preserve_lmis_from and preserve_lmis_from.has_lmis():
        lmis_data = preserve_lmis_from.lmis_data
        lmis_evidence = preserve_lmis_from.lmis_evidence

    return DataSnapshot(
        version=version,
        timestamp=datetime.now(),
        mis_data=mis_data,
        lmis_data=lmis_data,
        mis_evidence=mis_evidence,
        lmis_evidence=lmis_evidence,
        cutoff=cutoff
    )


def create_snapshot_with_lmis(
    version: int,
    lmis_data: Dict[str, List[Dict[str, Any]]],
    lmis_evidence: Dict[str, Any],
    preserve_mis_from: Optional[DataSnapshot] = None,
    cutoff: Optional[Dict[str, Any]] = None
) -> DataSnapshot:
    """Create snapshot with LMIS loaded, optionally preserving MIS from previous.

    Args:
        version: Version number
        lmis_data: LMIS tables
        lmis_evidence: LMIS metadata
        preserve_mis_from: Previous snapshot to preserve MIS from
        cutoff: Optional cutoff state

    Returns:
        Immutable snapshot with LMIS loaded
    """
    mis_data = None
    mis_evidence = None

    if preserve_mis_from and preserve_mis_from.has_mis():
        mis_data = preserve_mis_from.mis_data
        mis_evidence = preserve_mis_from.mis_evidence

    return DataSnapshot(
        version=version,
        timestamp=datetime.now(),
        mis_data=mis_data,
        lmis_data=lmis_data,
        mis_evidence=mis_evidence,
        lmis_evidence=lmis_evidence,
        cutoff=cutoff
    )
