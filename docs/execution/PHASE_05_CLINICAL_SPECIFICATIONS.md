# Phase 5 Clinical Specifications - All 98 KPIs

## Source
Extracted from: D:\LAN2\.reference_temp\98formatKPI.csv
Extraction Date: 26 January 2027

## Overview
- Total KPIs: 98 (R.No 1-98)
- Risk groups: PWID (People Who Inject Drugs), PWUD (People Who Use Drugs), SP/PT/FM/other (Sexual Partners/Spouses/Family Members/Others), OVP (Other Vulnerable Populations)
- Categories: Reach, New Reach, HTS, HIV(+), new HTS, new (+), ART refer, ART received, RDT, RDT (+), STI, HBV test, HBV (+), HBV vaccinated, HCV test, HCV(+), HCV refer, HCV treat, TB refer, TB treat, HIV-TB refer, HIV-TB treat, NS distribute, NS return, Condom, MMT, BPN, Overdose, Training, Session, Supervision, Active PE, Member, ART+MMT, Co-infection
- Mx IDs: 1-26 (some KPIs have no Mx ID assigned)

## Table References Used Across All KPIs
- **01Client** - Client demographics and risk categories
- **02IService** - Individual services (testing flags, STI treatment, hepatitis testing, needle distribution, etc.)
- **03RService** - Referral services (ART, TB, HCV, MMT, BPN)
- **04HEService** - Health education and training sessions
- **05HIV** - HIV and other disease testing results
- **PE** - Peer educator records
- **ICG** - ICG group member records
- **NSDist_3cc**, **NSD 1cc**, **NSDist_lds**, **NSReturn_3cc**, **NR 1cc**, **NSReturn_lds** - Needle syringe distribution/return columns in 02IService

## Common Patterns Identified

### Risk Filtering
- **Risk1 = 1**: PWID (People Who Inject Drugs)
- **Risk1 = 2**: PWUD (People Who Use Drugs)
- **Risk1 > 2**: SP/PT/FM/other (Sexual Partners/Spouses/Family Members/Others)

### Testing_for Values (05HIV table)
- **in (1;3;5;7;12;15;16;18)**: HIV testing (various contexts)
- **= 2**: Hepatitis B (HBV) testing
- **= 4**: Hepatitis C (HCV) testing
- **= 11**: Syphilis RDT testing
- **> 10**: STI/RDT testing (includes Syphilis and others)

### Service Codes (03RService table)
- **Service = 1**: MMT (Methadone Maintenance Therapy)
- **Service = 2**: ART (Antiretroviral Therapy)
- **Service = 4**: TB (Tuberculosis)
- **Service = 5**: HIV-TB (Co-infection)
- **Service = 15**: HCV Treatment
- **Service = 18**: BPN/OST (Buprenorphine/Opioid Substitution Therapy)

### Service Codes (04HEService table)
- **Service = 1**: HE/IEC/BCC sessions
- **Service = 2**: PE training
- **Service = 6**: ICG group meetings
- **Service = 12**: PSEA training
- **Service = 17**: YPO supervision
- **Service = 18**: PSEA awareness sessions

### Common Flags
- **Retesting NAP = 0**: Not a NAP retest (used to filter to first/new tests)
- **Retesting GF = 0**: Not a Global Fund retest (used to identify newly tested)
- **Testing = 1**: HIV testing performed
- **Results = 1**: Reactive/positive test result
- **Syphilis_Tx = 1**: Syphilis treatment provided
- **Testing_B = 1**: Hepatitis B testing performed
- **Testing_C = 1**: Hepatitis C testing performed
- **Third Time Vacc = 1**: Completed 3rd dose of HBV vaccination
- **PHC = 4**: Overdose case management
- **Status = 1**: Active status (for PE, ICG members)

### Temporal Logic
- **LEFT([01Client].[CCode], 4) = '2026'**: New clients registered in reporting year 2026
- **[ISDate] within reporting period**: Service date within reporting period
- **[DateFr] is within reporting period**: Referral date within reporting period
- **[TreatmentDate] is within reporting period**: Treatment initiation date within reporting period
- **[TreatmentDate] is not null**: Treatment was actually received/initiated
- **(earliest occurrence only)**: Filter to first occurrence per client

### Aggregation Types
- **COUNT(distinct [TableName].CCode)**: Count unique clients
- **COUNT([TableName].CCode)**: Count records (may include duplicates)
- **COUNT(records)**: Count number of service records
- **COUNT(sessions)**: Count number of sessions
- **SUM([Column])**: Sum numeric values (needles, condoms, participants)
- **sum of R.No X and Y**: Calculated field summing other KPIs

---

