"""Outreach services package.

Provides business logic for Outreach phone-to-dashboard integration:
- RecordHandlerService: Operation acceptance and validation
- SyncService: Batch coordination
"""

from .record_handler import RecordHandlerService
from .sync import SyncService

__all__ = [
    'RecordHandlerService',
    'SyncService',
]
