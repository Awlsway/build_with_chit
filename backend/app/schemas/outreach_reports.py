"""Pydantic schemas for Outreach reporting APIs.

Request and response models for privacy-safe Outreach reports.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date


class MonthInfo(BaseModel):
    """Month with encounter count."""
    year: int
    month: int = Field(ge=1, le=12)
    label: str
    encounter_count: int


class MonthsResponse(BaseModel):
    """Available months response."""
    months: List[MonthInfo]


class WorkerOption(BaseModel):
    """Worker filter option."""
    worker_id: str
    username: str
    encounter_count: int


class HotspotOption(BaseModel):
    """Hotspot filter option."""
    hotspot_id: str
    name: str
    encounter_count: int


class OptionsResponse(BaseModel):
    """Filter options response."""
    workers: List[WorkerOption]
    hotspots: List[HotspotOption]


class ReportFilters(BaseModel):
    """Report filter parameters."""
    year: int
    month: int = Field(ge=1, le=12)
    worker_id: Optional[str] = None
    hotspot_id: Optional[str] = None


class TestCounts(BaseModel):
    """Test result counts."""
    positive: int
    negative: int
    not_performed: int


class CommodityDistributed(BaseModel):
    """Distributed commodity counts."""
    syringe_3cc: int
    syringe_1cc: int
    lds: int
    alcohol_swab: int
    sterile_water: int
    condom: int


class CommodityRecollected(BaseModel):
    """Recollected commodity counts."""
    syringe_3cc: int
    syringe_1cc: int
    lds: int


class Referrals(BaseModel):
    """Referral counts."""
    dic: int


class SummaryTotals(BaseModel):
    """Summary totals."""
    encounters: int
    hotspots: int
    workers: int
    tests: dict  # Test name -> TestCounts dict
    commodities_distributed: CommodityDistributed
    commodities_recollected: CommodityRecollected
    referrals: Referrals


class SummaryResponse(BaseModel):
    """Summary report response."""
    filters: ReportFilters
    totals: SummaryTotals


class TestResult(BaseModel):
    """Single test result."""
    test: str
    result: str


class EncounterDistributions(BaseModel):
    """Commodity distributions for an encounter."""
    syringe_3cc: int = Field(alias='3cc')
    syringe_1cc: int = Field(alias='1cc')
    lds: int
    alcohol_swab: int
    sterile_water: int
    condom: int

    class Config:
        populate_by_name = True


class EncounterRecord(BaseModel):
    """Privacy-safe encounter record.

    Excludes: client_code, remark, latitude, longitude, device_id
    """
    encounter_id: str
    visit_date: date
    worker_username: str
    hotspot_name: str
    client_kind: Optional[str]
    user_type: Optional[str]
    gender: Optional[str]
    tests: dict  # Test results dict
    commodities_distributed: dict
    commodities_recollected: dict
    referrals: dict


class PaginationInfo(BaseModel):
    """Pagination metadata."""
    page: int
    page_size: int
    total_records: int
    total_pages: int


class RecordsResponse(BaseModel):
    """Paginated encounter records response."""
    filters: ReportFilters
    records: List[EncounterRecord]
    pagination: PaginationInfo


class StorageStatus(BaseModel):
    """Storage status information."""
    initialized: bool
    schema_version: int
    database_size_mb: float
    wal_enabled: bool


class DeviceStats(BaseModel):
    """Device statistics."""
    total: int
    active: int
    pending_bootstrap: int
    revoked: int


class SyncStats(BaseModel):
    """Synchronization statistics."""
    total_operations: int
    total_batches: int
    last_sync_at: Optional[str]


class WorkerStats(BaseModel):
    """Worker statistics."""
    total: int
    confirmed: int
    provisional: int


class EncounterStats(BaseModel):
    """Encounter statistics."""
    total: int
    current_month: int


class StatusResponse(BaseModel):
    """Operational status response."""
    storage: StorageStatus
    devices: DeviceStats
    sync: SyncStats
    workers: WorkerStats
    encounters: EncounterStats


class AuditEvent(BaseModel):
    """Audit log event."""
    id: int
    event_type: str
    actor: str
    device_id: Optional[str]
    worker_id: Optional[str]
    occurred_at: str
    details: dict


class AuditResponse(BaseModel):
    """Audit log response."""
    events: List[AuditEvent]
    total: int