## R.No 1: PWID Reach
- **Risk:** PWID
- **Category:** Reach
- **Indicator:** Number of people who inject drugs (PWID) reached with HIV prevention programmes
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where [01Client].[Risk1] = 1`
- **Tables:** 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Risk1 = 1 (PWID)
- **Joins:** None
- **Mx ID:** 1
- **Helper Functions Needed:** filter_by_risk, count_distinct_clients

---

## R.No 2: PWID New Reach
- **Risk:** PWID
- **Category:** New Reach
- **Indicator:** Percentage of New KP (new PWID) reached with HIV prevention programs - defined package of services
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where LEFT([01Client].[CCode], 4) = '2026' and [01Client].[Risk1] = 1`
- **Tables:** 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** LEFT(CCode, 4) = '2026' (registered in 2026), Risk1 = 1 (PWID)
- **Joins:** None
- **Mx ID:** 2
- **Helper Functions Needed:** filter_by_risk, count_distinct_clients, filter_by_registration_year

---

## R.No 3: PWUD Reach
- **Risk:** PWUD
- **Category:** Reach
- **Indicator:** Number of people who use drug (PWUD) reached with HIV prevention programmes
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where [01Client].[Risk1] = 2`
- **Tables:** 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Risk1 = 2 (PWUD)
- **Joins:** None
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, count_distinct_clients

---

## R.No 4: SP/PT/FM/other Reach
- **Risk:** SP/PT/FM/other
- **Category:** Reach
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others of people who inject drugs (PWID) reached with HIV prevention programmes
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where [01Client].[Risk1] > 2`
- **Tables:** 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Risk1 > 2 (Sexual partners/spouses/family/others)
- **Joins:** None
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, count_distinct_clients

---

## R.No 5: OVP Reach
- **Risk:** OVP
- **Category:** Reach
- **Indicator:** Number of OVPs (PWUDs, Sexual partners, Spouses, family memebers and others) reached with HIV prevention programmes
- **Formula:** `sum of R.No 3 and 4`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 3 + R.No 4)

---

## R.No 6: PWID HTS
- **Risk:** PWID
- **Category:** HTS
- **Indicator:** Number of people who inject drugs (PWID) who received an HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and (earliest occurrence only) and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1 (tested), Retesting NAP = 0 (not NAP retest), earliest occurrence only, Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** 3
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 7: PWUD HTS
- **Risk:** PWUD
- **Category:** HTS
- **Indicator:** Number of people who use drug (PWUD) who received an HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and (earliest occurrence only) and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1, Retesting NAP = 0, earliest occurrence only, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 8: SP/PT/FM/other HTS
- **Risk:** SP/PT/FM/other
- **Category:** HTS
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  who received an HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and (earliest occurrence only) and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1, Retesting NAP = 0, earliest occurrence only, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 9: OVP HTS
- **Risk:** OVP
- **Category:** HTS
- **Indicator:** Number of other vulnerable populations (OVPs) who received an HIV test know their results
- **Formula:** `sum of R.No 7 and 8`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 7 + R.No 8)

---

## R.No 10: PWID HIV(+)
- **Risk:** PWID
- **Category:** HIV(+)
- **Indicator:** Number of people who inject drugs (PWID) who received an HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT (not distinct - counts all positive tests)
- **Filters:** Results = 1 (reactive), Testing_for in (1;3;5;7;12;15;16;18) (HIV test types), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 4
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 11: PWUD HIV(+)
- **Risk:** PWUD
- **Category:** HIV(+)
- **Indicator:** Number of people who use drug (PWUD) who received an HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for in (1;3;5;7;12;15;16;18), Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 12: SP/PT/FM/other HIV(+)
- **Risk:** SP/PT/FM/other
- **Category:** HIV(+)
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  who received an HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for in (1;3;5;7;12;15;16;18), Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 13: OVP HIV(+)
- **Risk:** OVP
- **Category:** HIV(+)
- **Indicator:** Number of other vulnerable populations (OVPs) who received an HIV test reactive result
- **Formula:** `sum of R.No 11 and 12`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 11 + R.No 12)

---

