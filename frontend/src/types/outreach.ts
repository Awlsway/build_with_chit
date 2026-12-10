/**
 * Type definitions for Outreach Reports
 *
 * Matches backend schemas in app/schemas/outreach_reports.py
 */

// Month with encounter count
export interface MonthInfo {
  year: number;
  month: number;
  label: string;
  encounter_count: number;
}

export interface MonthsResponse {
  months: MonthInfo[];
}

// Filter options
export interface WorkerOption {
  worker_id: string;
  username: string;
  encounter_count: number;
}

export interface HotspotOption {
  hotspot_id: string;
  name: string;
  encounter_count: number;
}

export interface OptionsResponse {
  workers: WorkerOption[];
  hotspots: HotspotOption[];
}

// Report filters
export interface ReportFilters {
  year: number;
  month: number;
  worker_id?: string;
  hotspot_id?: string;
}

// Summary data
export interface TestCounts {
  positive: number;
  negative: number;
  not_performed: number;
}

export interface CommodityDistributed {
  syringe_3cc: number;
  syringe_1cc: number;
  lds: number;
  alcohol_swab: number;
  sterile_water: number;
  condom: number;
}

export interface CommodityRecollected {
  syringe_3cc: number;
  syringe_1cc: number;
  lds: number;
}

export interface Referrals {
  dic: number;
}

export interface SummaryTotals {
  encounters: number;
  hotspots: number;
  workers: number;
  tests: {
    hiv: TestCounts;
    hcv: TestCounts;
    hbv: TestCounts;
    syphilis: TestCounts;
  };
  commodities_distributed: CommodityDistributed;
  commodities_recollected: CommodityRecollected;
  referrals: Referrals;
}

export interface SummaryResponse {
  filters: ReportFilters;
  totals: SummaryTotals;
}

// Records data
export interface EncounterRecord {
  encounter_id: string;
  visit_date: string;
  worker_username: string;
  hotspot_name: string;
  client_kind?: string;
  user_type?: string;
  gender?: string;
  tests: {
    hiv?: string;
    hcv?: string;
    hbv?: string;
    syphilis?: string;
  };
  commodities_distributed: {
    '3cc'?: number;
    '1cc'?: number;
    lds?: number;
    alcohol_swab?: number;
    sterile_water?: number;
    condom?: number;
  };
  commodities_recollected: {
    syringe_3cc?: number;
    syringe_1cc?: number;
    lds?: number;
  };
  referrals: {
    dic?: number;
  };
}

export interface PaginationInfo {
  page: number;
  page_size: number;
  total_records: number;
  total_pages: number;
}

export interface RecordsResponse {
  filters: ReportFilters;
  records: EncounterRecord[];
  pagination: PaginationInfo;
}
