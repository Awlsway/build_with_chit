/**
 * Type definitions for the LAN Dashboard application.
 *
 * These types define the data structures used throughout the application,
 * particularly for API responses and component props.
 */

// Clinical KPI types
export type KPI = {
  r_no: number;
  indicator: string;
  value: number | null;
  breakdown: Record<string, Record<string, number>>;
  target?: number;
  achievement_pct?: number;
  remaining?: number;
  status?: string;
};

// Logistics types
export type LogisticsItem = {
  desID: number;
  description: string;
  combinedSoh: number;
  avgConsumption: number;
  mos: number;
  status: string;
  lots: any[];
};

export type Alert = {
  type: string;
  severity: string;
  desID: number;
  description: string;
  message: string;
};

// Cross-check types
export type Check = {
  ccid: number;
  s_no: number;
  description: string;
  category: string;
  status: string;
  failureCount: number;
};

// SOH Report types
export type SohItem = {
  desID: number;
  description: string;
  essentialName: string;
  combinedSoh: number;
  lotCount: number;
  lots: any[];
};