## R.No 14: PWID new HTS
- **Risk:** PWID
- **Category:** new HTS
- **Indicator:** Number of people who inject drugs (PWID) who received Newly HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and [02IService].[Retesting GF] = 0 and (earliest occurrence only) and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1, Retesting NAP = 0, Retesting GF = 0 (newly tested), earliest occurrence only, Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** 5
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 15: PWUD new HTS
- **Risk:** PWUD
- **Category:** new HTS
- **Indicator:** Number of people who use drug (PWUD) who received Newly HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and [02IService].[Retesting GF] = 0 and (earliest occurrence only) and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1, Retesting NAP = 0, Retesting GF = 0, earliest occurrence only, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 16: SP/PT/FM/other new HTS
- **Risk:** SP/PT/FM/other
- **Category:** new HTS
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  who received  Newly HIV test and known the result
- **Formula:** `COUNT(distinct [02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing] = 1 and [02IService].[Retesting NAP] = 0 and [02IService].[Retesting GF] = 0 and (earliest occurrence only) and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT DISTINCT
- **Filters:** Testing = 1, Retesting NAP = 0, Retesting GF = 0, earliest occurrence only, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, filter_earliest_occurrence, count_distinct_clients

---

## R.No 17: OVP new HTS
- **Risk:** OVP
- **Category:** new HTS
- **Indicator:** Number of other vulnerable populations (OVPs) who received Newly HIV test and known the result
- **Formula:** `sum of R.No 15 and 16`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 15 + R.No 16)

---

## R.No 18: PWID new (+)
- **Risk:** PWID
- **Category:** new (+)
- **Indicator:** Number of people who inject drugs (PWID) who received Newly HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [05HIV].[Retesting GF] = 0 and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for in (1;3;5;7;12;15;16;18), Retesting GF = 0 (newly positive), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 6
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 19: PWUD new (+)
- **Risk:** PWUD
- **Category:** new (+)
- **Indicator:** Number of people who use drug (PWUD) who received Newly HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [05HIV].[Retesting GF] = 0 and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for in (1;3;5;7;12;15;16;18), Retesting GF = 0, Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 20: SP/PT/FM/other new (+)
- **Risk:** SP/PT/FM/other
- **Category:** new (+)
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  who received Newly HIV test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] in (1;3;5;7;12;15;16;18) and [05HIV].[Retesting GF] = 0 and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for in (1;3;5;7;12;15;16;18), Retesting GF = 0, Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 21: OVP new (+)
- **Risk:** OVP
- **Category:** new (+)
- **Indicator:** Number of other vulnerable populations (OVPs) who received Newly HIV test reactive result
- **Formula:** `sum of R.No 19 and 20`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 19 + R.No 20)

---

## R.No 22: PWID ART refer
- **Risk:** PWID
- **Category:** ART refer
- **Indicator:** Number of people who inject drugs (PWID) who referred for ART service
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), DateFr within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** 7
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 23: PWUD ART refer
- **Risk:** PWUD
- **Category:** ART refer
- **Indicator:** Number of people who use drug (PWUD) who referred for ART service
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), DateFr within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 24: SP/PT/FM/other ART refer
- **Risk:** SP/PT/FM/other
- **Category:** ART refer
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  who referred for ART service
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), DateFr within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 25: OVP ART refer
- **Risk:** OVP
- **Category:** ART refer
- **Indicator:** Number of other vulnerable populations (OVPs) who referred for ART service
- **Formula:** `sum of R.No 23 and 24`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 23 + R.No 24)

---

## R.No 26: PWID ART received
- **Risk:** PWID
- **Category:** ART received
- **Indicator:** Number of people who inject drugs (PWID) newly diagnosed with HIV initiated on ART
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** 8
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 27: PWUD ART received
- **Risk:** PWUD
- **Category:** ART received
- **Indicator:** Number of people who use drug (PWUD) newly diagnosed with HIV initiated on ART
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 28: SP/PT/FM/other ART received
- **Risk:** SP/PT/FM/other
- **Category:** ART received
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others  newly diagnosed with HIV initiated on ART
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 2 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 2 (ART), TreatmentDate is not null, TreatmentDate within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 29: OVP ART received
- **Risk:** OVP
- **Category:** ART received
- **Indicator:** Number of other vulnerable populations (OVPs) newly diagnosed with HIV initiated on ART
- **Formula:** `sum of R.No 27 and 28`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 27 + R.No 28)

---

## R.No 30: PWID RDT
- **Risk:** PWID
- **Category:** RDT
- **Indicator:** Number of people who inject drugs (PWID) who received testing for STI/RDT for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Testing_for] > 10 and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_for > 10 (STI/RDT tests), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 9
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, count_records

---

## R.No 31: PWUD RDT
- **Risk:** PWUD
- **Category:** RDT
- **Indicator:** Number of people who use drug (PWUD) who received testing for STI/RDT for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Testing_for] > 10 and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_for > 10, Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, count_records

---

## R.No 32: SP/PT/FM/other RDT
- **Risk:** SP/PT/FM/other
- **Category:** RDT
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received testing for STI/RDT for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Testing_for] > 10 and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_for > 10, Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, count_records

---

## R.No 33: OVP RDT
- **Risk:** OVP
- **Category:** RDT
- **Indicator:** Number of other vulnerable populations (OVPs) who received testing for STI/RDT for Syphillis
- **Formula:** `sum of R.No 31 and 32`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 31 + R.No 32)

---

## R.No 34: PWID RDT (+)
- **Risk:** PWID
- **Category:** RDT (+)
- **Indicator:** Number of people who inject drugs (PWID) who received STI/RDT reactive result  for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 11 and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 11 (Syphilis), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 10
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 35: PWUD RDT (+)
- **Risk:** PWUD
- **Category:** RDT (+)
- **Indicator:** Number of people who use drug (PWUD) who received STI/RDT reactive result  for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 11 and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 11, Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 36: SP/PT/FM/other RDT (+)
- **Risk:** SP/PT/FM/other
- **Category:** RDT (+)
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received STI/RDT reactive result  for Syphillis
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 11 and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 11, Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 37: OVP RDT (+)
- **Risk:** OVP
- **Category:** RDT (+)
- **Indicator:** Number of other vulnerable populations (OVPs) who received STI/RDT reactive result  for Syphillis
- **Formula:** `sum of R.No 35 and 36`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 35 + R.No 36)

---

## R.No 38: PWID STI
- **Risk:** PWID
- **Category:** STI
- **Indicator:** Number of people who inject drugs (PWID) who received STI treatment
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Syphilis_Tx] = 1 and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Syphilis_Tx = 1 (STI treatment), Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** 11
- **Helper Functions Needed:** filter_by_risk, filter_by_treatment, count_records

---

## R.No 39: PWUD STI
- **Risk:** PWUD
- **Category:** STI
- **Indicator:** Number of people who use drug (PWUD) who received STI treatment
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Syphilis_Tx] = 1 and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Syphilis_Tx = 1, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_treatment, count_records

---

## R.No 40: SP/PT/FM/other STI
- **Risk:** SP/PT/FM/other
- **Category:** STI
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received STI treatment
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Syphilis_Tx] = 1 and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Syphilis_Tx = 1, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_treatment, count_records

---

## R.No 41: OVP STI
- **Risk:** OVP
- **Category:** STI
- **Indicator:** Number of other vulnerable populations (OVPs) who received STI treatment
- **Formula:** `sum of R.No 39 and 40`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 39 + R.No 40)

---

## R.No 42: PWID HBV test
- **Risk:** PWID
- **Category:** HBV test
- **Indicator:** Number of people who inject drugs (PWID) who received hepatitis B virus (HBV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_B] = 1 and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_B = 1 (HBV test), Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** 12
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 43: PWUD HBV test
- **Risk:** PWUD
- **Category:** HBV test
- **Indicator:** Number of people who use drug (PWUD) who received hepatitis B virus (HBV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_B] = 1 and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_B = 1, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 44: SP/PT/FM/other HBV test
- **Risk:** SP/PT/FM/other
- **Category:** HBV test
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received hepatitis B virus (HBV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_B] = 1 and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_B = 1, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 45: OVP HBV test
- **Risk:** OVP
- **Category:** HBV test
- **Indicator:** Number of other vulnerable populations (OVPs) who received hepatitis B virus (HBV) test
- **Formula:** `sum of R.No 43 and 44`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 43 + R.No 44)

---

## R.No 46: PWID HBV (+)
- **Risk:** PWID
- **Category:** HBV (+)
- **Indicator:** Number of people who inject drugs (PWID) who received hepatitis B virus (HBV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 2 and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 2 (HBV), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 13
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 47: PWUD HBV (+)
- **Risk:** PWUD
- **Category:** HBV (+)
- **Indicator:** Number of people who use drug (PWUD) who received hepatitis B virus (HBV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 2 and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 2, Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 48: SP/PT/FM/other HBV (+)
- **Risk:** SP/PT/FM/other
- **Category:** HBV (+)
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received hepatitis B virus (HBV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 2 and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 2, Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 49: OVP HBV (+)
- **Risk:** OVP
- **Category:** HBV (+)
- **Indicator:** Number of other vulnerable populations (OVPs) who received hepatitis B virus (HBV) test reactive result
- **Formula:** `sum of R.No 47 and 48`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 47 + R.No 48)

---

## R.No 50: PWID HBV vaccinated
- **Risk:** PWID
- **Category:** HBV vaccinated
- **Indicator:** Number of people who inject drugs (PWID) who were vaccinated with rapid schedule for Hepatitis B infection
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Third Time Vacc] = 1 and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Third Time Vacc = 1 (completed 3-dose HBV vaccination), Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_vaccination, count_records

---

## R.No 51: PWUD HBV vaccinated
- **Risk:** PWUD
- **Category:** HBV vaccinated
- **Indicator:** Number of people who use drug (PWUD) who were vaccinated with rapid schedule for Hepatitis B infection
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Third Time Vacc] = 1 and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Third Time Vacc = 1, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_vaccination, count_records

---

## R.No 52: SP/PT/FM/other HBV vaccinated
- **Risk:** SP/PT/FM/other
- **Category:** HBV vaccinated
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who were vaccinated with rapid schedule for Hepatitis B infection
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Third Time Vacc] = 1 and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Third Time Vacc = 1, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_vaccination, count_records

---

## R.No 53: OVP HBV vaccinated
- **Risk:** OVP
- **Category:** HBV vaccinated
- **Indicator:** Number of other vulnerable populations (OVPs) who were vaccinated with rapid schedule for Hepatitis B infection
- **Formula:** `sum of R.No 51 and 52`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 51 + R.No 52)

---

## R.No 54: PWID HCV test
- **Risk:** PWID
- **Category:** HCV test
- **Indicator:** Number of people who inject drugs (PWID) who received hepatitis C virus (HCV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_C] = 1 and [01Client].[Risk1] = 1`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_C = 1 (HCV test), Risk1 = 1 (PWID)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** 14
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 55: PWUD HCV test
- **Risk:** PWUD
- **Category:** HCV test
- **Indicator:** Number of people who use drug (PWUD) who received hepatitis C virus (HCV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_C] = 1 and [01Client].[Risk1] = 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_C = 1, Risk1 = 2 (PWUD)
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 56: SP/PT/FM/other HCV test
- **Risk:** SP/PT/FM/other
- **Category:** HCV test
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received hepatitis C virus (HCV) test
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[Testing_C] = 1 and [01Client].[Risk1] > 2`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** Testing_C = 1, Risk1 > 2
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing, count_records

---

## R.No 57: OVP HCV test
- **Risk:** OVP
- **Category:** HCV test
- **Indicator:** Number of other vulnerable populations (OVPs) who received hepatitis C virus (HCV) test
- **Formula:** `sum of R.No 55 and 56`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 55 + R.No 56)

---

## R.No 58: PWID HCV(+)
- **Risk:** PWID
- **Category:** HCV(+)
- **Indicator:** Number of people who inject drugs (PWID) who received hepatitis C virus (HCV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 4 and [01Client].[Risk1] = 1`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 4 (HCV), Risk1 = 1 (PWID)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** 15
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 59: PWUD HCV(+)
- **Risk:** PWUD
- **Category:** HCV(+)
- **Indicator:** Number of people who use drug (PWUD) who received hepatitis C virus (HCV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 4 and [01Client].[Risk1] = 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 4, Risk1 = 2 (PWUD)
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 60: SP/PT/FM/other HCV(+)
- **Risk:** SP/PT/FM/other
- **Category:** HCV(+)
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received hepatitis C virus (HCV) test reactive result
- **Formula:** `COUNT([05HIV].CCode) from [05HIV] join [01Client] on [05HIV].CCode = [01Client].CCode where [05HIV].[Results] = 1 and [05HIV].[Testing_for] = 4 and [01Client].[Risk1] > 2`
- **Tables:** 05HIV, 01Client
- **Aggregation:** COUNT
- **Filters:** Results = 1, Testing_for = 4, Risk1 > 2
- **Joins:** 05HIV.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_testing_for, filter_by_result, count_records

---

## R.No 61: OVP HCV(+)
- **Risk:** OVP
- **Category:** HCV(+)
- **Indicator:** Number of other vulnerable populations (OVPs) who received hepatitis C virus (HCV) test reactive result
- **Formula:** `sum of R.No 59 and 60`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 59 + R.No 60)

