import { KPIMetric, CrossCheckResult, DashboardData, ReportingPeriod, TargetMetric } from "../src/types";
import { KPI_TARGET_MAP, DEFAULT_TARGETS } from "./targets";

export const HIV_TESTING_CODES = new Set<number>([1, 3, 5, 7, 12, 15, 16, 18]);

export function isHivTestingCode(value: unknown): boolean {
  return HIV_TESTING_CODES.has(Number(value));
}

export function computeDashboardMetrics(
  tables: any,
  lmisTables?: any,
  fileName = "Simulated Database",
  uploadDate = new Date().toISOString(),
  period: ReportingPeriod = 'annual',
  dateRange?: { start: Date; end: Date },
  crossCheckFailureLimit: number | null = 10,
  reconciliationMonth?: string
): DashboardData {
  let resolvedLmisTables = lmisTables;
  let resolvedFileName = fileName;
  let resolvedUploadDate = uploadDate;

  if (typeof lmisTables === "string") {
    resolvedLmisTables = undefined;
    resolvedFileName = lmisTables;
    resolvedUploadDate = fileName;
  }

  // Period configuration
  const periodMonthRanges: Record<ReportingPeriod, [number, number]> = {
    'jan-jun': [0, 5],
    'jul-dec': [6, 11],
    'annual': [0, 11],
  };
  const [startMonth, endMonth] = periodMonthRanges[period];
  const targetColumn = period === 'jan-jun' ? 'janToJun' as const : period === 'jul-dec' ? 'julToDec' as const : 'total2026' as const;
  const normalizeTownship = (value: any) => String(value || "").trim().toLowerCase().replace(/\s+/g, " ");
  const targetAliasMap: Record<string, string> = {
    "kyaukse and adjacent area": "Kyaukse",
    "nansang": "Namsang",
    "chanayethazan": "Chanayetharzan",
  };
  const targetTownships = new Map(DEFAULT_TARGETS.map(t => [normalizeTownship(t.township), t.township]));
  const normalizeTargetTownship = (value: any) => {
    const normalized = normalizeTownship(value);
    return targetAliasMap[normalized] || targetTownships.get(normalized);
  };
  const resolveCoverageTownships = () => {
    const rows = tables["25towns"] || [];
    const coverage = rows
      .map((row: any) => normalizeTargetTownship(row.State_Region || row.Township || row.Town))
      .filter(Boolean) as string[];
    const uniqueCoverage = Array.from(new Set(coverage));
    return uniqueCoverage.length ? uniqueCoverage : [DEFAULT_TARGETS[0]?.township || "Monywa"];
  };
  const coveredTownships = resolveCoverageTownships();
  const coverageSet = new Set(coveredTownships.map(normalizeTownship));
  const sourceTargets = DEFAULT_TARGETS.filter(t => coverageSet.has(normalizeTownship(t.township)));
  const targetTownshipLabel = coveredTownships.join(", ");
  const activeTargets = Array.from(
    sourceTargets.reduce((byNo, target) => {
      const existing = byNo.get(target.no);
      if (!existing) {
        byNo.set(target.no, {
          ...target,
          township: targetTownshipLabel,
          dimTownship: targetTownshipLabel,
        });
      } else {
        existing.janToJun += target.janToJun;
        existing.julToDec += target.julToDec;
        existing.total2026 += target.total2026;
      }
      return byNo;
    }, new Map<number, TargetMetric>()).values()
  ).sort((a, b) => a.no - b.no);
  const findTarget = (no: number) => activeTargets.find(t => t.no === no);

  // Legacy aggregate KPIs — filtered from targetMap sent to frontend
  const LEGACY_AGGREGATE_IDS = new Set([
    "reach", "test_hiv_new", "test_hiv_old", "test_hiv_total",
    "test_hbv", "test_hcv", "test_sti", "rdt_syphilis", "pos_hiv",
    "pos_hbv", "pos_hcv", "pos_syphilis", "refer_art", "refer_hiv_tb",
    "refer_tb", "rcvd_art"
  ]);

  // Aggregate target rows — sums per-risk-group target rows
  const AGGREGATE_TARGET_ROWS: Record<string, number[]> = {
    "reach": [1, 3, 4, 5],
    "test_hiv_new": [14, 15, 16, 17],
    "test_hiv_total": [6, 7, 8, 9],
    "pos_hiv": [10, 11, 12, 13],
    "refer_art": [22, 23, 24, 25],
    "rcvd_art": [26, 27, 28, 29],
    "rdt_syphilis": [30, 31, 32, 33],
    "pos_syphilis": [34, 35, 36, 37],
    "test_sti": [38, 39, 40, 41],
    "test_hbv": [42, 43, 44, 45],
    "pos_hbv": [46, 47, 48, 49],
    "test_hcv": [54, 55, 56, 57],
    "pos_hcv": [58, 59, 60, 61],
    "refer_tb": [64, 65, 66, 67],
    "refer_hiv_tb": [72, 73, 74, 75],
  };

  const clients = tables["01Client"] || [];
  const services = tables["02IService"] || [];
  const referrals = tables["03RService"] || [];
  const heSessions = tables["04HEService"] || [];
  const testLogs = tables["05HIV"] || [];
  const peLog = tables["PE"] || [];
  const icgLog = tables["ICG"] || [];
  const pseaLog = tables["PSEA"] || [];
  const cbsTesting = tables["34CBS_testing"] || [];
  const cbsTesters = tables["35CBS_tester"] || [];

  // Index client details for fast O(1) lookups
  const clientMap = new Map<string, any>();
  clients.forEach((c: any) => {
    if (c.CCode) {
      clientMap.set(c.CCode, c);
    }
  });

  // Reporting range filter based on selected period
  const isDateInPeriod = (date: any) => {
    if (!date) return false;
    const d = new Date(date);
    if (dateRange) {
      return d >= dateRange.start && d <= dateRange.end;
    }
    return d.getFullYear() === 2026 && d.getMonth() >= startMonth && d.getMonth() <= endMonth;
  };

  const getClientDemo = (ccode: string) => {
    const cl = clientMap.get(ccode);
    if (!cl) {
      return { gender: "Other", ageGroup: "Unknown", servicePoint: "Unknown", riskGroup: "Unknown", township: "Unknown" };
    }
    const gender = cl.Genders === 1 ? "Male" : (cl.Genders === 2 ? "Female" : "Other");
    const ageGroup = cl.Age < 25 ? "<25" : "25 & above";
    const servicePoint = cl.SPoint === 1 ? "Outreach" : (cl.SPoint === 2 ? "DIC" : "Unknown");

    let riskGroup = "Other";
    if (cl.Risk1 === 1) riskGroup = "PWID";
    else if (cl.Risk1 === 2) riskGroup = "PWUD";

    return { gender, ageGroup, servicePoint, riskGroup, township: cl.Township || "Monywa" };
  };

  // Helper to initialize KPI structure
  const createKPI = (id: string, name: string, category: string): KPIMetric => {
    let targetVal: number | undefined;

    const aggRows = AGGREGATE_TARGET_ROWS[id];
    if (aggRows) {
      targetVal = aggRows.reduce((sum, no) => {
        const t = findTarget(no);
        return sum + (t ? t[targetColumn] : 0);
      }, 0);
    } else {
      const targetNo = KPI_TARGET_MAP[id];
      if (targetNo !== undefined) {
        const targetObj = findTarget(targetNo);
        targetVal = targetObj ? targetObj[targetColumn] : undefined;
      }
    }

    return {
      id, name, category, value: 0, target: targetVal,
      breakdown: {
        gender: { Male: 0, Female: 0, Other: 0 },
        ageGroup: { "<25": 0, "25 & above": 0, Unknown: 0 },
        servicePoint: { Outreach: 0, DIC: 0, Unknown: 0 },
        riskGroup: { PWID: 0, PWUD: 0, Other: 0 },
      },
    };
  };

  // ────────────────────────────────────────────────────────────
  // KPI SLOTS — All 98 target rows (R.No 1–98)
  // ────────────────────────────────────────────────────────────

  const kpis: Record<string, KPIMetric> = {};

  // Helper: create KPI and register in kpis map
  const reg = (id: string, name: string, category: string) => {
    kpis[id] = createKPI(id, name, category);
  };

  // --- R.No 1-79: Per-risk-group KPIs (19 categories × 4 groups) ---
  const RISK_BASES = [
    { base: "reach",      cat: "Reach",        name: "Reach" },
    { base: "hts",         cat: "HTS",           name: "HIV Testing" },
    { base: "pos_hiv",     cat: "HIV(+)",        name: "HIV Reactive" },
    { base: "new_hts",     cat: "new HTS",       name: "New HIV Testing" },
    { base: "pos_hiv_new", cat: "new (+)",       name: "New HIV Reactive" },
    { base: "refer_art",   cat: "ART refer",      name: "ART Referral" },
    { base: "rcvd_art",    cat: "ART received",   name: "ART Received" },
    { base: "rdt",         cat: "RDT",            name: "Syphilis RDT" },
    { base: "pos_syphilis",cat: "RDT (+)",        name: "Syphilis Reactive" },
    { base: "sti_treated", cat: "STI",            name: "STI Treated" },
    { base: "test_hbv",    cat: "HBV test",       name: "HBV Test" },
    { base: "pos_hbv",     cat: "HBV (+)",        name: "HBV Reactive" },
    { base: "vacc_complete",cat: "HBV vaccinated",name: "HBV Vaccinated" },
    { base: "test_hcv",    cat: "HCV test",       name: "HCV Test" },
    { base: "pos_hcv",     cat: "HCV(+)",         name: "HCV Reactive" },
    { base: "refer_tb",    cat: "TB refer",       name: "TB Referral" },
    { base: "rcvd_tb",     cat: "TB treat",       name: "TB Received" },
    { base: "refer_hiv_tb",cat: "HIV-TB refer",   name: "HIV-TB Referral" },
    { base: "rcvd_hiv_tb", cat: "HIV-TB treat",   name: "HIV-TB Received" },
  ];
  const SUFFIXES = ["pwid", "pwud", "other", "ovp"];
  const SUFFIX_LABELS = ["PWID", "PWUD", "Other", "OVP"];
  RISK_BASES.forEach(b => {
    SUFFIXES.forEach((sfx, i) => {
      reg(`${b.base}_${sfx}`, `${b.name} (${SUFFIX_LABELS[i]})`, b.cat);
    });
  });

  // Single-row special KPIs
  reg("new_reach_pwid", "New Reach (PWID)", "New Reach");                           // R.No 2
  reg("refer_hcv", "HCV Referral", "HCV refer");                                   // R.No 62
  reg("rcvd_hcv", "HCV Treatment Received", "HCV treat");                          // R.No 63

  // --- R.No 80-98: Single-row indicators ---
  reg("ns_distribute", "Needle-Syringe Distributed", "NS distribute");             // R.No 80
  reg("ns_return", "Needle-Syringe Returned", "NS return");                         // R.No 81
  reg("condom_total", "Condoms Distributed", "Condom");                             // R.No 82
  reg("refer_mmt", "MMT Referral", "MMT");                                          // R.No 83
  reg("refer_bpn", "BPN Referral", "BPN");                                          // R.No 84
  reg("overdose_mgmt", "Overdose Management", "Overdose");                          // R.No 85
  reg("psea_train_meeting", "PSEA Training Sessions", "Training");                 // R.No 86
  reg("psea_train_part", "PSEA Training Participants", "Training");                // R.No 86
  reg("psea_aw_meeting", "PSEA Awareness Sessions", "Session");                    // R.No 87
  reg("psea_aw_part", "PSEA Awareness Participants", "Session");                   // R.No 87
  reg("ypo_supervision", "YPO Supervision", "Supervision");                        // R.No 88
  reg("he_session", "HE/IEC/BCC Sessions", "Session");                               // R.No 89
  reg("pe_training", "PE Trainings Conducted", "Training");                         // R.No 90
  reg("pe_active", "Active Peer Educators", "Active PE");                           // R.No 91
  reg("icg_meeting", "ICG Sessions Conducted", "Session");                          // R.No 92
  reg("icg_members", "ICG Active Members", "Member");                               // R.No 93
  reg("art_mmt", "Clients on ART + MMT", "ART+MMT");                                // R.No 94
  reg("co_hiv_tb", "HIV-TB Co-infection", "HIV-TB");                                // R.No 95
  reg("co_hiv_hbv", "HIV-HBV Co-infection", "HIV-HBV");                             // R.No 96
  reg("co_hiv_hcv", "HIV-HCV Co-infection", "HIV-HCV");                             // R.No 97
  reg("co_hiv_hbv_hcv", "HIV-HBV-HCV Co-infection", "HIV-HBV-HCV");                 // R.No 98

  // Legacy aggregate KPIs (backward compat for dashboard)
  reg("reach", "Prevention Reach", "Reach");
  reg("test_hiv_new", "HIV Screening (New)", "Test");
  reg("test_hiv_old", "HIV Screening (Old)", "Test");
  reg("test_hiv_total", "HIV Screening (Total)", "Test");
  reg("test_hbv", "Hepatitis B Screening (BT)", "Test");
  reg("test_hcv", "Hepatitis C Screening (CT)", "Test");
  reg("test_sti", "STI Treatment Received", "Received");
  reg("rdt_syphilis", "Syphilis RDT", "RDT");
  reg("pos_hiv", "HIV Positive / Reactive", "Pos");
  reg("pos_hbv", "Hepatitis B Positive", "Pos");
  reg("pos_hcv", "Hepatitis C Positive", "Pos");
  reg("pos_syphilis", "Syphilis Positive", "Pos");
  reg("refer_art", "ART Referral", "Refer");
  reg("refer_hiv_tb", "HIV-TB Referral", "Refer");
  reg("refer_tb", "TB Referral", "Refer");
  reg("rcvd_art", "ART Treatment Received", "Received");
  reg("rcvd_mmt", "MMT Treatment Received", "Received");
  reg("rcvd_hiv_tb", "HIV-TB Treatment Received", "Received");
  reg("rcvd_tb", "TB Treatment Received", "Received");
  reg("rcvd_hcv", "Hepatitis C Treatment Received", "Received");
  reg("rcvd_sti", "STI Treatment Received", "Received");
  reg("vacc_dose1", "Hep B Vaccine - 1st Dose", "Vaccine");
  reg("vacc_dose2", "Hep B Vaccine - 2nd Dose", "Vaccine");
  reg("vacc_dose3", "Hep B Vaccine - 3rd Dose", "Vaccine");
  reg("icg_groups", "ICG Active Groups", "ICG");
  reg("nsd_ord", "Needle Syringe Dist. (Ord)", "NSD");
  reg("nsd_lds", "Needle Syringe Dist. (LDS)", "NSD");
  reg("nsr_ord", "Needle Syringe Return (Ord)", "NSR");
  reg("nsr_lds", "Needle Syringe Return (LDS)", "NSR");

  // ────────────────────────────────────────────────────────────
  // BREAKDOWN HELPERS
  // ────────────────────────────────────────────────────────────

  const addBreakdown = (kpiId: string, ccode: string) => {
    const kpi = kpis[kpiId];
    if (!kpi) return;
    kpi.value += 1;
    const demo = getClientDemo(ccode);

    if (demo.gender === "Male" || demo.gender === "Female" || demo.gender === "Other") {
      kpi.breakdown.gender[demo.gender] += 1;
    }
    if (demo.ageGroup === "<25" || demo.ageGroup === "25 & above" || demo.ageGroup === "Unknown") {
      kpi.breakdown.ageGroup[demo.ageGroup] += 1;
    }
    if (demo.servicePoint === "Outreach" || demo.servicePoint === "DIC" || demo.servicePoint === "Unknown") {
      kpi.breakdown.servicePoint[demo.servicePoint] += 1;
    }

    const rg = demo.riskGroup;
    if (rg) {
      if (!kpi.breakdown.riskGroup[rg]) kpi.breakdown.riskGroup[rg] = 0;
      kpi.breakdown.riskGroup[rg] += 1;
    }
  };

  // Add to risk-group-specific KPI based on client Risk1:
  // Risk1=1 → _pwid, Risk1=2 → _pwud, else → _other
  const addRiskBreakdown = (baseId: string, ccode: string) => {
    const cl = clientMap.get(ccode);
    if (!cl) { addBreakdown(`${baseId}_other`, ccode); return; }
    const suffix = cl.Risk1 === 1 ? "pwid" : cl.Risk1 === 2 ? "pwud" : "other";
    addBreakdown(`${baseId}_${suffix}`, ccode);
  };

  // ────────────────────────────────────────────────────────────
  // CALCULATION RULES
  // ────────────────────────────────────────────────────────────

  // R.No 1-5: Prevention Reach (by risk group) — filtered by registration date within period
  clients.forEach((c: any) => {
    if (!isDateInPeriod(c.RDate)) return;
    addRiskBreakdown("reach", c.CCode);
    // R.No 2: New Reach — CCode starts with '2026' AND Risk1=1
    if (c.Risk1 === 1 && c.CCode && String(c.CCode).startsWith("2026")) {
      addBreakdown("new_reach_pwid", c.CCode);
    }
  });

  // R.No 6-9: HTS — first HIV test (excl NAP retests), per risk group
  const hivTestsFiltered = services
    .filter((s: any) => s.Testing === 1 && s["Retesting NAP"] !== 1 && isDateInPeriod(s.ISDate))
    .sort((a: any, b: any) => new Date(a.ISDate).getTime() - new Date(b.ISDate).getTime());

  const firstHivTestMap = new Map<string, any>();
  hivTestsFiltered.forEach((s: any) => {
    if (!firstHivTestMap.has(s.CCode)) {
      firstHivTestMap.set(s.CCode, s);
    }
  });

  firstHivTestMap.forEach((s: any) => {
    // R.No 14-17: new HTS (excl GF retests too)
    if (s["Retesting GF"] !== 1) addRiskBreakdown("new_hts", s.CCode);
    // R.No 6-9: HTS total (incl GF retests)
    addRiskBreakdown("hts", s.CCode);
    // Legacy: old/new/total
    if (s["Retesting GF"] === 1) addBreakdown("test_hiv_old", s.CCode);
    addBreakdown("test_hiv_total", s.CCode);
  });

  // R.No 42-45: HBV test, R.No 54-57: HCV test, R.No 50-53: HBV vaccinated
  // R.No 38-41: STI Treatment (Syphilis_Tx), R.No 85: Overdose, R.No 80: NS distribute, R.No 81: NS return, R.No 82: Condom
  services.forEach((s: any) => {
    if (!isDateInPeriod(s.ISDate)) return;

    if (s.Testing_B === 1) addRiskBreakdown("test_hbv", s.CCode);
    if (s.Testing_C === 1) addRiskBreakdown("test_hcv", s.CCode);
    if (s.Syphilis_Tx === 1) addBreakdown("test_sti", s.CCode);
    if (s.Syphilis_Tx === 1) addRiskBreakdown("sti_treated", s.CCode);

    // R.No 50-53: HBV vaccinated = only 3rd dose counts
    if (s["Third Time Vacc"] === 1) addRiskBreakdown("vacc_complete", s.CCode);

    // Legacy dose tracking (internal use only)
    if (s["First Time Vacc"] === 1) addBreakdown("vacc_dose1", s.CCode);
    if (s["Second Time Vacc"] === 1) addBreakdown("vacc_dose2", s.CCode);
    if (s["Third Time Vacc"] === 1) addBreakdown("vacc_dose3", s.CCode);

    if (s.PHC === 4) addBreakdown("overdose_mgmt", s.CCode);

    // R.No 82: Condom from 02IService only
    if (s.Condom > 0) kpis["condom_total"].value += s.Condom;

    // R.No 80, 81: Combined NS distribute & return
    const totalDist = (s.NSDist_3cc || 0) + (s["NSD 1cc"] || 0) + (s.NSDist_lds || 0);
    const totalRet = (s.NSReturn_3cc || 0) + (s["NR 1cc"] || 0) + (s.NSReturn_lds || 0);
    kpis["ns_distribute"].value += totalDist;
    kpis["ns_return"].value += totalRet;

    // Legacy NS breakdown
    kpis["nsd_ord"].value += (s.NSDist_3cc || 0) + (s["NSD 1cc"] || 0);
    kpis["nsd_lds"].value += s.NSDist_lds || 0;
    kpis["nsr_ord"].value += (s.NSReturn_3cc || 0) + (s["NR 1cc"] || 0);
    kpis["nsr_lds"].value += s.NSReturn_lds || 0;

    if (s.Syphilis_Tx === 1) addBreakdown("rcvd_sti", s.CCode);
  });

  // R.No 10-13: HIV(+), R.No 18-21: new (+), R.No 30-33: RDT, R.No 34-37: RDT(+)
  testLogs.forEach((t: any) => {
    if (!isDateInPeriod(t["Testing Date"])) return;

    // R.No 30-33: RDT (any Testing_for > 10)
    if (t.Testing_for > 10) addRiskBreakdown("rdt", t.CCode);

    if (t.Results === 1) {
      // R.No 10-13: HIV(+) — no NAP exclusion (revised spec)
      if (isHivTestingCode(t.Testing_for)) addRiskBreakdown("pos_hiv", t.CCode);
      // R.No 18-21: new (+) excl GF retests only (no NAP filter)
      if (isHivTestingCode(t.Testing_for) && t["Retesting GF"] !== 1) addRiskBreakdown("pos_hiv_new", t.CCode);
      else if (t.Testing_for === 2) addRiskBreakdown("pos_hbv", t.CCode);
      else if (t.Testing_for === 4) addRiskBreakdown("pos_hcv", t.CCode);
      else if (t.Testing_for === 11) addRiskBreakdown("pos_syphilis", t.CCode);

      // Legacy pos_* KPIs
      if (isHivTestingCode(t.Testing_for)) addBreakdown("pos_hiv", t.CCode);
      else if (t.Testing_for === 2) addBreakdown("pos_hbv", t.CCode);
      else if (t.Testing_for === 4) addBreakdown("pos_hcv", t.CCode);
      else if (t.Testing_for === 11) addBreakdown("pos_syphilis", t.CCode);
    }
  });

  // R.No 22-25: ART refer, R.No 64-67: TB refer, R.No 72-75: HIV-TB refer,
  // R.No 62: HCV refer (PWID only), R.No 83: MMT, R.No 84: BPN
  // R.No 26-29: ART received, R.No 68-71: TB treat, R.No 76-79: HIV-TB treat,
  // R.No 63: HCV treat (PWID only)
  // Distinct (CCode, Service, DateFr) dedup for Refer KPIs —
  // prevents double-counting when same client is referred for the same service on the same date
  const referUnique = new Set<string>();
  // Distinct (CCode, Service, TreatmentDate) dedup for Received KPIs —
  // prevents double-counting when same client has duplicate rows for the same service on the same date
  const receivedUnique = new Set<string>();
  referrals.forEach((r: any) => {
    if (r.DateFr && isDateInPeriod(r.DateFr)) {
      // Dedup: same client + same service + same referral date = duplicate
      const dedupKey = `${r.CCode}|${r.Service}|${r.DateFr}`;
      if (referUnique.has(dedupKey)) return;
      referUnique.add(dedupKey);

      if (r.Service === 2) addRiskBreakdown("refer_art", r.CCode);
      else if (r.Service === 5) addRiskBreakdown("refer_hiv_tb", r.CCode);
      else if (r.Service === 4) addRiskBreakdown("refer_tb", r.CCode);
      else if (r.Service === 15) {
        const isPwid = clientMap.get(r.CCode)?.Risk1 === 1;
        if (isPwid) addBreakdown("refer_hcv", r.CCode);
      }
      else if (r.Service === 1) addBreakdown("refer_mmt", r.CCode);
      else if (r.Service === 18) addBreakdown("refer_bpn", r.CCode);

      // Legacy refer KPIs
      if (r.Service === 2) addBreakdown("refer_art", r.CCode);
      else if (r.Service === 5) addBreakdown("refer_hiv_tb", r.CCode);
      else if (r.Service === 4) addBreakdown("refer_tb", r.CCode);
    }
    if (r.TreatmentDate && isDateInPeriod(r.TreatmentDate)) {
      // Dedup: same client + same service + same treatment date = duplicate
      const dedupKey = `${r.CCode}|${r.Service}|${r.TreatmentDate}`;
      if (receivedUnique.has(dedupKey)) return;
      receivedUnique.add(dedupKey);

      if (r.Service === 2) addRiskBreakdown("rcvd_art", r.CCode);
      else if (r.Service === 5) addRiskBreakdown("rcvd_hiv_tb", r.CCode);
      else if (r.Service === 4) addRiskBreakdown("rcvd_tb", r.CCode);
      else if (r.Service === 15) {
        const isPwid = clientMap.get(r.CCode)?.Risk1 === 1;
        if (isPwid) addBreakdown("rcvd_hcv", r.CCode);
      }
      else if (r.Service === 1) addBreakdown("rcvd_mmt", r.CCode);

      // Legacy rcvd KPIs
      if (r.Service === 2) addBreakdown("rcvd_art", r.CCode);
      else if (r.Service === 5) addBreakdown("rcvd_hiv_tb", r.CCode);
      else if (r.Service === 4) addBreakdown("rcvd_tb", r.CCode);
    }
  });

  // R.No 86-90, 92: HE/PSEA/PE/ICG/YPO sessions
  heSessions.forEach((h: any) => {
    if (!isDateInPeriod(h.GSDate)) return;

    // R.No 89: HE Session (Service=1) — NO condom addition here
    if (h.Service === 1) kpis["he_session"].value += 1;
    // R.No 90: PE Training (Service=2)
    if (h.Service === 2) kpis["pe_training"].value += 1;
    // R.No 92: ICG Session (Service=6)
    if (h.Service === 6) kpis["icg_meeting"].value += 1;
    // R.No 86: PSEA Training (Service=12)
    if (h.Service === 12) {
      kpis["psea_train_meeting"].value += 1;
      kpis["psea_train_part"].value += (h.Male || 0) + (h.Female || 0);
    }
    // R.No 88: YPO Supervision (Service=17)
    if (h.Service === 17) kpis["ypo_supervision"].value += 1;
    // R.No 87: PSEA Session (Service=18)
    if (h.Service === 18) {
      kpis["psea_aw_meeting"].value += 1;
      kpis["psea_aw_part"].value += (h.Male || 0) + (h.Female || 0);
    }
  });

  // R.No 93: ICG Members — last month only
  const isDateInLastMonth = (date: any) => {
    if (!date) return false;
    const d = new Date(date);
    if (dateRange) {
      return d >= dateRange.start && d <= dateRange.end;
    }
    return d.getFullYear() === 2026 && d.getMonth() >= endMonth; // Last month of period
  };
  const uniqueIcgMembers = new Set<string>();
  icgLog.forEach((i: any) => {
    if (i.Status === 1 && isDateInLastMonth(i.ReportingDate)) {
      if (i.ICGCode) uniqueIcgMembers.add(i.ICGCode);
    }
  });
  kpis["icg_members"].value = uniqueIcgMembers.size;

  // R.No 91: Active PE — last month only (May-Jun 2026)
  const uniqueActivePEs = new Set<string>();
  peLog.forEach((p: any) => {
    if (p.Status === 1 && isDateInLastMonth(p.ReportingDate)) {
      uniqueActivePEs.add(p.PECode);
    }
  });
  kpis["pe_active"].value = uniqueActivePEs.size;

  // R.No 94: ART+MMT — clients currently taking both
  const artClients = new Set<string>();
  const mmtClients = new Set<string>();
  referrals.forEach((r: any) => {
    if (r.TreatmentDate && isDateInPeriod(r.TreatmentDate)) {
      if (r.Service === 2) artClients.add(r.CCode);
      if (r.Service === 1) mmtClients.add(r.CCode);
    }
  });
  let artMmtCount = 0;
  artClients.forEach(cc => { if (mmtClients.has(cc)) artMmtCount++; });
  kpis["art_mmt"].value = artMmtCount;

  // R.No 95-98: Coinfections
  referrals.forEach((r: any) => {
    if (r.Service === 5 && r.TreatmentDate && isDateInPeriod(r.TreatmentDate)) {
      addBreakdown("co_hiv_tb", r.CCode);
    }
  });

  clients.forEach((c: any) => {
    const tests = testLogs.filter((t: any) => t.CCode === c.CCode && isDateInPeriod(t["Testing Date"]));
    const isHivPos = c["Previous HTC Status"] === 1 || tests.some((t: any) => isHivTestingCode(t.Testing_for) && t.Results === 1);
    const isHbvPos = c["Previous HBV Status"] === 1 || tests.some((t: any) => t.Testing_for === 2 && t.Results === 1);
    const isHcvPos = c["Previous HCV Status"] === 1 || tests.some((t: any) => t.Testing_for === 4 && t.Results === 1);

    if (isHivPos && isHbvPos) addBreakdown("co_hiv_hbv", c.CCode);
    if (isHivPos && isHcvPos) addBreakdown("co_hiv_hcv", c.CCode);
    if (isHivPos && isHbvPos && isHcvPos) addBreakdown("co_hiv_hbv_hcv", c.CCode);
  });

  // ────────────────────────────────────────────────────────────
  // OVP COMPUTATION: OVP = PWUD + Other for each risk-group category
  // ────────────────────────────────────────────────────────────
  RISK_BASES.forEach(b => {
    const pwudVal = kpis[`${b.base}_pwud`]?.value || 0;
    const otherVal = kpis[`${b.base}_other`]?.value || 0;
    if (kpis[`${b.base}_ovp`]) kpis[`${b.base}_ovp`].value = pwudVal + otherVal;
  });

  // ────────────────────────────────────────────────────────────
  // LEGACY AGGREGATE COMPUTATION (for backward compat on dashboard)
  // ────────────────────────────────────────────────────────────
  const sumVal = (...ids: string[]) => ids.reduce((s, id) => s + (kpis[id]?.value || 0), 0);

  // Merge breakdowns from risk-specific KPIs into aggregate KPI
  const mergeBreakdowns = (...ids: string[]) => {
    const merged: KPIMetric['breakdown'] = {
      gender: { Male: 0, Female: 0, Other: 0 },
      ageGroup: { '<25': 0, '25 & above': 0, Unknown: 0 },
      servicePoint: { Outreach: 0, DIC: 0, Unknown: 0 },
      riskGroup: {},
    };
    ids.forEach(id => {
      const k = kpis[id];
      if (!k) return;
      merged.gender.Male += k.breakdown.gender.Male;
      merged.gender.Female += k.breakdown.gender.Female;
      merged.gender.Other += k.breakdown.gender.Other;
      merged.ageGroup['<25'] += k.breakdown.ageGroup['<25'];
      merged.ageGroup['25 & above'] += k.breakdown.ageGroup['25 & above'];
      merged.ageGroup.Unknown += k.breakdown.ageGroup.Unknown;
      merged.servicePoint.Outreach += k.breakdown.servicePoint.Outreach;
      merged.servicePoint.DIC += k.breakdown.servicePoint.DIC;
      merged.servicePoint.Unknown += k.breakdown.servicePoint.Unknown;
      Object.entries(k.breakdown.riskGroup).forEach(([rg, count]) => {
        merged.riskGroup[rg] = (merged.riskGroup[rg] || 0) + count;
      });
    });
    return merged;
  };

  if (kpis["reach"]) {
    kpis["reach"].value = sumVal("reach_pwid", "reach_pwud", "reach_other");
    kpis["reach"].breakdown = mergeBreakdowns("reach_pwid", "reach_pwud", "reach_other");
  }
  if (kpis["test_hiv_new"]) kpis["test_hiv_new"].value = sumVal("new_hts_pwid", "new_hts_pwud", "new_hts_other");
  if (kpis["test_hiv_total"]) kpis["test_hiv_total"].value = sumVal("hts_pwid", "hts_pwud", "hts_other");
  if (kpis["test_hbv"]) kpis["test_hbv"].value = sumVal("test_hbv_pwid", "test_hbv_pwud", "test_hbv_other");
  if (kpis["test_hcv"]) kpis["test_hcv"].value = sumVal("test_hcv_pwid", "test_hcv_pwud", "test_hcv_other");
  if (kpis["test_sti"]) kpis["test_sti"].value = sumVal("sti_treated_pwid", "sti_treated_pwud", "sti_treated_other");
  if (kpis["rdt_syphilis"]) kpis["rdt_syphilis"].value = sumVal("rdt_pwid", "rdt_pwud", "rdt_other");
  if (kpis["pos_hiv"]) kpis["pos_hiv"].value = sumVal("pos_hiv_pwid", "pos_hiv_pwud", "pos_hiv_other");
  if (kpis["pos_hbv"]) kpis["pos_hbv"].value = sumVal("pos_hbv_pwid", "pos_hbv_pwud", "pos_hbv_other");
  if (kpis["pos_hcv"]) kpis["pos_hcv"].value = sumVal("pos_hcv_pwid", "pos_hcv_pwud", "pos_hcv_other");
  if (kpis["pos_syphilis"]) kpis["pos_syphilis"].value = sumVal("pos_syphilis_pwid", "pos_syphilis_pwud", "pos_syphilis_other");
  if (kpis["refer_art"]) kpis["refer_art"].value = sumVal("refer_art_pwid", "refer_art_pwud", "refer_art_other");
  if (kpis["refer_hiv_tb"]) kpis["refer_hiv_tb"].value = sumVal("refer_hiv_tb_pwid", "refer_hiv_tb_pwud", "refer_hiv_tb_other");
  if (kpis["refer_tb"]) kpis["refer_tb"].value = sumVal("refer_tb_pwid", "refer_tb_pwud", "refer_tb_other");
  if (kpis["rcvd_art"]) kpis["rcvd_art"].value = sumVal("rcvd_art_pwid", "rcvd_art_pwud", "rcvd_art_other");

  Object.values(kpis).forEach(k => {
    if (k.target && k.target > 0) {
      k.achievementRate = Math.round((k.value / k.target) * 100);
    }
  });

  // ==========================================
  // DATA QUALITY CROSS-CHECKING SYSTEM
  // ==========================================

  const crossChecks: CrossCheckResult[] = [];

  const addCrossCheck = (
    ccid: number, description: string, category: string,
    tables: string, columns: string, logic: string, aggregate: string,
    failures: string[]
  ) => {
    crossChecks.push({
      ccid, description, category, tables, columns, logic, aggregate,
      count: failures.length,
      status: failures.length === 0 ? "Pass" : "Fail",
      failures: crossCheckFailureLimit === null
        ? [...failures]
        : failures.slice(0, Math.max(0, crossCheckFailureLimit)),
    });
  };

  // ==========================================
  // DATA QUALITY CROSS-CHECKING SYSTEM (FULL LEDGER)
  // ==========================================

  // CC 1: Registration vs Earliest Service Date Mismatch
  const cc1Failures: string[] = [];
  clients.forEach((c: any) => {
    if (!c.RDate) return;
    const clientServices = services.filter((s: any) => s.CCode === c.CCode);
    if (clientServices.length === 0) return;
    const earliestService = clientServices.reduce((earliest: any, current: any) => {
      if (!earliest || !earliest.ISDate) return current;
      return new Date(current.ISDate) < new Date(earliest.ISDate) ? current : earliest;
    }, null);
    if (earliestService) {
      const regTime = new Date(c.RDate).getTime();
      const serviceTime = new Date(earliestService.ISDate).getTime();
      if (Math.abs(regTime - serviceTime) > 24 * 60 * 60 * 1000) {
        cc1Failures.push(`Client ${c.CCode}: Reg Date (${new Date(c.RDate).toLocaleDateString()}) vs Service Date (${new Date(earliestService.ISDate).toLocaleDateString()})`);
      }
    }
  });
  addCrossCheck(1, "Not get Service at Registered Date", "Contact", "01Client, 02IService", "RDate, ISDate", "Earliest service date different from RDate", "MIN(ISDate) vs RDate grouped by CCode", cc1Failures);

  // CC 2: No Condom Distributed across all service visits
  const cc2Failures: string[] = [];
  const clientCondomTotal = new Map<string, number>();
  services.forEach((s: any) => {
    const ccode = s.CCode;
    if (!ccode) return;
    clientCondomTotal.set(ccode, (clientCondomTotal.get(ccode) || 0) + (s.Condom || 0));
  });
  clientCondomTotal.forEach((total, ccode) => {
    if (total === 0) {
      cc2Failures.push(`Client ${ccode}: Total condom distributed across all visits is 0`);
    }
  });
  addCrossCheck(2, "No Condom Distributed", "Distribution", "02IService", "Condom, CCode", "Client received service but total condom distributed is 0", "SUM(Condom) grouped by CCode", cc2Failures);

  // CC 3: PWID client received service but 0 syringes distributed
  const cc3Failures: string[] = [];
  const clientNSTotal = new Map<string, number>();
  services.forEach((s: any) => {
    if (s.Risk1 !== 1) return; // PWID only
    const ccode = s.CCode;
    if (!ccode) return;
    const totalNS = (s.NSDist_3cc || 0) + (s.NSDist_lds || 0) + (s["NSD 1cc"] || 0);
    clientNSTotal.set(ccode, (clientNSTotal.get(ccode) || 0) + totalNS);
  });
  clientNSTotal.forEach((total, ccode) => {
    if (total === 0) {
      cc3Failures.push(`Client ${ccode}: PWID client received service but total syringes distributed is 0`);
    }
  });
  addCrossCheck(3, "No NS(3cc,1cc,LDS) Distributed", "Distribution", "02IService", "NSDist_3cc, NSDist_lds, NSD 1cc, CCode, Risk1", "PWID client received service but total syringes distributed is 0", "SUM(NS) grouped by CCode", cc3Failures);

  // CC 4: Hep B test administered to previously positive/vaccinated client
  const cc4Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Testing_B === 1) {
      const cl = clientMap.get(s.CCode);
      if (cl && cl["Previous HBV Status"] === 1) {
        cc4Failures.push(`Client ${s.CCode}: Screened for Hep B on ${new Date(s.ISDate).toLocaleDateString()} but previously recorded Hep B Positive`);
      }
    }
  });
  addCrossCheck(4, "B testing to previously B Positive or Vaccinated", "Hep B", "01Client, 02IService", "Previous HBV Status, Testing_B", "Tested for Hep B again despite being Positive/Vaccinated", "Join on CCode", cc4Failures);

  // CC 5: Hep C test administered to previously positive client
  const cc5Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Testing_C === 1) {
      const cl = clientMap.get(s.CCode);
      if (cl && cl["Previous HCV Status"] === 1) {
        cc5Failures.push(`Client ${s.CCode}: Screened for Hep C on ${new Date(s.ISDate).toLocaleDateString()} but previously recorded Hep C Positive`);
      }
    }
  });
  addCrossCheck(5, "C testing to previously C Positive", "Hep C", "01Client, 02IService", "Previous HCV Status, Testing_C", "Tested for Hep C again despite being Positive", "Join on CCode", cc5Failures);

  // CC 6: HIV test administered to previously positive client
  const cc6Failures: string[] = [];
  // Exclude clients whose 05HIV Remark starts with 'H'
  const cc6Excluded = new Set<string>();
  testLogs.forEach((t: any) => {
    const remark = t.Remark;
    if (remark && String(remark).trim().toUpperCase().startsWith("H") && t.CCode) {
      cc6Excluded.add(t.CCode);
    }
  });
  services.forEach((s: any) => {
    if (s.Testing === 1 && !cc6Excluded.has(s.CCode)) {
      const cl = clientMap.get(s.CCode);
      if (cl && cl["Previous HTC Status"] === 1) {
        cc6Failures.push(`Client ${s.CCode}: Screened for HIV on ${new Date(s.ISDate).toLocaleDateString()} but previously recorded HIV Positive`);
      }
    }
  });
  addCrossCheck(6, "HIV testing to previously HIV Positive", "HIV and ART", "01Client, 02IService, 05HIV", "Previous HTC Status, Testing, Remark", "Tested for HIV again despite being HIV Positive (excludes clients with Remark starting with H in 05HIV)", "Join on CCode filtered by Remark exclusion", cc6Failures);

  // CC 7: On ART but no ART Code
  const cc7Failures: string[] = [];
  referrals.forEach((r: any) => {
    if (r.Service === 2 && r.CurrentStatus === 1 && (!r.ARTCode || r.ARTCode.trim() === "")) {
      cc7Failures.push(`Client ${r.CCode}: On ART treatment but ART code is missing`);
    }
  });
  addCrossCheck(7, "ART still taking but no ART Code", "HIV and ART", "03RService", "CurrentStatus, ARTCode", "Client active on ART but ART Code is missing", "Row-level check", cc7Failures);

  // CC 8: On MMT but no MMT Code
  const cc8Failures: string[] = [];
  referrals.forEach((r: any) => {
    if (r.Service === 1 && r.CurrentStatus === 1 && (!r.MMTCode || r.MMTCode.trim() === "")) {
      cc8Failures.push(`Client ${r.CCode}: On MMT treatment but MMT code is missing`);
    }
  });
  addCrossCheck(8, "MMT Still taking but no MMT Code", "Methadone", "03RService", "CurrentStatus, MMTCode", "Client active on MMT but MMT Code is missing", "Row-level check", cc8Failures);

  // CC 9: Demographic inconsistencies (Gender, Age) between Register and Visits
  const cc9Failures: string[] = [];
  services.forEach((s: any) => {
    const cl = clientMap.get(s.CCode);
    if (cl) {
      if (s.Genders !== cl.Genders || Math.abs(s.Age - cl.Age) > 5) {
        cc9Failures.push(`Client ${s.CCode}: Gender/Age mismatch in Daily Service (Gender:${s.Genders}, Age:${s.Age}) vs Register (Gender:${cl.Genders}, Age:${cl.Age})`);
      }
    }
  });
  addCrossCheck(9, "Risk, Age, Gender and Township difference among tables", "Contact", "01Client, 02IService, 03RService", "Genders, Age, Township, Risk1", "Mismatched demographics across tables", "Join/Outer Merge on CCode", cc9Failures);

  // CC 10: PLHA who need HIV/TB screening
  const cc10Failures: string[] = [];
  const hivPositiveCCodes = new Set<string>();
  clients.forEach((c: any) => {
    if (c["Previous HTC Status"] === 1 || c["ART Status"] === 1) {
      if (c.CCode) hivPositiveCCodes.add(c.CCode);
    }
  });
  testLogs.forEach((t: any) => {
    if (isHivTestingCode(t.Testing_for) && t.Results === 1 && t.CCode) {
      hivPositiveCCodes.add(t.CCode);
    }
  });
  hivPositiveCCodes.forEach((ccode) => {
    const clientServices = services.filter((s: any) => s.CCode === ccode);
    const hasHivTbScreening = clientServices.some((s: any) => {
      const screening = s.Screening;
      return screening && String(screening).toUpperCase().includes("HIV/TB");
    });
    if (!hasHivTbScreening) {
      cc10Failures.push(`Client ${ccode}: HIV positive client but no "HIV/TB" screening recorded in any visit`);
    }
  });
  addCrossCheck(10, "PLHA who need HIV/TB Screening", "TB & HIV/TB", "02IService", "Screening", "HIV+ client has no visit with 'HIV/TB' in Screening column", "Per-client aggregate", cc10Failures);

  // CC 11: Registered but no TB screening
  const cc11Failures: string[] = [];
  clients.forEach((c: any) => {
    const clientServices = services.filter((s: any) => s.CCode === c.CCode);
    const hasScreened = clientServices.some((s: any) => s.Screening && s.Screening.trim() !== "");
    if (!hasScreened && clientServices.length > 0) {
      cc11Failures.push(`Client ${c.CCode}: Registered but no TB screening documented in service visits`);
    }
  });
  addCrossCheck(11, "Registered but no TB screening", "TB & HIV/TB", "01Client, 02IService", "CCode, Screening", "Registered client has never received TB screening in service history", "Group by CCode, screen count = 0", cc11Failures);

  // CC 12: Hep B Service test count differs from Testing Log
  const cc12Failures: string[] = [];
  const bServiceCounts = new Map<string, number>();
  services.forEach((s: any) => { if (s.Testing_B === 1 && s.CCode) bServiceCounts.set(s.CCode, (bServiceCounts.get(s.CCode) || 0) + 1); });
  const bTestCounts = new Map<string, number>();
  testLogs.forEach((t: any) => {
    if ([2,3,6,7,13,15,17,18].includes(t.Testing_for) && t.CCode) {
      bTestCounts.set(t.CCode, (bTestCounts.get(t.CCode) || 0) + 1);
    }
  });
  clientMap.forEach((_, ccode) => {
    const sCount = bServiceCounts.get(ccode) || 0;
    const tCount = bTestCounts.get(ccode) || 0;
    if (sCount !== tCount) {
      cc12Failures.push(`Client ${ccode}: Hep B tests in services (${sCount}) !== tests in testing logs (${tCount})`);
    }
  });
  addCrossCheck(12, "Count of B testing in Service different with count of B testing in Testing & Results", "Hep B", "02IService, 05HIV", "Testing_B, Testing_for", "Hep B test count mismatch between services and testing log", "COUNT(Testing_B = 1) vs COUNT(Testing_for in HBV combinations) grouped by CCode", cc12Failures);

  // CC 13: Hep C Service test count differs from Testing Log
  const cc13Failures: string[] = [];
  const cServiceCounts = new Map<string, number>();
  services.forEach((s: any) => { if (s.Testing_C === 1 && s.CCode) cServiceCounts.set(s.CCode, (cServiceCounts.get(s.CCode) || 0) + 1); });
  const cTestCounts = new Map<string, number>();
  testLogs.forEach((t: any) => {
    if ([4,5,6,7,14,16,17,18].includes(t.Testing_for) && t.CCode) {
      cTestCounts.set(t.CCode, (cTestCounts.get(t.CCode) || 0) + 1);
    }
  });
  clientMap.forEach((_, ccode) => {
    const sCount = cServiceCounts.get(ccode) || 0;
    const tCount = cTestCounts.get(ccode) || 0;
    if (sCount !== tCount) {
      cc13Failures.push(`Client ${ccode}: Hep C tests in services (${sCount}) !== tests in testing logs (${tCount})`);
    }
  });
  addCrossCheck(13, "Count of C testing in Service different with count of C testing inTesting & Results", "Hep C", "02IService, 05HIV", "Testing_C, Testing_for", "Hep C test count mismatch between services and testing log", "COUNT(Testing_C = 1) vs COUNT(Testing_for in HCV combinations) grouped by CCode", cc13Failures);

  // CC 14: HIV Service test count differs from Testing Log
  const cc14Failures: string[] = [];
  const hivServiceCounts = new Map<string, number>();
  services.forEach((s: any) => { if (s.Testing === 1 && s.CCode) hivServiceCounts.set(s.CCode, (hivServiceCounts.get(s.CCode) || 0) + 1); });
  const hivTestCounts = new Map<string, number>();
  testLogs.forEach((t: any) => {
    if ([1,3,5,7,12,15,16,18].includes(t.Testing_for) && t.CCode) {
      hivTestCounts.set(t.CCode, (hivTestCounts.get(t.CCode) || 0) + 1);
    }
  });
  clientMap.forEach((_, ccode) => {
    const sCount = hivServiceCounts.get(ccode) || 0;
    const tCount = hivTestCounts.get(ccode) || 0;
    if (sCount !== tCount) {
      cc14Failures.push(`Client ${ccode}: HIV tests in services (${sCount}) !== tests in testing logs (${tCount})`);
    }
  });
  addCrossCheck(14, "Count of HIV testing in Service different with count of HIV testing in Testing & Results", "HIV and ART", "02IService, 05HIV", "Testing, Testing_for", "HIV test count mismatch between services and testing log", "COUNT(Testing = 1) vs COUNT(Testing_for in HIV combinations) grouped by CCode", cc14Failures);

  // CC 16: Clients recorded as NAP repeaters in service visits
  const cc16Failures: string[] = [];
  const excludedCcodes = new Set<string>();
  testLogs.forEach((t: any) => {
    if (t.Remark && String(t.Remark).trim().toUpperCase().startsWith("H") && t.CCode) {
      excludedCcodes.add(t.CCode);
    }
  });
  const napRepeaters = new Set<string>();
  services.forEach((s: any) => {
    if (s["Retesting NAP"] === 1 && s.CCode && !excludedCcodes.has(s.CCode)) {
      napRepeaters.add(s.CCode);
    }
  });
  napRepeaters.forEach(ccode => {
    cc16Failures.push(`Client ${ccode} is recorded as a NAP Repeater`);
  });
  addCrossCheck(16, "NAP Repeater clients", "HIV and ART", "02IService, 05HIV", "Retesting NAP, CCode, Remark", "HIV tested clients recorded as NAP Repeaters (excludes clients with Remark in 05HIV)", "count of ccode filtered by Remark exclusion", cc16Failures);

  // CC 17: NAP Repeater count mismatch between services and testing log
  const cc17Failures: string[] = [];
  const napServiceRepeaters = new Map<string, number>();
  services.forEach((s: any) => { if (s["Retesting NAP"] === 1 && s.CCode) napServiceRepeaters.set(s.CCode, (napServiceRepeaters.get(s.CCode) || 0) + 1); });
  const napTestRepeaters = new Map<string, number>();
  testLogs.forEach((t: any) => { if (t["Retesting NAP"] === 1 && t.CCode) napTestRepeaters.set(t.CCode, (napTestRepeaters.get(t.CCode) || 0) + 1); });
  clientMap.forEach((_, ccode) => {
    const sCount = napServiceRepeaters.get(ccode) || 0;
    const tCount = napTestRepeaters.get(ccode) || 0;
    if (sCount !== tCount) {
      cc17Failures.push(`Client ${ccode}: NAP repeater count in services (${sCount}) !== in testing logs (${tCount})`);
    }
  });
  addCrossCheck(17, "Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results", "HIV and ART", "02IService, 05HIV", "Retesting NAP", "NAP repeater records count mismatch", "COUNT(Retesting NAP = 1) grouped by CCode", cc17Failures);

  // CC 18: GF Repeater count mismatch between services and testing log
  const cc18Failures: string[] = [];
  const gfServiceRepeaters = new Map<string, number>();
  services.forEach((s: any) => { if (s["Retesting GF"] === 1 && s.CCode) gfServiceRepeaters.set(s.CCode, (gfServiceRepeaters.get(s.CCode) || 0) + 1); });
  const gfTestRepeaters = new Map<string, number>();
  testLogs.forEach((t: any) => { if (t["Retesting GF"] === 1 && t.CCode) gfTestRepeaters.set(t.CCode, (gfTestRepeaters.get(t.CCode) || 0) + 1); });
  clientMap.forEach((_, ccode) => {
    const sCount = gfServiceRepeaters.get(ccode) || 0;
    const tCount = gfTestRepeaters.get(ccode) || 0;
    if (sCount !== tCount) {
      cc18Failures.push(`Client ${ccode}: GF repeater count in services (${sCount}) !== in testing logs (${tCount})`);
    }
  });
  addCrossCheck(18, "Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results", "HIV and ART", "02IService, 05HIV", "Retesting GF", "GF repeater records count mismatch", "COUNT(Retesting GF = 1) grouped by CCode", cc18Failures);

  // CC 19: HIV retested within 3 months
  const cc19Failures: string[] = [];
  // Exclude clients whose 05HIV Remark starts with 'H'
  const cc19Excluded = new Set<string>();
  testLogs.forEach((t: any) => {
    if (t.Remark && String(t.Remark).trim().toUpperCase().startsWith("H") && t.CCode) {
      cc19Excluded.add(t.CCode);
    }
  });
  const clientVisitsMap = new Map<string, any[]>();
  services.forEach((s: any) => {
    if (s.Testing === 1 && !cc19Excluded.has(s.CCode)) {
      if (!clientVisitsMap.has(s.CCode)) clientVisitsMap.set(s.CCode, []);
      clientVisitsMap.get(s.CCode)!.push(s);
    }
  });
  clientVisitsMap.forEach((visits, ccode) => {
    visits.sort((a, b) => new Date(a.ISDate).getTime() - new Date(b.ISDate).getTime());
    for (let i = 0; i < visits.length - 1; i++) {
      const diffTime = new Date(visits[i + 1].ISDate).getTime() - new Date(visits[i].ISDate).getTime();
      const diffDays = diffTime / (1000 * 60 * 60 * 24);
      if (diffDays < 90) {
        cc19Failures.push(`Client ${ccode}: Retested for HIV within ${Math.round(diffDays)} days (${new Date(visits[i].ISDate).toLocaleDateString()} & ${new Date(visits[i + 1].ISDate).toLocaleDateString()})`);
      }
    }
  });
  addCrossCheck(19, "HIV retested within 3 months", "HIV and ART", "02IService, 05HIV", "CCode, ISDate, Remark", "Client tested for HIV multiple times within 30-90 days (excludes clients with Remark starting with H in 05HIV)", "Date diff grouped by CCode filtered by Remark exclusion", cc19Failures);

  // CC 20: Hep B vaccination done but client has no Hep B test recorded
  const cc20Failures: string[] = [];
  const clientsVaccinated = new Set<string>();
  services.forEach((s: any) => { if (s["First Time Vacc"] === 1 && s.CCode) clientsVaccinated.add(s.CCode); });
  clientsVaccinated.forEach(ccode => {
    const hasServiceTest = services.some((s: any) => s.CCode === ccode && s.Testing_B === 1);
    const hasTestLog = testLogs.some((t: any) => t.CCode === ccode && [2,3,6,7,13,15,17,18].includes(t.Testing_for));
    if (!hasServiceTest && !hasTestLog) {
      cc20Failures.push(`Client ${ccode}: Administered 1st dose Hep B vaccine without any Hep B test in history`);
    }
  });
  addCrossCheck(20, "B is not tested but First time vaccination is done", "Hep B", "02IService", "Testing_B, First Time Vacc", "Hep B vaccination administered to client who has no Hep B test recorded in history", "Group by CCode history", cc20Failures);

  // CC 23: Hep B vaccination administered to positive client
  const cc23Failures: string[] = [];
  services.forEach((s: any) => {
    const hasVaccinated = s["First Time Vacc"] === 1 || s["Second Time Vacc"] === 1 || s["Third Time Vacc"] === 1;
    if (hasVaccinated) {
      const cl = clientMap.get(s.CCode);
      if (cl && cl["Previous HBV Status"] === 1) {
        cc23Failures.push(`Client ${s.CCode}: Received Hep B vaccination on ${new Date(s.ISDate).toLocaleDateString()} but is previously Hep B Positive`);
      }
    }
  });
  addCrossCheck(23, "Vaccination service to B Positive client", "Hep B", "01Client, 02IService", "Previous HBV Status, Vacc flags", "Hep B vaccination administered to positive client", "Join on CCode", cc23Failures);

  // CC 24: Client's HIV status is known (not 3=Unknown) but GF retesting is recorded as 0/null
  const cc24Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Testing === 1 && (s["Retesting GF"] === 0 || s["Retesting GF"] === null || s["Retesting GF"] === undefined)) {
      const cl = clientMap.get(s.CCode);
      if (cl && cl["Previous HTC Status"] !== 3 && cl["Previous HTC Status"] !== null && cl["Previous HTC Status"] !== undefined) {
        const statusLabel = cl["Previous HTC Status"] === 1 ? "Positive" : "Negative";
        cc24Failures.push(`Client ${s.CCode}: HIV status is known (${statusLabel}), but GF retesting is recorded as 0/null during test on ${new Date(s.ISDate).toLocaleDateString()}`);
      }
    }
  });
  addCrossCheck(24, "Previously HIV status is known and HIV testing done but 0 in GF Retesting", "HIV and ART", "02IService", "Retesting GF, CCode, Previous HTC Status", "Client HIV status is known (not Unknown) but GF retesting is recorded as 0/null instead of 1", "Row-level check", cc24Failures);

  // CC 25: ART referral date mismatch
  const cc25Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Ref_ART === 1) {
      const matchingRef = referrals.find((r: any) => r.CCode === s.CCode && r.Service === 2 && Math.abs(new Date(r.DateFr).getTime() - new Date(s.ISDate).getTime()) <= 24 * 60 * 60 * 1000);
      if (!matchingRef) {
        cc25Failures.push(`Client ${s.CCode}: ART referral in services on ${new Date(s.ISDate).toLocaleDateString()} has no matching referral service log entry`);
      }
    }
  });
  addCrossCheck(25, "ART refer date in Service different ART refer date in Referral Service", "HIV and ART", "02IService, 03RService", "Ref_ART, DateFr", "ART referral date in services table differs from referral service table", "Join on CCode", cc25Failures);

  // CC 26: MMT referral date mismatch
  const cc26Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Ref_MMT === 1) {
      const matchingRef = referrals.find((r: any) => r.CCode === s.CCode && r.Service === 1 && Math.abs(new Date(r.DateFr).getTime() - new Date(s.ISDate).getTime()) <= 24 * 60 * 60 * 1000);
      if (!matchingRef) {
        cc26Failures.push(`Client ${s.CCode}: MMT referral in services on ${new Date(s.ISDate).toLocaleDateString()} has no matching referral service log entry`);
      }
    }
  });
  addCrossCheck(26, "MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)", "Methadone", "02IService, 03RService", "Ref_MMT, DateFr", "MMT referral date in services table differs from referral service table", "Join on CCode", cc26Failures);

  // CC 27: TB referral date mismatch
  const cc27Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Ref_TB === 1) {
      const matchingRef = referrals.find((r: any) => r.CCode === s.CCode && r.Service === 4 && Math.abs(new Date(r.DateFr).getTime() - new Date(s.ISDate).getTime()) <= 24 * 60 * 60 * 1000);
      if (!matchingRef) {
        cc27Failures.push(`Client ${s.CCode}: TB referral in services on ${new Date(s.ISDate).toLocaleDateString()} has no matching referral service log entry`);
      }
    }
  });
  addCrossCheck(27, "TB refer date in Service is different TB refer date in Referral Service", "TB & HIV/TB", "02IService, 03RService", "Ref_TB, DateFr", "TB referral date in services table differs from referral service table", "Join on CCode", cc27Failures);

  // CC 28: HIV/TB referral date mismatch
  const cc28Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.Ref_HIV_TB === 1) {
      const matchingRef = referrals.find((r: any) => r.CCode === s.CCode && r.Service === 5 && Math.abs(new Date(r.DateFr).getTime() - new Date(s.ISDate).getTime()) <= 24 * 60 * 60 * 1000);
      if (!matchingRef) {
        cc28Failures.push(`Client ${s.CCode}: HIV/TB referral in services on ${new Date(s.ISDate).toLocaleDateString()} has no matching referral service log entry`);
      }
    }
  });
  addCrossCheck(28, "HIV/TB refer date in Service different HIV/TB refer date in Referral Service", "TB & HIV/TB", "02IService, 03RService", "Ref_HIV_TB, DateFr", "HIV/TB referral date in services table differs from referral service table", "Join on CCode", cc28Failures);

  // CC 29: Syphilis Service test count differs from Testing Log
  const cc29Failures: string[] = [];
  const syphilisServiceCounts = new Map<string, number>();
  services.forEach((s: any) => { if (s["Syphilis Testing"] === 1 && s.CCode) syphilisServiceCounts.set(s.CCode, (syphilisServiceCounts.get(s.CCode) || 0) + 1); });
  const syphilisTestCounts = new Map<string, number>();
  testLogs.forEach((t: any) => {
    if ([11,12,13,14,15,16,17,18].includes(t.Testing_for) && t.CCode) {
      syphilisTestCounts.set(t.CCode, (syphilisTestCounts.get(t.CCode) || 0) + 1);
    }
  });
  clientMap.forEach((_, ccode) => {
    const sCount = syphilisServiceCounts.get(ccode) || 0;
    const tCount = syphilisTestCounts.get(ccode) || 0;
    if (sCount !== tCount) {
      cc29Failures.push(`Client ${ccode}: Syphilis tests in services (${sCount}) !== tests in testing logs (${tCount})`);
    }
  });
  addCrossCheck(29, "Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results", "Syphilis", "02IService, 05HIV", "Syphilis Testing, Testing_for", "Compare count of Syphilis tests in services with count of Syphilis tests in testing logs", "COUNT(Syphilis Testing = 1) vs COUNT(Testing_for in Syphilis combinations) grouped by CCode", cc29Failures);

  // CC 30: HE outreach session participant count is zero
  const cc30Failures: string[] = [];
  heSessions.forEach((h: any) => {
    if (h.Service === 1 && (Number(h.Male || 0) + Number(h.Female || 0)) === 0) {
      cc30Failures.push(`HE Session ID ${h.GSID} on ${new Date(h.GSDate).toLocaleDateString()}: 0 participants recorded`);
    }
  });
  addCrossCheck(30, "HE Session Participants different between Service and Meeting & Session", "Session", "04HEService", "Male, Female, GSDate", "HE session participant counts are zero or missing", "SUM(Male) + SUM(Female) grouped by session = 0", cc30Failures);

  // CC 31: Client registered without historical status details
  const cc31Failures: string[] = [];
  clients.forEach((c: any) => {
    const htc = c["Previous HTC Status"];
    const hbv = c["Previous HBV Status"];
    const hcv = c["Previous HCV Status"];
    const art = c["ART Status"];
    const mmt = c["MMT Status"];
    if (htc === null || htc === undefined || hbv === null || hbv === undefined || hcv === null || hcv === undefined || art === null || art === undefined || mmt === null || mmt === undefined) {
      cc31Failures.push(`Client ${c.CCode}: Incomplete historical registry details (HTC:${htc}, HBV:${hbv}, HCV:${hcv}, ART:${art}, MMT:${mmt})`);
    }
  });
  addCrossCheck(31, "Registered without full information of previous status(HIV,B,C,ART,MMT)", "Contact", "01Client", "Previous HTC Status, Previous HBV Status, Previous HCV Status, ART Status, MMT Status", "Registered client has no previous status details recorded", "Row-level filter", cc31Failures);

  // CC 32: PE training session participant count is zero
  const cc32Failures: string[] = [];
  heSessions.forEach((h: any) => {
    if (h.Service === 2 && (Number(h.Male || 0) + Number(h.Female || 0)) === 0) {
      cc32Failures.push(`PE Training ID ${h.GSID} on ${new Date(h.GSDate).toLocaleDateString()}: 0 participants recorded`);
    }
  });
  addCrossCheck(32, "PE training Participants different between Service and Meeting & Session", "Session", "04HEService", "Male, Female, GSDate", "PE training participant counts are zero or missing", "SUM(Male) + SUM(Female) grouped by session = 0", cc32Failures);

  // CC 33: Drop Out information Incomplete — CCode blank AND D-columns also blank
  const cc33Failures: string[] = [];
  referrals.forEach((r: any) => {
    const ccode = r.CCode;
    if (!ccode || String(ccode).trim() === "") {
      // CCode is blank — dynamically check ALL columns starting with 'D' on this record
      const blankDColumns: string[] = [];
      for (const key of Object.keys(r)) {
        if (key.toUpperCase().startsWith("D")) {
          const val = r[key];
          if (val === null || val === undefined || String(val).trim() === "") {
            blankDColumns.push(key);
          }
        }
      }
      if (blankDColumns.length > 0) {
        cc33Failures.push(`Referral ${r.SSID}: Dropout info incomplete — CCode blank, and D-columns missing: ${blankDColumns.join(", ")}`);
      }
    }
  });
  addCrossCheck(33, "Drop Out information Incomplete in Referral Service", "Refer", "03RService", "CCode, D-columns", "CCode blank and D-columns not filled in", "Row-level check for incomplete dropout data", cc33Failures);

  // CC 37: DateTo is not within reporting year
  const cc37Failures: string[] = [];
  referrals.forEach((r: any) => {
    if (r.DateTo) {
      const d = new Date(r.DateTo);
      if (isNaN(d.getTime()) || d.getFullYear() !== 2026) {
        cc37Failures.push(`Client ${r.CCode} Referral ${r.SSID}: DateTo (${r.DateTo}) is not in active year 2026`);
      }
    }
  });
  addCrossCheck(37, "DateTo is not within 2026", "Refer", "03RService", "DateTo", "DateTo recorded is not within the active reporting year", "Row-level check", cc37Failures);

  // CC 38: Client code exists in services table but missing from master registration
  const cc38Failures: string[] = [];
  services.forEach((s: any) => {
    if (s.CCode && !clientMap.has(s.CCode)) {
      cc38Failures.push(`Visit ID ${s.ISID}: Client Code ${s.CCode} not found in registration table`);
    }
  });
  addCrossCheck(38, "Not Registered but in Service table", "Contact", "01Client, 02IService", "CCode", "Client code exists in services table but missing from master registration", "Set difference (~isin)", cc38Failures);

  // CC 39: Client code exists in testing log but missing from master registration
  const cc39Failures: string[] = [];
  testLogs.forEach((t: any) => {
    if (t.CCode && !clientMap.has(t.CCode)) {
      cc39Failures.push(`Test ID ${t.HIVrecordID || t.recordID || t.id || "N/A"}: Client Code ${t.CCode} not found in registration table`);
    }
  });
  addCrossCheck(39, "Not Registered but in Testing & Result table", "Contact", "01Client, 05HIV", "CCode", "Find client records in testing logs (05HIV) that do not exist in registration table", "Set difference (05HIV.CCode not in 01Client.CCode)", cc39Failures);

  // CC 40: PE Code in active PE list is not found in master registration
  const cc40Failures: string[] = [];
  peLog.forEach((p: any) => {
    if (p.PECode && !clientMap.has(p.PECode)) {
      cc40Failures.push(`PE Code ${p.PECode} in active PEs list not found in registration table`);
    }
  });
  addCrossCheck(40, "Not Registered but in PE table", "Contact", "01Client, PE", "CCode, PECode", "Client code exists in Peer Educator log but missing from master registration", "Set difference (~isin)", cc40Failures);

  // CC 41: ICG Code in active ICG members list is not found in master registration
  const cc41Failures: string[] = [];
  icgLog.forEach((i: any) => {
    if (i.ICGCode && !clientMap.has(i.ICGCode)) {
      cc41Failures.push(`ICG Code ${i.ICGCode} in active ICG members list not found in registration table`);
    }
  });
  addCrossCheck(41, "Not Registered but in ICG table", "Contact", "01Client, ICG", "CCode, ICGCode", "Client code exists in Support Group log but missing from master registration", "Set difference (~isin)", cc41Failures);

  // CC 42: Recollected > Distributed (per-client cumulative)
  const cc42Failures: string[] = [];
  const clientNSDist = new Map<string, number>();
  const clientNSReturn = new Map<string, number>();
  services.forEach((s: any) => {
    const ccode = s.CCode;
    if (!ccode) return;
    const dist = (s.NSDist_3cc || 0) + (s.NSDist_lds || 0) + (s["NSD 1cc"] || 0);
    const ret = (s.NSReturn_3cc || 0) + (s.NSReturn_lds || 0) + (s["NR 1cc"] || 0);
    clientNSDist.set(ccode, (clientNSDist.get(ccode) || 0) + dist);
    clientNSReturn.set(ccode, (clientNSReturn.get(ccode) || 0) + ret);
  });
  clientNSReturn.forEach((ret, ccode) => {
    const dist = clientNSDist.get(ccode) || 0;
    if (ret > dist) {
      cc42Failures.push(`Client ${ccode}: Total recollected (${ret}) > total distributed (${dist})`);
    }
  });
  addCrossCheck(42, "Recollected is higher than Distributed", "Distribution", "02IService", "NSDist_*, NSReturn_*, CCode", "Total recollected > total distributed per client across all visits", "SUM(NSReturn) vs SUM(NSDist) grouped by CCode", cc42Failures);

  // CC 48: CBS positive/reactive in testing log but missing from CBS logs
  const cc48Failures: string[] = [];
  testLogs.forEach((t: any) => {
    if (t.cbs === 1 && t.CCode) {
      const hasCbsRecord = cbsTesting.some((c: any) => c.CCode === t.CCode || c.Ccode === t.CCode);
      if (!hasCbsRecord) {
        cc48Failures.push(`Client ${t.CCode}: HIV test log has CBS = 1, but no corresponding community testing log entry exists`);
      }
    }
  });
  addCrossCheck(48, "Different between CBS tested count in Testing and CBS testing by date", "CBS", "05HIV, 34CBS_testing", "cbs, CCode", "Check that every client with cbs = 1 in 05HIV has a corresponding record in community testing logs", "Match records where 05HIV.cbs = 1 against 34CBS_testing", cc48Failures);

  // CC 49: No Data Entry in PE table
  const cc49Failures: string[] = [];
  if (peLog.length === 0) {
    cc49Failures.push("PE table is empty — no Peer Educator records have been entered");
  }
  addCrossCheck(49, "No Data Entry in PE table", "Peer", "PE", "*", "The PE registration table has zero rows — no data entered", "COUNT(*) = 0", cc49Failures);

  // CC 50: No Data Entry in ICG table
  const cc50Failures: string[] = [];
  if (icgLog.length === 0) {
    cc50Failures.push("ICG table is empty — no ICG records have been entered");
  }
  addCrossCheck(50, "No Data Entry in ICG table", "ICG", "ICG", "ICGCode, GSID, GSDate, Service", "ICG table has no records — no data entered", "Table-level check for data presence", cc50Failures);

  // Helper for LMIS inventory reconciliation
  const isInReconciliationMonth = (value: any) => {
    if (!reconciliationMonth) return true;
    if (!value) return false;
    const date = new Date(value);
    const [year, month] = reconciliationMonth.split("-").map(Number);
    return !Number.isNaN(date.getTime()) && date.getFullYear() === year && date.getMonth() + 1 === month;
  };
  const reconciliationServices = services.filter((row: any) => isInReconciliationMonth(row.ISDate));
  const reconciliationTests = testLogs.filter((row: any) => isInReconciliationMonth(row["Testing Date"]));
  const reconciliationConsumption = (resolvedLmisTables?.["7Consumption"] || []).filter((row: any) =>
    isInReconciliationMonth(row.ConDate ?? row.condate ?? row.Condate ?? row.Date ?? row.date)
  );
  const getLmisQty = (keywords: string[], excludeKeywords: string[] = []) => {
    if (!resolvedLmisTables) return 0;
    const descriptions = resolvedLmisTables["2Description"] || [];
    const consumption = reconciliationConsumption;
    
    const matchedDesIds = new Set<number>();
    descriptions.forEach((d: any) => {
      const desc = String(d.Description || "").toLowerCase();
      const matchesAll = keywords.every(k => desc.includes(k));
      const matchesNone = excludeKeywords.every(k => !desc.includes(k));
      if (matchesAll && matchesNone) {
        matchedDesIds.add(Number(d.DesID));
      }
    });

    let sum = 0;
    consumption.forEach((c: any) => {
      if (matchedDesIds.has(Number(c.DesID || c.ItemID))) {
        sum += Number(c.ConQty || 0);
      }
    });
    return sum;
  };

  const getLmisQtyByEssential = (
    essentialId: number,
    requiredOutType?: number,
    includeDescriptionKeywords: string[] = [],
    excludeDescriptionKeywords: string[] = []
  ) => {
    if (!resolvedLmisTables) return 0;
    const descriptions = resolvedLmisTables["2Description"] || [];
    const receives = resolvedLmisTables["5Receive"] || [];
    const consumption = reconciliationConsumption;

    const matchedDesIds = new Set<number>();
    descriptions.forEach((d: any) => {
      const description = String(d.Description || "").toLowerCase();
      const matchesIncluded = includeDescriptionKeywords.length === 0
        || includeDescriptionKeywords.some(keyword => description.includes(keyword));
      const matchesExcluded = excludeDescriptionKeywords.every(keyword => !description.includes(keyword));
      if (Number(d.EID) === essentialId && d.DesID !== undefined && matchesIncluded && matchesExcluded) {
        matchedDesIds.add(Number(d.DesID));
      }
    });

    const itemIdToDesId = new Map<number, number>();
    receives.forEach((r: any) => {
      const itemId = r.itemID ?? r.ItemID ?? r.ItemId ?? r.itemid;
      const desId = r.DesID ?? r.DesId ?? r.desID ?? r.desId;
      if (itemId !== undefined && desId !== undefined) {
        itemIdToDesId.set(Number(itemId), Number(desId));
      }
    });

    let sum = 0;
    consumption.forEach((c: any) => {
      if (requiredOutType !== undefined && Number(c.Otype ?? c.OType ?? c.otype ?? c.OutType ?? c.outType ?? c.outtype) !== requiredOutType) return;
      const directDesId = c.DesID ?? c.DesId ?? c.desID ?? c.desId;
      const itemId = c.itemID ?? c.ItemID ?? c.ItemId ?? c.itemid;
      const resolvedDesId = directDesId !== undefined ? Number(directDesId) : itemIdToDesId.get(Number(itemId));
      if (resolvedDesId !== undefined && matchedDesIds.has(resolvedDesId)) {
        sum += Number(c.ConQty || c.conQty || c.Conqty || c.conqty || 0);
      }
    });
    return sum;
  };

  const addLmisCheck = (ccid: number, desc: string, clinicalVal: number, keywords: string[], excludeKeywords: string[] = [], essentialId?: number) => {
    const failures: string[] = [];
    if (!resolvedLmisTables) {
      failures.push("LMIS database is not uploaded yet. Skip comparison.");
    } else {
      const lmisVal = essentialId === undefined
        ? getLmisQty(keywords, excludeKeywords)
        : getLmisQtyByEssential(essentialId);
      if (clinicalVal !== lmisVal) {
        failures.push(`Discrepancy: Clinical MIS reported consumption of ${clinicalVal} vs. LMIS Logistics reported consumption of ${lmisVal}`);
      }
    }
    addCrossCheck(ccid, desc, "LMIS", "02IService/05HIV, 7Consumption", "ConQty, ItemID", "Compare clinical MIS consumption with logistics LMIS consumption", essentialId === undefined ? "SUM(Clinical) vs SUM(LMIS)" : `COUNT(MIS test flag = 1) vs SUM(7Consumption.ConQty where Essential.EID=${essentialId})`, failures);
  };

  const addLmisEssentialCheck = (
    ccid: number,
    desc: string,
    clinicalVal: number,
    essentialId: number,
    requiredOutType: number,
    includeDescriptionKeywords: string[] = [],
    excludeDescriptionKeywords: string[] = []
  ) => {
    const failures: string[] = [];
    if (!resolvedLmisTables) {
      failures.push("LMIS database is not uploaded yet. Skip comparison.");
    } else {
      const lmisVal = getLmisQtyByEssential(essentialId, requiredOutType, includeDescriptionKeywords, excludeDescriptionKeywords);
      if (clinicalVal !== lmisVal) {
        failures.push(`Discrepancy: Clinical MIS reported consumption of ${clinicalVal} vs. LMIS Logistics reported consumption of ${lmisVal}`);
      }
    }
    const descriptionFilter = includeDescriptionKeywords.length
      ? ` and Description contains one of [${includeDescriptionKeywords.join(", ")}]`
      : "";
    const descriptionExclusion = excludeDescriptionKeywords.length
      ? ` and excludes [${excludeDescriptionKeywords.join(", ")}]`
      : "";
    addCrossCheck(ccid, desc, "LMIS", "02IService, 7Consumption", "MIS service column, ConQty, Otype, EID, Description", "Compare clinical MIS service count with LMIS consumption for matching essential item", `SUM(MIS service quantity) vs SUM(7Consumption.ConQty where Otype=${requiredOutType} and Essential.EID=${essentialId}${descriptionFilter}${descriptionExclusion})`, failures);
  };

  // CC 64: Referred for TB/HIV-TB but missing CXR or Sputum
  const cc64Failures: string[] = [];
  referrals.forEach((r: any) => {
    if ((r.Service === 4 || r.Service === 5) && r.CXR !== true && r.Sputum !== true) {
      cc64Failures.push(`Client ${r.CCode}: Referred for TB/HIV-TB on ${new Date(r.DateFr).toLocaleDateString()} but CXR and Sputum are both unchecked`);
    }
  });
  addCrossCheck(64, "Refer for HIV-TB or TB but no CXR/Sputum", "refer", "03RService", "Service, CXR, Sputum", "Referred for TB but missing clinical investigations", "Row-level filter", cc64Failures);

  // ────────────────────────────────────────────────────────────────────────────
  // CBS DATA VALIDATION CROSS-CHECKS (CC 65-69)
  // ────────────────────────────────────────────────────────────────────────────

  // CC 65: CBS test record exists in 34CBS_testing but 05HIV.cbs not flagged (reverse of CC 48)
  const cc65Failures: string[] = [];
  const cbsHivMap = new Map<string, any>();
  testLogs.forEach((t: any) => {
    if (t.CCode) cbsHivMap.set(String(t.CCode).toLowerCase(), t);
  });
  cbsTesting.forEach((c: any) => {
    const ccode = String(c.Ccode || c.CCode || "").toLowerCase();
    if (!ccode) return;
    const hivRecord = cbsHivMap.get(ccode);
    if (!hivRecord || hivRecord.cbs !== 1) {
      cc65Failures.push(`Client ${ccode}: CBS test recorded on ${new Date(c.CBS_Test_Date).toLocaleDateString()} in 34CBS_testing but 05HIV.cbs is not marked as 1`);
    }
  });
  addCrossCheck(65, "CBS test recorded but 05HIV.cbs not flagged", "CBS", "34CBS_testing, 05HIV", "Ccode, CBS_Test_Date, cbs", "Every client in 34CBS_testing should have cbs=1 in 05HIV", "Match records where 34CBS_testing.Ccode not found with cbs=1 in 05HIV", cc65Failures);

  // CC 66: Duplicate CBS testing records (same client, same date)
  const cc66Failures: string[] = [];
  const duplicateGroups = new Map<string, any[]>();
  cbsTesting.forEach((c: any) => {
    const ccode = String(c.Ccode || c.CCode || "").toLowerCase();
    const testDate = c.CBS_Test_Date ? new Date(c.CBS_Test_Date).toLocaleDateString() : "no-date";
    const key = ccode + "|" + testDate;
    if (!duplicateGroups.has(key)) duplicateGroups.set(key, []);
    duplicateGroups.get(key)!.push(c);
  });
  duplicateGroups.forEach((group, key) => {
    if (group.length > 1) {
      const [ccode, dateStr] = key.split("|");
      if (ccode && dateStr !== "no-date") {
        cc66Failures.push(`Client ${ccode}: Duplicate CBS test record on ${dateStr} (${group.length} entries)`);
      }
    }
  });
  addCrossCheck(66, "Duplicate CBS testing records", "CBS", "34CBS_testing", "Ccode, CBS_Test_Date", "Same client tested on same date in CBS should not have duplicate entries", "Group by Ccode + CBS_Test_Date, count > 1", cc66Failures);

  // CC 67: Date mismatch between 34CBS_testing and 05HIV
  const cc67Failures: string[] = [];
  const hivDateMap = new Map<string, any>();
  testLogs.filter((t: any) => t.CCode).forEach((t: any) => {
    hivDateMap.set(String(t.CCode).toLowerCase(), t);
  });
  cbsTesting.forEach((c: any) => {
    const ccode = String(c.Ccode || c.CCode || "").toLowerCase();
    if (!ccode || !c.CBS_Test_Date) return;
    const hivRec = hivDateMap.get(ccode);
    if (!hivRec || !hivRec["Testing Date"]) return;
    const cbsDate = new Date(c.CBS_Test_Date);
    const hivDate = new Date(hivRec["Testing Date"]);
    const diffMs = Math.abs(cbsDate.getTime() - hivDate.getTime());
    const diffDays = diffMs / (1000 * 60 * 60 * 24);
    if (diffDays > 1) {
      cc67Failures.push(`Client ${ccode}: CBS test date (${cbsDate.toLocaleDateString()}) differs from 05HIV test date (${hivDate.toLocaleDateString()})`);
    }
  });
  addCrossCheck(67, "Date mismatch between CBS testing and 05HIV", "CBS", "34CBS_testing, 05HIV", "Ccode, CBS_Test_Date, Testing Date", "CBS test date should match the testing log date for same client", "Compare CBS_Test_Date vs Testing Date where same CCode", cc67Failures);

  // CC 68: Demographic mismatch between 34CBS_testing and 01Client
  const cc68Failures: string[] = [];
  cbsTesting.forEach((c: any) => {
    const ccode = String(c.Ccode || c.CCode || "").toLowerCase();
    if (!ccode) return;
    const client = clientMap.get(ccode);
    if (!client) return;
    const mismatches: string[] = [];
    if (c.Age !== undefined && client.Age !== undefined && Number(c.Age) !== Number(client.Age)) {
      mismatches.push(`Age(CBS=${c.Age}, Reg=${client.Age})`);
    }
    if (c.Gender !== undefined && client.Genders !== undefined && Number(c.Gender) !== Number(client.Genders)) {
      mismatches.push(`Gender(CBS=${c.Gender}, Reg=${client.Genders})`);
    }
    if (c.Township !== undefined && client.Township !== undefined && Number(c.Township) !== Number(client.Township)) {
      mismatches.push(`Township(CBS=${c.Township}, Reg=${client.Township})`);
    }
    if (mismatches.length > 0) {
      cc68Failures.push(`Client ${ccode}: ${mismatches.join(", ")}`);
    }
  });
  addCrossCheck(68, "Demographic mismatch between CBS testing and client registry", "CBS", "34CBS_testing, 01Client", "Ccode, Age, Gender, Township", "CBS test demographics should match client registry", "Compare Age/Gender/Township per CCode", cc68Failures);

  // CC 69: CBS tester code validation
  const cc69Failures: string[] = [];
  const testerMap = new Map<string, any>();
  cbsTesters.forEach((t: any) => {
    if (t.CBS_tester_code) {
      testerMap.set(String(t.CBS_tester_code).toLowerCase(), t);
    }
  });
  cbsTesting.forEach((c: any) => {
    const ccode = String(c.Ccode || c.CCode || "").toLowerCase();
    const testerCode = c.TesterCode ? String(c.TesterCode).trim() : "";
    if (!testerCode) {
      cc69Failures.push(`Client ${ccode}: CBS tester code is missing/blank`);
      return;
    }
    const tester = testerMap.get(testerCode.toLowerCase());
    if (!tester) {
      cc69Failures.push(`Client ${ccode}: CBS tester code '${testerCode}' not found in tester registry`);
    } else if (tester.Active !== 1) {
      cc69Failures.push(`Client ${ccode}: CBS tester '${testerCode}' (${tester.CBS_Name || ""}) is not active (Active=${tester.Active})`);
    }
  });
  addCrossCheck(69, "CBS tester code validation", "CBS", "34CBS_testing, 35CBS_tester", "TesterCode, CBS_tester_code, Active", "CBS tester code must exist in tester registry and be active", "Check each 34CBS_testing.TesterCode against 35CBS_tester", cc69Failures);

  // CC 70: HIV-positive result for a client already known to be HIV-positive
  // Catches redundant positive confirmation: a new HIV-positive test when the client
  // was already documented as HIV-positive (at registration OR via any prior 05HIV positive).
  // Uses the HIV Testing_for combo-code set [1,3,5,7,12,15,16,18] so combo tests are included.
  // Excludes clients with any 05HIV.Remark starting with 'H' (same exception list as CC 6 / CC 16).
  const cc70Failures: string[] = [];
  // Build per-client exclusion set and earliest prior-positive date from 05HIV
  const cc70Excluded = new Set<string>();
  const priorPositiveDates = new Map<string, number>(); // CCode -> earliest positive test date (ms)
  testLogs.forEach((t: any) => {
    if (!t.CCode) return;
    const remark = t.Remark;
    if (remark && String(remark).trim().toUpperCase().startsWith("H")) {
      cc70Excluded.add(t.CCode);
    }
    if (isHivTestingCode(t.Testing_for) && t.Results === 1 && t["Testing Date"]) {
      const ts = new Date(t["Testing Date"]).getTime();
      if (!Number.isNaN(ts)) {
        const existing = priorPositiveDates.get(t.CCode);
        if (existing === undefined || ts < existing) {
          priorPositiveDates.set(t.CCode, ts);
        }
      }
    }
  });
  testLogs.forEach((t: any) => {
    if (!t.CCode || cc70Excluded.has(t.CCode)) return;
    if (!isHivTestingCode(t.Testing_for) || t.Results !== 1 || !t["Testing Date"]) return;
    const ts = new Date(t["Testing Date"]).getTime();
    if (Number.isNaN(ts)) return;
    const cl = clientMap.get(t.CCode);
    const posAtRegistration = cl && cl["Previous HTC Status"] === 1;
    const priorPos = priorPositiveDates.get(t.CCode);
    const alreadyKnownPositive = posAtRegistration || (priorPos !== undefined && priorPos < ts);
    if (alreadyKnownPositive) {
      const source = posAtRegistration
        ? "Previous HTC Status=1 at registration"
        : `prior positive on ${new Date(priorPos!).toLocaleDateString()} in 05HIV`;
      cc70Failures.push(
        `Client ${t.CCode}: HIV-positive result on ${new Date(ts).toLocaleDateString()} (Testing_for=${t.Testing_for}) but already known HIV-positive (${source})`
      );
    }
  });
  addCrossCheck(
    70,
    "HIV positive result for client already known HIV-positive",
    "HIV and ART",
    "01Client, 05HIV",
    "Previous HTC Status, Testing_for, Results, Testing Date, Remark",
    "New HIV-positive result (Testing_for in HIV combo-code set, Results=1) for a client already known HIV-positive at registration or via prior 05HIV record (excludes clients with any Remark starting with 'H' in 05HIV)",
    "Per-record check on 05HIV with per-client prior-positive lookup",
    cc70Failures
  );

  // CC 71: Repeated HIV testing service rows should be marked as NAP retesting
  // The first HIV testing row can have Retesting NAP=0/blank, but any later
  // HIV testing service row for the same client should be Retesting NAP=1.
  const cc71Failures: string[] = [];
  const hivServiceRowsByClient = new Map<string, any[]>();
  services.forEach((s: any) => {
    if (!s.CCode || s.Testing !== 1 || !isDateInPeriod(s.ISDate)) return;
    if (!hivServiceRowsByClient.has(s.CCode)) hivServiceRowsByClient.set(s.CCode, []);
    hivServiceRowsByClient.get(s.CCode)!.push(s);
  });
  hivServiceRowsByClient.forEach((rows, ccode) => {
    if (rows.length <= 1) return;
    rows.sort((a, b) => new Date(a.ISDate).getTime() - new Date(b.ISDate).getTime());
    const invalidRepeatRows = rows.slice(1).filter(row => row["Retesting NAP"] !== 1);
    if (invalidRepeatRows.length === 0) return;
    const firstDate = new Date(rows[0].ISDate).toLocaleDateString();
    const invalidDates = invalidRepeatRows
      .map(row => `${new Date(row.ISDate).toLocaleDateString()} (Retesting NAP=${row["Retesting NAP"] ?? "blank"}, GF=${row["Retesting GF"] ?? "blank"})`)
      .join("; ");
    cc71Failures.push(`Client ${ccode}: first HIV testing row on ${firstDate}; later HIV testing row(s) not marked as NAP retesting: ${invalidDates}`);
  });
  addCrossCheck(
    71,
    "Repeated HIV testing not marked as NAP retesting",
    "HIV and ART",
    "02IService",
    "CCode, ISDate, Testing, Retesting NAP, Retesting GF",
    "For clients with more than one HIV testing service row in the reporting period, second/later HIV testing rows should be marked Retesting NAP=1",
    "Group by CCode where Testing=1 and date is within reporting period; sort by ISDate; flag second/later rows where Retesting NAP<>1",
    cc71Failures
  );

  // CC 51: Determine
  let clinicalDetermine = 0;
  reconciliationTests.forEach((t: any) => { if (t.Determine === 1) clinicalDetermine++; });
  addLmisCheck(51, "different between MIS and LMIS (Determine)", clinicalDetermine, ["determine"]);

  // CC 52: Combo/Dual
  let clinicalCombo = 0;
  reconciliationTests.forEach((t: any) => { if (t["HIV/Syphillis_combo"] === 1 || t["HIV/Syphilis_combo"] === 1 || t["HIV_Syphilis_combo"] === 1) clinicalCombo++; });
  addLmisCheck(52, "different between MIS and LMIS (Combo/Dual)", clinicalCombo, ["combo"]);

  // CC 53: Uni-gold
  let clinicalUnigold = 0;
  reconciliationTests.forEach((t: any) => { if (t["Uni-gold"] === 1 || t.Unigold === 1) clinicalUnigold++; });
  addLmisCheck(53, "different between MIS and LMIS (Uni-gold)", clinicalUnigold, ["uni-gold"]);

  // CC 54: Stat-pak
  let clinicalStatpak = 0;
  reconciliationTests.forEach((t: any) => { if (t["Stat-pak"] === 1 || t.Statpak === 1) clinicalStatpak++; });
  addLmisCheck(54, "different between MIS and LMIS (Stat pak)", clinicalStatpak, ["stat-pak"]);

  // CC 55: Syphilis
  let clinicalSyphilisRDT = 0;
  reconciliationTests.forEach((t: any) => { if (t.syphillisRDT === 1 || t.syphilisRDT === 1) clinicalSyphilisRDT++; });
  addLmisCheck(55, "different between MIS and LMIS (Syphillis)", clinicalSyphilisRDT, [], [], 8);

  // CC 56: B test kit
  let clinicalBKit = 0;
  reconciliationServices.forEach((s: any) => { clinicalBKit += Number(s.Testing_B || 0); });
  addLmisEssentialCheck(56, "different between MIS and LMIS (B test kit)", clinicalBKit, 6, 1);

  // CC 57: C test kit
  let clinicalCKit = 0;
  reconciliationServices.forEach((s: any) => { clinicalCKit += Number(s.Testing_C || 0); });
  addLmisEssentialCheck(57, "different between MIS and LMIS (C test kit)", clinicalCKit, 7, 1);

  // CC 58: Condom
  let clinicalCondoms = 0;
  reconciliationServices.forEach((s: any) => { clinicalCondoms += Number(s.Condom || 0); });
  addLmisCheck(58, "different between MIS and LMIS (Condom)", clinicalCondoms, ["condom"]);

  // CC 59: 3 cc Syringes
  let clinical3cc = 0;
  reconciliationServices.forEach((s: any) => { clinical3cc += Number(s.NSDist_3cc || 0); });
  addLmisEssentialCheck(59, "different between MIS and LMIS (3 cc)", clinical3cc, 1, 1, ["3cc", "3 ml", "3ml"], ["low dead", "lds", "1 ml", "1ml"]);

  // CC 60: 1 cc Syringes
  let clinical1cc = 0;
  reconciliationServices.forEach((s: any) => { clinical1cc += Number(s["NSD 1cc"] || s.NSD_1cc || 0); });
  addLmisEssentialCheck(60, "different between MIS and LMIS (1 cc)", clinical1cc, 1, 1, ["1cc", "1 ml", "1ml"], ["low dead", "lds"]);

  // CC 61: Low deadspace
  let clinicalLds = 0;
  reconciliationServices.forEach((s: any) => { clinicalLds += Number(s.NSDist_lds || 0); });
  addLmisEssentialCheck(61, "different between MIS and LMIS (low deadspace)", clinicalLds, 1, 1, ["low dead", "lds"]);

  // CC 62: Water
  let clinicalWater = 0;
  reconciliationServices.forEach((s: any) => { clinicalWater += Number(s.DWater || 0); });
  addLmisCheck(62, "different between MIS and LMIS (Water)", clinicalWater, ["water"]);

  // CC 63: Alcohol Swab
  let clinicalSwab = 0;
  reconciliationServices.forEach((s: any) => { clinicalSwab += Number(s.AlcoSwab || 0); });
  addLmisCheck(63, "different between MIS and LMIS (Alcohol Swab)", clinicalSwab, ["swab"]);

  // Generate Recent Logs
  const recentActivity: any[] = [];
  services.slice(0, 8).forEach((s: any) => {
    let activityText = "Service Visit";
    let detailsText = `Condoms: ${s.Condom}, Syringes Dist: ${(s.NSDist_3cc || 0) + (s.NSDist_lds || 0)}`;
    if (s.Testing === 1) {
      activityText = "HIV Screening";
      detailsText = "HIV rapid screening test performed";
    } else if (s.Testing_B === 1) {
      activityText = "Hep B Screening";
    } else if (s["First Time Vacc"] === 1) {
      activityText = "Hep B Vaccine";
      detailsText = "Administered First Dose";
    }
    recentActivity.push({ date: new Date(s.ISDate).toLocaleDateString(), ccode: s.CCode, type: activityText, details: detailsText });
  });

  let maxServiceDate: Date | null = null;
  services.forEach((s: any) => {
    const rawDate = s.ISDate || s.isDate || s.isdate || s.Date || s.date;
    if (rawDate) {
      const d = new Date(rawDate);
      if (!isNaN(d.getTime())) {
        if (!maxServiceDate || d > maxServiceDate) maxServiceDate = d;
      }
    }
  });
  const latestEntryDate = maxServiceDate
    ? maxServiceDate.toLocaleDateString("en-US", { year: 'numeric', month: 'short', day: 'numeric' })
    : "N/A";

  // Compute Client Registry summary (01Client table aggregates)
  let lastRegDate: Date | null = null;
  let registryArtCount = 0;
  let registryMmtCount = 0;
  let registryHivUnknownCount = 0;
  let registryNew2026Count = 0;
  clients.forEach((c: any) => {
    if (c.RDate) {
      const d = new Date(c.RDate);
      if (!isNaN(d.getTime())) {
        if (!lastRegDate || d > lastRegDate) lastRegDate = d;
      }
    }
    if (c.CCode && String(c.CCode).startsWith("2026")) registryNew2026Count++;
    if (c["ART Status"] === 1) registryArtCount++;
    if (c["MMT Status"] === 1) registryMmtCount++;
    if (c["Previous HTC Status"] === 3) registryHivUnknownCount++;
  });

  // Build filtered targetMap — exclude legacy aggregate IDs
  const filteredTargetMap: Record<string, number> = {};
  for (const [kpiId, targetNo] of Object.entries(KPI_TARGET_MAP)) {
    if (!LEGACY_AGGREGATE_IDS.has(kpiId)) {
      filteredTargetMap[kpiId] = targetNo;
    }
  }

  const periodLabel = period === 'jan-jun' ? "Jan - Jun 2026" : period === 'jul-dec' ? "Jul - Dec 2026" : "Annual 2026";

  return {
    schemaVersion: 2,
    fileName: resolvedFileName, uploadDate: resolvedUploadDate, reportingPeriod: periodLabel, latestEntryDate,
    totalClients: clients.length,
    kpis: Object.values(kpis), crossChecks, targets: activeTargets.length ? activeTargets : DEFAULT_TARGETS, targetMap: filteredTargetMap, recentActivity,
    registrySummary: {
      lastRegistrationDate: lastRegDate
        ? lastRegDate.toLocaleDateString("en-US", { year: 'numeric', month: 'short', day: 'numeric' })
        : "N/A",
      artClients: registryArtCount,
      mmtClients: registryMmtCount,
      hivUnknownClients: registryHivUnknownCount,
      newlyRegistered2026: registryNew2026Count,
    }
  };
}