---

## R.No 62: PWID HCV refer
- **Risk:** PWID
- **Category:** HCV refer
- **Indicator:** Number of people who inject drugs (PWID) who referred for Hep C  treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 15 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 15 (HCV treatment), DateFr within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 63: PWID HCV treat
- **Risk:** PWID
- **Category:** HCV treat
- **Indicator:** Number of people who inject drugs (PWID) who received/initiated for Hep C  treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 15 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 15, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 64: PWID TB refer
- **Risk:** PWID
- **Category:** TB refer
- **Indicator:** Number of people who inject drugs (PWID) who refered for TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4 (TB), DateFr within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** 16
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 65: PWUD TB refer
- **Risk:** PWUD
- **Category:** TB refer
- **Indicator:** Number of people who use drug (PWUD) who refered for TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4, DateFr within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 66: SP/PT/FM/other TB refer
- **Risk:** SP/PT/FM/other
- **Category:** TB refer
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who refered for TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4, DateFr within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 67: OVP TB refer
- **Risk:** OVP
- **Category:** TB refer
- **Indicator:** Number of other vulnerable populations (OVPs) who refered for TB
- **Formula:** `sum of R.No 65 and 66`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 65 + R.No 66)

---

## R.No 68: PWID TB treat
- **Risk:** PWID
- **Category:** TB treat
- **Indicator:** Number of people who inject drugs (PWID) who received for TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 69: PWUD TB treat
- **Risk:** PWUD
- **Category:** TB treat
- **Indicator:** Number of people who use drug (PWUD) who received for TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 70: SP/PT/FM/other TB treat
- **Risk:** SP/PT/FM/other
- **Category:** TB treat
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received for TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 4 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 4, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 71: OVP TB treat
- **Risk:** OVP
- **Category:** TB treat
- **Indicator:** Number of other vulnerable populations (OVPs) who received for TB treatment
- **Formula:** `sum of R.No 69 and 70`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 69 + R.No 70)

---

## R.No 72: PWID HIV-TB refer
- **Risk:** PWID
- **Category:** HIV-TB refer
- **Indicator:** Number of people who inject drugs (PWID) who refered for HIV-TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5 (HIV-TB), DateFr within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** 17
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 73: PWUD HIV-TB refer
- **Risk:** PWUD
- **Category:** HIV-TB refer
- **Indicator:** Number of people who use drug (PWUD) who refered for HIV-TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5, DateFr within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 74: SP/PT/FM/other HIV-TB refer
- **Risk:** SP/PT/FM/other
- **Category:** HIV-TB refer
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who refered for HIV-TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[DateFr] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5, DateFr within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, count_records

---

## R.No 75: OVP HIV-TB refer
- **Risk:** OVP
- **Category:** HIV-TB refer
- **Indicator:** Number of other vulnerable populations (OVPs) who refered for HIV-TB
- **Formula:** `sum of R.No 73 and 74`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 73 + R.No 74)

---

## R.No 76: PWID HIV-TB treat
- **Risk:** PWID
- **Category:** HIV-TB treat
- **Indicator:** Number of people who inject drugs (PWID) who received for HIV-TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 1`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 1 (PWID)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 77: PWUD HIV-TB treat
- **Risk:** PWUD
- **Category:** HIV-TB treat
- **Indicator:** Number of people who use drug (PWUD) who received for HIV-TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] = 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 = 2 (PWUD)
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 78: SP/PT/FM/other HIV-TB treat
- **Risk:** SP/PT/FM/other
- **Category:** HIV-TB treat
- **Indicator:** Number of Sexual partners, Spouses, family memebers and others who received for HIV-TB treatment
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[TreatmentDate] is not null and [03RService].[TreatmentDate] is within reporting period and [01Client].[Risk1] > 2`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5, TreatmentDate is not null, TreatmentDate within reporting period, Risk1 > 2
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_risk, filter_by_service, filter_by_period, filter_treatment_received, count_records

---

## R.No 79: OVP HIV-TB treat
- **Risk:** OVP
- **Category:** HIV-TB treat
- **Indicator:** Number of other vulnerable populations (OVPs) who received for HIV-TB treatment
- **Formula:** `sum of R.No 77 and 78`
- **Tables:** (Calculated from other KPIs)
- **Aggregation:** SUM of other KPIs
- **Filters:** (N/A - derived)
- **Joins:** (N/A - derived)
- **Mx ID:** (empty)
- **Helper Functions Needed:** sum_kpis (R.No 77 + R.No 78)

---

## R.No 80: NS distribute
- **Risk:** NS
- **Category:** NS distribute
- **Indicator:** Number of sterile injecting equipment distributed to people who inject drugs (3cc/1cc + LDS)
- **Formula:** `SUM([NSDist_3cc] + [NSD 1cc] + [NSDist_lds]) from [02IService] where [ISDate] within reporting period`
- **Tables:** 02IService
- **Aggregation:** SUM
- **Filters:** ISDate within reporting period
- **Joins:** None
- **Mx ID:** 18
- **Helper Functions Needed:** filter_by_period, sum_columns
- **Note:** Sums three needle/syringe distribution columns

---

## R.No 81: NS return
- **Risk:** NS
- **Category:** NS return
- **Indicator:** Number of used injecting equipment recollected (needle and syringe)
- **Formula:** `SUM([NSReturn_3cc] + [NR 1cc] + [NSReturn_lds]) from [02IService] where [ISDate] within reporting period`
- **Tables:** 02IService
- **Aggregation:** SUM
- **Filters:** ISDate within reporting period
- **Joins:** None
- **Mx ID:** 19
- **Helper Functions Needed:** filter_by_period, sum_columns
- **Note:** Sums three needle/syringe return columns

---

## R.No 82: Condom
- **Risk:** Condom
- **Category:** Condom
- **Indicator:** Number of condoms distributed for free to all target end beneficiaries (KAPs)
- **Formula:** `SUM([Condom]) from [02IService] where [ISDate] within reporting period`
- **Tables:** 02IService
- **Aggregation:** SUM
- **Filters:** ISDate within reporting period
- **Joins:** None
- **Mx ID:** 20
- **Helper Functions Needed:** filter_by_period, sum_column

---

## R.No 83: MMT
- **Risk:** OST
- **Category:** MMT
- **Indicator:** Number of people who injected drugs who are referred for MMT through DIC and outreach (Non-Cummulative)
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 1 and [03RService].[DateFr] is within reporting period`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 1 (MMT), DateFr within reporting period
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** 21
- **Helper Functions Needed:** filter_by_service, filter_by_period, count_records

---

## R.No 84: BPN
- **Risk:** OST
- **Category:** BPN
- **Indicator:** Number of people who injected drugs who are referred for OST/BPN through DIC and outreach (Non-Cummulative)
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 18 and [03RService].[DateFr] is within reporting period`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 18 (BPN), DateFr within reporting period
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, filter_by_period, count_records

---

## R.No 85: Overdose
- **Risk:** Overdose
- **Category:** Overdose
- **Indicator:** Number of overdose case management
- **Formula:** `COUNT([02IService].CCode) from [02IService] join [01Client] on [02IService].CCode = [01Client].CCode where [02IService].[PHC] = 4 and [ISDate] within reporting period`
- **Tables:** 02IService, 01Client
- **Aggregation:** COUNT
- **Filters:** PHC = 4 (overdose management), ISDate within reporting period
- **Joins:** 02IService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_phc, filter_by_period, count_records

---

## R.No 86: PSEA Training
- **Risk:** PSEA
- **Category:** Training
- **Indicator:** Number of staff and some peer/volunteers in the organization who have attended PSEA training during the reporting period
- **Formula:** `COUNT(sessions) + SUM(Male+Female participants) from [04HEService] where [Service]=12`
- **Tables:** 04HEService
- **Aggregation:** COUNT sessions + SUM participants
- **Filters:** Service = 12 (PSEA training)
- **Joins:** None
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, count_sessions, sum_participants
- **Note:** Composite metric: number of sessions + total participants

---

## R.No 87: PSEA Session
- **Risk:** PSEA
- **Category:** Session
- **Indicator:** Number of PSEA awareness session conducted during the reporting period
- **Formula:** `COUNT(sessions) + SUM(Male+Female participants) from [04HEService] where [Service]=18`
- **Tables:** 04HEService
- **Aggregation:** COUNT sessions + SUM participants
- **Filters:** Service = 18 (PSEA awareness)
- **Joins:** None
- **Mx ID:** 22
- **Helper Functions Needed:** filter_by_service, count_sessions, sum_participants
- **Note:** Composite metric: number of sessions + total participants

---

## R.No 88: YPO Supervision
- **Risk:** YPO
- **Category:** Supervision
- **Indicator:** Number of supportive supervision conducted by YPO team during this reporting period
- **Formula:** `COUNT(records) from [04HEService] where [Service] = 17`
- **Tables:** 04HEService
- **Aggregation:** COUNT
- **Filters:** Service = 17 (YPO supervision)
- **Joins:** None
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, count_records

---

## R.No 89: HE Session
- **Risk:** HE
- **Category:** Session
- **Indicator:** Number of HE/IEC/BCC session conducted
- **Formula:** `COUNT(records) from [04HEService] where [Service] = 1`
- **Tables:** 04HEService
- **Aggregation:** COUNT
- **Filters:** Service = 1 (HE/IEC/BCC)
- **Joins:** None
- **Mx ID:** 23
- **Helper Functions Needed:** filter_by_service, count_records

---

## R.No 90: PE Training
- **Risk:** PE
- **Category:** Training
- **Indicator:** Number of PE training conducted
- **Formula:** `COUNT(records) from [04HEService] where [Service] = 2`
- **Tables:** 04HEService
- **Aggregation:** COUNT
- **Filters:** Service = 2 (PE training)
- **Joins:** None
- **Mx ID:** 24
- **Helper Functions Needed:** filter_by_service, count_records

---

## R.No 91: Active PE
- **Risk:** PE
- **Category:** Active PE
- **Indicator:** Number of PE trained and supported recruited in the respective project sites
- **Formula:** `COUNT(distinct PECode) from [PE] where [Status] = 1 (last month of reporting period only)`
- **Tables:** PE
- **Aggregation:** COUNT DISTINCT
- **Filters:** Status = 1 (active), last month of reporting period only
- **Joins:** None
- **Mx ID:** 25
- **Helper Functions Needed:** filter_by_status, filter_last_month, count_distinct_pe
- **Note:** Snapshot at end of reporting period, not cumulative

---

## R.No 92: ICG Session
- **Risk:** ICG
- **Category:** Session
- **Indicator:** Number ICG group meeting/session conducted
- **Formula:** `COUNT(records) from [04HEService] where [Service] = 6`
- **Tables:** 04HEService
- **Aggregation:** COUNT
- **Filters:** Service = 6 (ICG meetings)
- **Joins:** None
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, count_records

---

## R.No 93: ICG Member
- **Risk:** ICG
- **Category:** Member
- **Indicator:** Number of ICG group members
- **Formula:** `COUNT(distinct ICGCode) from [ICG] where [Status] = 1 (last month of reporting period only)`
- **Tables:** ICG
- **Aggregation:** COUNT DISTINCT
- **Filters:** Status = 1 (active), last month of reporting period only
- **Joins:** None
- **Mx ID:** 26
- **Helper Functions Needed:** filter_by_status, filter_last_month, count_distinct_icg
- **Note:** Snapshot at end of reporting period, not cumulative

---

## R.No 94: ART+MMT
- **Risk:** ART+MMT
- **Category:** ART+MMT
- **Indicator:** Number of clients currently taking both ART and MMT
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] join [03RService] as r_art on [01Client].CCode = r_art.CCode join [03RService] as r_mmt on [01Client].CCode = r_mmt.CCode where r_art.[Service] = 2 and r_art.[TreatmentDate] is not null and r_mmt.[Service] = 1 and r_mmt.[TreatmentDate] is not null`
- **Tables:** 01Client, 03RService (aliased twice: r_art, r_mmt)
- **Aggregation:** COUNT DISTINCT
- **Filters:** Service = 2 (ART) with TreatmentDate not null, Service = 1 (MMT) with TreatmentDate not null
- **Joins:** 01Client.CCode = r_art.CCode AND 01Client.CCode = r_mmt.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, filter_treatment_received, count_distinct_clients
- **Note:** Self-join on 03RService to find clients on both ART and MMT

---

## R.No 95: HIV-TB Co-infection
- **Risk:** Co-infection
- **Category:** HIV-TB
- **Indicator:** Number of Co-infection clients with HIV & TB
- **Formula:** `COUNT([03RService].CCode) from [03RService] join [01Client] on [03RService].CCode = [01Client].CCode where [03RService].[Service] = 5 and [03RService].[TreatmentDate] is not null`
- **Tables:** 03RService, 01Client
- **Aggregation:** COUNT
- **Filters:** Service = 5 (HIV-TB), TreatmentDate is not null
- **Joins:** 03RService.CCode = 01Client.CCode
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_service, filter_treatment_received, count_records

---

## R.No 96: HIV-HBV Co-infection
- **Risk:** Co-infection
- **Category:** HIV-HBV
- **Indicator:** Number of Co-infection clients with HIV & HBV
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where ([Previous HTC Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] in (1;3;5;7;12;15;16;18) and [Results] = 1)) and ([Previous HBV Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] = 2 and [Results] = 1))`
- **Tables:** 01Client, 05HIV (subqueries)
- **Aggregation:** COUNT DISTINCT
- **Filters:** (Previous HTC Status = 1 OR HIV positive test result) AND (Previous HBV Status = 1 OR HBV positive test result)
- **Joins:** Subqueries with IN clause
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_previous_status, filter_by_testing_for, filter_by_result, count_distinct_clients
- **Note:** Checks both baseline status fields and test results

---

## R.No 97: HIV-HCV Co-infection
- **Risk:** Co-infection
- **Category:** HIV-HCV
- **Indicator:** Number of Co-infection clients with HIV & HCV
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where ([Previous HTC Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] in (1;3;5;7;12;15;16;18) and [Results] = 1)) and ([Previous HCV Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] = 4 and [Results] = 1))`
- **Tables:** 01Client, 05HIV (subqueries)
- **Aggregation:** COUNT DISTINCT
- **Filters:** (Previous HTC Status = 1 OR HIV positive test result) AND (Previous HCV Status = 1 OR HCV positive test result)
- **Joins:** Subqueries with IN clause
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_previous_status, filter_by_testing_for, filter_by_result, count_distinct_clients
- **Note:** Checks both baseline status fields and test results

---

## R.No 98: HIV-HBV-HCV Co-infection
- **Risk:** Co-infection
- **Category:** HIV-HBV-HCV
- **Indicator:** Number of Co-infection clients with HIV, HBV & HCV
- **Formula:** `COUNT(distinct [01Client].CCode) from [01Client] where ([Previous HTC Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] in (1;3;5;7;12;15;16;18) and [Results] = 1)) and ([Previous HBV Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] = 2 and [Results] = 1)) and ([Previous HCV Status] = 1 or [01Client].CCode in (select CCode from [05HIV] where [Testing_for] = 4 and [Results] = 1))`
- **Tables:** 01Client, 05HIV (subqueries)
- **Aggregation:** COUNT DISTINCT
- **Filters:** (Previous HTC Status = 1 OR HIV positive) AND (Previous HBV Status = 1 OR HBV positive) AND (Previous HCV Status = 1 OR HCV positive)
- **Joins:** Subqueries with IN clause
- **Mx ID:** (empty)
- **Helper Functions Needed:** filter_by_previous_status, filter_by_testing_for, filter_by_result, count_distinct_clients
- **Note:** Triple co-infection requiring all three conditions

---

## Summary Statistics

### KPIs by Risk Group
- **PWID**: 24 KPIs (R.No 1, 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 54, 58, 62, 63, 64, 68, 72, 76)
- **PWUD**: 20 KPIs (R.No 3, 7, 11, 15, 19, 23, 27, 31, 35, 39, 43, 47, 51, 55, 59, 65, 69, 73, 77)
- **SP/PT/FM/other**: 20 KPIs (R.No 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 66, 70, 74, 78)
- **OVP**: 18 KPIs (R.No 5, 9, 13, 17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 57, 61, 67, 71, 75, 79)
- **Other**: 16 KPIs (NS, Condom, OST, Overdose, PSEA, YPO, HE, PE, ICG, ART+MMT, Co-infections)

### KPIs by Aggregation Type
- **COUNT DISTINCT**: 25 KPIs (client reach and unique counts)
- **COUNT**: 53 KPIs (service records, test results, referrals)
- **SUM**: 3 KPIs (needles, condoms)
- **SUM of other KPIs**: 17 KPIs (OVP aggregates)

### Mx IDs Assigned
- 26 unique Mx IDs (1-26)
- 72 KPIs have no Mx ID assigned

### KPIs Requiring Special Logic
- **Earliest occurrence only**: 8 KPIs (R.No 6, 7, 8, 14, 15, 16) - HTS indicators
- **Last month of reporting period only**: 2 KPIs (R.No 91, 93) - Active PE, ICG Members
- **Subqueries with IN clause**: 3 KPIs (R.No 96, 97, 98) - Co-infection indicators
- **Self-join on 03RService**: 1 KPI (R.No 94) - ART+MMT
- **Composite metrics**: 2 KPIs (R.No 86, 87) - PSEA sessions + participants

---

## End of Document
