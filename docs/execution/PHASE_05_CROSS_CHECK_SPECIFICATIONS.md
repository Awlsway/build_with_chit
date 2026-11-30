# Phase 5 Cross-Check Specifications - All 60 CCIDs

**Version:** 1.0  
**Date:** 26 November 2026  
**Source:** D:\LAN\server\metrics-clinical.ts (checkpoint 945ed94d)  
**Reference:** D:\LAN\docs\REBUILD_WITH_LOVE\02_Existing_Heart.md Section 12

---

## Overview

- **Total rules:** 60
- **CCIDs:** 1-71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47
- **Categories:** 
  - MIS checks (data quality within clinical tables)
  - LMIS checks (logistics inventory reconciliation)
  - MIS-LMIS reconciliation (compare clinical consumption with logistics)
  - CBS checks (community-based service validation)

---

## CCID 1: Not get Service at Registered Date

- **Description:** Not get Service at Registered Date
- **Source Line:** 659 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, 02IService
- **Logic:**
  - Find earliest service date (MIN(ISDate)) per client
  - Compare with registration date (RDate)
  - Flag if dates differ by more than 24 hours
- **Filters:** Per-client grouping (CCode)
- **Comparison:** `Math.abs(regTime - serviceTime) > 24 * 60 * 60 * 1000`
- **Clues:** `Client ${CCode}: Reg Date (${RDate}) vs Service Date (${ISDate})`
- **Helper Functions:** Date parsing, per-client aggregation

---

## CCID 2: No Condom Distributed

- **Description:** No Condom Distributed
- **Source Line:** 674 (metrics-clinical.ts)
- **Category:** MIS - Distribution
- **Tables:** 02IService
- **Logic:**
  - Calculate total condoms distributed per client across all visits
  - SUM(Condom) grouped by CCode
  - Flag if total equals zero
- **Filters:** Clients with service visits
- **Comparison:** `SUM(Condom) === 0`
- **Clues:** `Client ${CCode}: Total condom distributed across all visits is 0`
- **Helper Functions:** Per-client aggregation

---

## CCID 3: No NS(3cc,1cc,LDS) Distributed

- **Description:** No NS(3cc,1cc,LDS) Distributed
- **Source Line:** 691 (metrics-clinical.ts)
- **Category:** MIS - Distribution
- **Tables:** 02IService
- **Logic:**
  - Filter to PWID clients only (Risk1 = 1)
  - Calculate total syringes: SUM(NSDist_3cc + NSDist_lds + "NSD 1cc")
  - Group by CCode
  - Flag if total equals zero
- **Filters:** `Risk1 === 1` (PWID only)
- **Comparison:** `SUM(all syringe types) === 0`
- **Clues:** `Client ${CCode}: PWID client received service but total syringes distributed is 0`
- **Helper Functions:** Per-client aggregation with risk filtering

---

## CCID 4: B testing to previously B Positive or Vaccinated

- **Description:** B testing to previously B Positive or Vaccinated
- **Source Line:** 703 (metrics-clinical.ts)
- **Category:** MIS - Hep B
- **Tables:** 01Client, 02IService
- **Logic:**
  - Find service visits with Testing_B = 1
  - Join with client registry on CCode
  - Flag if client's Previous HBV Status = 1 (Positive/Vaccinated)
- **Filters:** `Testing_B === 1`, `Previous HBV Status === 1`
- **Comparison:** Test administered despite known positive/vaccinated status
- **Clues:** `Client ${CCode}: Screened for Hep B on ${ISDate} but previously recorded Hep B Positive`
- **Helper Functions:** Client lookup by CCode

---

## CCID 5: C testing to previously C Positive

- **Description:** C testing to previously C Positive
- **Source Line:** 715 (metrics-clinical.ts)
- **Category:** MIS - Hep C
- **Tables:** 01Client, 02IService
- **Logic:**
  - Find service visits with Testing_C = 1
  - Join with client registry on CCode
  - Flag if client's Previous HCV Status = 1 (Positive)
- **Filters:** `Testing_C === 1`, `Previous HCV Status === 1`
- **Comparison:** Test administered despite known positive status
- **Clues:** `Client ${CCode}: Screened for Hep C on ${ISDate} but previously recorded Hep C Positive`
- **Helper Functions:** Client lookup by CCode

---

## CCID 6: HIV testing to previously HIV Positive

- **Description:** HIV testing to previously HIV Positive
- **Source Line:** 735 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 01Client, 02IService, 05HIV
- **Logic:**
  - Build exclusion set: clients with 05HIV.Remark starting with 'H'
  - Find service visits with Testing = 1 (excluding excluded clients)
  - Join with client registry on CCode
  - Flag if client's Previous HTC Status = 1 (HIV Positive)
- **Filters:** `Testing === 1`, `Previous HTC Status === 1`, exclude Remark starting with 'H'
- **Comparison:** Test administered despite known HIV positive status
- **Clues:** `Client ${CCode}: Screened for HIV on ${ISDate} but previously recorded HIV Positive`
- **Special:** Excludes clients with Remark starting with 'H' in 05HIV
- **Helper Functions:** Client lookup, remark exclusion builder

---

## CCID 7: ART still taking but no ART Code

- **Description:** ART still taking but no ART Code
- **Source Line:** 744 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 03RService
- **Logic:**
  - Find referral records with Service = 2 (ART) and CurrentStatus = 1 (active)
  - Flag if ARTCode is missing or blank
- **Filters:** `Service === 2`, `CurrentStatus === 1`, `!ARTCode || ARTCode.trim() === ""`
- **Comparison:** Row-level check
- **Clues:** `Client ${CCode}: On ART treatment but ART code is missing`
- **Helper Functions:** None (direct row scan)

---

## CCID 8: MMT Still taking but no MMT Code

- **Description:** MMT Still taking but no MMT Code
- **Source Line:** 753 (metrics-clinical.ts)
- **Category:** MIS - Methadone
- **Tables:** 03RService
- **Logic:**
  - Find referral records with Service = 1 (MMT) and CurrentStatus = 1 (active)
  - Flag if MMTCode is missing or blank
- **Filters:** `Service === 1`, `CurrentStatus === 1`, `!MMTCode || MMTCode.trim() === ""`
- **Comparison:** Row-level check
- **Clues:** `Client ${CCode}: On MMT treatment but MMT code is missing`
- **Helper Functions:** None (direct row scan)

---

## CCID 9: Risk, Age, Gender and Township difference among tables

- **Description:** Risk, Age, Gender and Township difference among tables
- **Source Line:** 765 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, 02IService, 03RService
- **Logic:**
  - For each service visit, join with client registry
  - Compare Genders and Age between service and registry
  - Flag if Gender differs OR Age differs by more than 5 years
- **Filters:** Per-service-visit check
- **Comparison:** `Genders !== cl.Genders || Math.abs(Age - cl.Age) > 5`
- **Clues:** `Client ${CCode}: Gender/Age mismatch in Daily Service (Gender:${s.Genders}, Age:${s.Age}) vs Register (Gender:${cl.Genders}, Age:${cl.Age})`
- **Helper Functions:** Client lookup by CCode

---

## CCID 10: PLHA who need HIV/TB Screening

- **Description:** PLHA who need HIV/TB Screening
- **Source Line:** 790 (metrics-clinical.ts)
- **Category:** MIS - TB & HIV/TB
- **Tables:** 01Client, 02IService, 05HIV
- **Logic:**
  - Build set of HIV-positive clients from:
    - 01Client: Previous HTC Status = 1 OR ART Status = 1
    - 05HIV: Testing_for in HIV codes AND Results = 1
  - For each HIV-positive client, check all service visits
  - Flag if no visit has "HIV/TB" in Screening column
- **Filters:** HIV-positive clients, Screening column check
- **Comparison:** No visit with Screening containing "HIV/TB"
- **Clues:** `Client ${CCode}: HIV positive client but no "HIV/TB" screening recorded in any visit`
- **Helper Functions:** HIV testing code checker, per-client visit aggregation

---

## CCID 11: Registered but no TB screening

- **Description:** Registered but no TB screening
- **Source Line:** 801 (metrics-clinical.ts)
- **Category:** MIS - TB & HIV/TB
- **Tables:** 01Client, 02IService
- **Logic:**
  - For each registered client with service visits
  - Check if any visit has non-blank Screening column
  - Flag if all Screening values are blank or missing
- **Filters:** Clients with service visits, Screening column check
- **Comparison:** No visits with non-empty Screening
- **Clues:** `Client ${CCode}: Registered but no TB screening documented in service visits`
- **Helper Functions:** Per-client visit aggregation

---

## CCID 12: Count of B testing in Service different with count of B testing in Testing & Results

- **Description:** Count of B testing in Service different with count of B testing in Testing & Results
- **Source Line:** 820 (metrics-clinical.ts)
- **Category:** MIS - Hep B
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Testing_B = 1, grouped by CCode
  - Count test logs with Testing_for in [2,3,6,7,13,15,17,18], grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: Hep B tests in services (${sCount}) !== tests in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation, HBV testing_for codes

---

## CCID 13: Count of C testing in Service different with count of C testing inTesting & Results

- **Description:** Count of C testing in Service different with count of C testing inTesting & Results
- **Source Line:** 839 (metrics-clinical.ts)
- **Category:** MIS - Hep C
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Testing_C = 1, grouped by CCode
  - Count test logs with Testing_for in [4,5,6,7,14,16,17,18], grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: Hep C tests in services (${sCount}) !== tests in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation, HCV testing_for codes

---

## CCID 14: Count of HIV testing in Service different with count of HIV testing in Testing & Results

- **Description:** Count of HIV testing in Service different with count of HIV testing in Testing & Results
- **Source Line:** 858 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Testing = 1, grouped by CCode
  - Count test logs with Testing_for in [1,3,5,7,12,15,16,18], grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: HIV tests in services (${sCount}) !== tests in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation, HIV testing_for codes

---

## CCID 16: NAP Repeater clients

- **Description:** NAP Repeater clients
- **Source Line:** 877 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Build exclusion set: clients with 05HIV.Remark starting with 'H'
  - Find service visits with Retesting NAP = 1 (excluding excluded clients)
  - Collect unique CCodes
- **Filters:** `Retesting NAP === 1`, exclude Remark starting with 'H'
- **Comparison:** Presence of NAP repeater flag
- **Clues:** `Client ${CCode} is recorded as a NAP Repeater`
- **Special:** Excludes clients with Remark starting with 'H' in 05HIV
- **Helper Functions:** Remark exclusion builder

---

## CCID 17: Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results

- **Description:** Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results
- **Source Line:** 892 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Retesting NAP = 1, grouped by CCode
  - Count test logs with Retesting NAP = 1, grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: NAP repeater count in services (${sCount}) !== in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation

---

## CCID 18: Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results

- **Description:** Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results
- **Source Line:** 907 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Retesting GF = 1, grouped by CCode
  - Count test logs with Retesting GF = 1, grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: GF repeater count in services (${sCount}) !== in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation

---

## CCID 19: HIV retested within 3 months

- **Description:** HIV retested within 3 months
- **Source Line:** 935 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Build exclusion set: clients with 05HIV.Remark starting with 'H'
  - For each client (excluding excluded), collect all HIV testing visits (Testing = 1)
  - Sort visits by ISDate ascending
  - Check consecutive visit pairs
  - Flag if any pair is less than 90 days apart
- **Filters:** `Testing === 1`, exclude Remark starting with 'H'
- **Comparison:** `diffDays < 90` between consecutive HIV tests
- **Clues:** `Client ${CCode}: Retested for HIV within ${diffDays} days (${date1} & ${date2})`
- **Special:** Excludes clients with Remark starting with 'H' in 05HIV
- **Helper Functions:** Remark exclusion builder, per-client visit sorting

---

## CCID 20: B is not tested but First time vaccination is done

- **Description:** B is not tested but First time vaccination is done
- **Source Line:** 948 (metrics-clinical.ts)
- **Category:** MIS - Hep B
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Find clients with First Time Vacc = 1 in any service visit
  - For each such client, check entire service history AND testing log
  - Flag if no Testing_B = 1 in services AND no Testing_for in [2,3,6,7,13,15,17,18] in testing log
- **Filters:** `First Time Vacc === 1`, no HBV tests in history
- **Comparison:** Vaccination without prior test
- **Clues:** `Client ${CCode}: Administered 1st dose Hep B vaccine without any Hep B test in history`
- **Helper Functions:** Per-client history check across tables

---

## CCID 23: Vaccination service to B Positive client

- **Description:** Vaccination service to B Positive client
- **Source Line:** 961 (metrics-clinical.ts)
- **Category:** MIS - Hep B
- **Tables:** 01Client, 02IService
- **Logic:**
  - Find service visits with any vaccination flag = 1 (First/Second/Third Time Vacc)
  - Join with client registry on CCode
  - Flag if client's Previous HBV Status = 1 (Positive)
- **Filters:** Any vaccination flag = 1, `Previous HBV Status === 1`
- **Comparison:** Vaccination administered to known positive client
- **Clues:** `Client ${CCode}: Received Hep B vaccination on ${ISDate} but is previously Hep B Positive`
- **Helper Functions:** Client lookup by CCode

---

## CCID 24: Previously HIV status is known and HIV testing done but 0 in GF Retesting

- **Description:** Previously HIV status is known and HIV testing done but 0 in GF Retesting
- **Source Line:** 974 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 01Client, 02IService
- **Logic:**
  - Find service visits with Testing = 1 and (Retesting GF = 0 or null)
  - Join with client registry on CCode
  - Flag if client's Previous HTC Status is not 3 (Unknown) and not null
- **Filters:** `Testing === 1`, `Retesting GF === 0 or null`, `Previous HTC Status !== 3 and not null`
- **Comparison:** Known status but GF retesting not marked
- **Clues:** `Client ${CCode}: HIV status is known (${statusLabel}), but GF retesting is recorded as 0/null during test on ${ISDate}`
- **Helper Functions:** Client lookup by CCode

---

## CCID 25: ART refer date in Service different ART refer date in Referral Service

- **Description:** ART refer date in Service different ART refer date in Referral Service
- **Source Line:** 986 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService, 03RService
- **Logic:**
  - Find service visits with Ref_ART = 1
  - For each, search for matching referral: CCode match, Service = 2, DateFr within 24 hours of ISDate
  - Flag if no matching referral found
- **Filters:** `Ref_ART === 1`, date tolerance ≤ 24 hours
- **Comparison:** Referral flag in service without corresponding referral log
- **Clues:** `Client ${CCode}: ART referral in services on ${ISDate} has no matching referral service log entry`
- **Helper Functions:** Cross-table date matching with tolerance

---

## CCID 26: MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)

- **Description:** MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year)
- **Source Line:** 998 (metrics-clinical.ts)
- **Category:** MIS - Methadone
- **Tables:** 02IService, 03RService
- **Logic:**
  - Find service visits with Ref_MMT = 1
  - For each, search for matching referral: CCode match, Service = 1, DateFr within 24 hours of ISDate
  - Flag if no matching referral found
- **Filters:** `Ref_MMT === 1`, date tolerance ≤ 24 hours
- **Comparison:** Referral flag in service without corresponding referral log
- **Clues:** `Client ${CCode}: MMT referral in services on ${ISDate} has no matching referral service log entry`
- **Helper Functions:** Cross-table date matching with tolerance

---

## CCID 27: TB refer date in Service is different TB refer date in Referral Service

- **Description:** TB refer date in Service is different TB refer date in Referral Service
- **Source Line:** 1010 (metrics-clinical.ts)
- **Category:** MIS - TB & HIV/TB
- **Tables:** 02IService, 03RService
- **Logic:**
  - Find service visits with Ref_TB = 1
  - For each, search for matching referral: CCode match, Service = 4, DateFr within 24 hours of ISDate
  - Flag if no matching referral found
- **Filters:** `Ref_TB === 1`, date tolerance ≤ 24 hours
- **Comparison:** Referral flag in service without corresponding referral log
- **Clues:** `Client ${CCode}: TB referral in services on ${ISDate} has no matching referral service log entry`
- **Helper Functions:** Cross-table date matching with tolerance

---

## CCID 28: HIV/TB refer date in Service different HIV/TB refer date in Referral Service

- **Description:** HIV/TB refer date in Service different HIV/TB refer date in Referral Service
- **Source Line:** 1022 (metrics-clinical.ts)
- **Category:** MIS - TB & HIV/TB
- **Tables:** 02IService, 03RService
- **Logic:**
  - Find service visits with Ref_HIV_TB = 1
  - For each, search for matching referral: CCode match, Service = 5, DateFr within 24 hours of ISDate
  - Flag if no matching referral found
- **Filters:** `Ref_HIV_TB === 1`, date tolerance ≤ 24 hours
- **Comparison:** Referral flag in service without corresponding referral log
- **Clues:** `Client ${CCode}: HIV/TB referral in services on ${ISDate} has no matching referral service log entry`
- **Helper Functions:** Cross-table date matching with tolerance

---

## CCID 29: Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results

- **Description:** Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results
- **Source Line:** 1041 (metrics-clinical.ts)
- **Category:** MIS - Syphilis
- **Tables:** 02IService, 05HIV
- **Logic:**
  - Count service visits with Syphilis Testing = 1, grouped by CCode
  - Count test logs with Testing_for in [11,12,13,14,15,16,17,18], grouped by CCode
  - Flag if counts differ
- **Filters:** Per-client grouping
- **Comparison:** `serviceCount !== testLogCount`
- **Clues:** `Client ${CCode}: Syphilis tests in services (${sCount}) !== tests in testing logs (${tCount})`
- **Helper Functions:** Per-client count aggregation, Syphilis testing_for codes

---

## CCID 30: HE Session Participants different between Service and Meeting & Session

- **Description:** HE Session Participants different between Service and Meeting & Session
- **Source Line:** 1050 (metrics-clinical.ts)
- **Category:** MIS - Session
- **Tables:** 04HEService
- **Logic:**
  - Find HE sessions with Service = 1 (Health Education)
  - Calculate total participants: Male + Female
  - Flag if total equals zero
- **Filters:** `Service === 1`, participant count = 0
- **Comparison:** `SUM(Male + Female) === 0`
- **Clues:** `HE Session ID ${GSID} on ${GSDate}: 0 participants recorded`
- **Helper Functions:** None (direct row scan)

---

## CCID 31: Registered without full information of previous status(HIV,B,C,ART,MMT)

- **Description:** Registered without full information of previous status(HIV,B,C,ART,MMT)
- **Source Line:** 1064 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client
- **Logic:**
  - For each client, check status fields: Previous HTC Status, Previous HBV Status, Previous HCV Status, ART Status, MMT Status
  - Flag if any field is null or undefined
- **Filters:** Row-level check for null/undefined status fields
- **Comparison:** Any required status field missing
- **Clues:** `Client ${CCode}: Incomplete historical registry details (HTC:${htc}, HBV:${hbv}, HCV:${hcv}, ART:${art}, MMT:${mmt})`
- **Helper Functions:** None (direct row scan)

---

## CCID 32: PE training Participants different between Service and Meeting & Session

- **Description:** PE training Participants different between Service and Meeting & Session
- **Source Line:** 1073 (metrics-clinical.ts)
- **Category:** MIS - Session
- **Tables:** 04HEService
- **Logic:**
  - Find PE training sessions with Service = 2 (Peer Education Training)
  - Calculate total participants: Male + Female
  - Flag if total equals zero
- **Filters:** `Service === 2`, participant count = 0
- **Comparison:** `SUM(Male + Female) === 0`
- **Clues:** `PE Training ID ${GSID} on ${GSDate}: 0 participants recorded`
- **Helper Functions:** None (direct row scan)

---

## CCID 33: Drop Out information Incomplete in Referral Service

- **Description:** Drop Out information Incomplete in Referral Service
- **Source Line:** 1095 (metrics-clinical.ts)
- **Category:** MIS - Refer
- **Tables:** 03RService
- **Logic:**
  - Find referral records where CCode is blank or empty
  - For each, check ALL columns starting with 'D'
  - Flag if CCode is blank AND any D-columns are also blank
- **Filters:** `CCode blank or empty`, D-columns blank
- **Comparison:** Incomplete dropout data (missing both CCode and D-columns)
- **Clues:** `Referral ${SSID}: Dropout info incomplete — CCode blank, and D-columns missing: ${blankDColumns.join(", ")}`
- **Helper Functions:** Dynamic column scanning for 'D' prefix

---

## CCID 37: DateTo is not within 2026

- **Description:** DateTo is not within 2026
- **Source Line:** 1107 (metrics-clinical.ts)
- **Category:** MIS - Refer
- **Tables:** 03RService
- **Logic:**
  - For each referral record with DateTo
  - Parse DateTo and check year
  - Flag if year is not 2026 (the active reporting year)
- **Filters:** DateTo present and parseable
- **Comparison:** `d.getFullYear() !== 2026`
- **Clues:** `Client ${CCode} Referral ${SSID}: DateTo (${DateTo}) is not in active year 2026`
- **Helper Functions:** Date parsing and year extraction

---

## CCID 38: Not Registered but in Service table

- **Description:** Not Registered but in Service table
- **Source Line:** 1116 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, 02IService
- **Logic:**
  - For each service visit with CCode
  - Check if CCode exists in client registry
  - Flag if not found
- **Filters:** Service visits with CCode not in registry
- **Comparison:** Set difference (CCode in services but not in clients)
- **Clues:** `Visit ID ${ISID}: Client Code ${CCode} not found in registration table`
- **Helper Functions:** Client registry lookup

---

## CCID 39: Not Registered but in Testing & Result table

- **Description:** Not Registered but in Testing & Result table
- **Source Line:** 1125 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, 05HIV
- **Logic:**
  - For each test log with CCode
  - Check if CCode exists in client registry
  - Flag if not found
- **Filters:** Test logs with CCode not in registry
- **Comparison:** Set difference (CCode in testing but not in clients)
- **Clues:** `Test ID ${recordID}: Client Code ${CCode} not found in registration table`
- **Helper Functions:** Client registry lookup

---

## CCID 40: Not Registered but in PE table

- **Description:** Not Registered but in PE table
- **Source Line:** 1134 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, PE
- **Logic:**
  - For each PE log entry with PECode
  - Check if PECode exists in client registry
  - Flag if not found
- **Filters:** PE entries with PECode not in registry
- **Comparison:** Set difference (PECode in PE but not in clients)
- **Clues:** `PE Code ${PECode} in active PEs list not found in registration table`
- **Helper Functions:** Client registry lookup

---

## CCID 41: Not Registered but in ICG table

- **Description:** Not Registered but in ICG table
- **Source Line:** 1143 (metrics-clinical.ts)
- **Category:** MIS - Contact
- **Tables:** 01Client, ICG
- **Logic:**
  - For each ICG log entry with ICGCode
  - Check if ICGCode exists in client registry
  - Flag if not found
- **Filters:** ICG entries with ICGCode not in registry
- **Comparison:** Set difference (ICGCode in ICG but not in clients)
- **Clues:** `ICG Code ${ICGCode} in active ICG members list not found in registration table`
- **Helper Functions:** Client registry lookup

---

## CCID 42: Recollected is higher than Distributed

- **Description:** Recollected is higher than Distributed
- **Source Line:** 1163 (metrics-clinical.ts)
- **Category:** MIS - Distribution
- **Tables:** 02IService
- **Logic:**
  - For each client, calculate cumulative totals across all visits:
    - Total distributed: SUM(NSDist_3cc + NSDist_lds + "NSD 1cc")
    - Total returned: SUM(NSReturn_3cc + NSReturn_lds + "NR 1cc")
  - Flag if total returned > total distributed
- **Filters:** Per-client cumulative aggregation
- **Comparison:** `totalReturned > totalDistributed`
- **Clues:** `Client ${CCode}: Total recollected (${ret}) > total distributed (${dist})`
- **Helper Functions:** Per-client aggregation across all visits

---

## CCID 48: Different between CBS tested count in Testing and CBS testing by date

- **Description:** Different between CBS tested count in Testing and CBS testing by date
- **Source Line:** 1175 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 05HIV, 34CBS_testing
- **Logic:**
  - Find test logs with cbs = 1
  - For each, check if corresponding record exists in CBS testing log (match on CCode/Ccode)
  - Flag if not found
- **Filters:** `cbs === 1` in 05HIV
- **Comparison:** CBS flag set without CBS log entry
- **Clues:** `Client ${CCode}: HIV test log has CBS = 1, but no corresponding community testing log entry exists`
- **Helper Functions:** Cross-table CCode matching

---

## CCID 49: No Data Entry in PE table

- **Description:** No Data Entry in PE table
- **Source Line:** 1182 (metrics-clinical.ts)
- **Category:** MIS - Peer
- **Tables:** PE
- **Logic:**
  - Check if PE table has zero rows
  - Flag if empty
- **Filters:** Table-level check
- **Comparison:** `peLog.length === 0`
- **Clues:** `PE table is empty — no Peer Educator records have been entered`
- **Helper Functions:** None (table count)

---

## CCID 50: No Data Entry in ICG table

- **Description:** No Data Entry in ICG table
- **Source Line:** 1189 (metrics-clinical.ts)
- **Category:** MIS - ICG
- **Tables:** ICG
- **Logic:**
  - Check if ICG table has zero rows
  - Flag if empty
- **Filters:** Table-level check
- **Comparison:** `icgLog.length === 0`
- **Clues:** `ICG table is empty — no ICG records have been entered`
- **Helper Functions:** None (table count)

---

## CCID 51: different between MIS and LMIS (Determine)

- **Description:** different between MIS and LMIS (Determine)
- **Source Line:** 1520 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 05HIV, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Count tests with Determine = 1 in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "determine"
  - **Reconciliation month filter:** Test Date within selected month (not cumulative)
  - Flag if counts differ
- **Filters:** Reconciliation month only (selected-month logic)
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** `Discrepancy: Clinical MIS reported consumption of ${clinicalVal} vs. LMIS Logistics reported consumption of ${lmisVal}`
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["determine"])`

---

## CCID 52: different between MIS and LMIS (Combo/Dual)

- **Description:** different between MIS and LMIS (Combo/Dual)
- **Source Line:** 1525 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 05HIV, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Count tests with HIV/Syphillis_combo OR HIV/Syphilis_combo OR HIV_Syphilis_combo = 1 in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "combo"
  - **Reconciliation month filter:** Test Date within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["combo"])`

---

## CCID 53: different between MIS and LMIS (Uni-gold)

- **Description:** different between MIS and LMIS (Uni-gold)
- **Source Line:** 1530 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 05HIV, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Count tests with Uni-gold OR Unigold = 1 in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "uni-gold"
  - **Reconciliation month filter:** Test Date within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["uni-gold"])`

---

## CCID 54: different between MIS and LMIS (Stat pak)

- **Description:** different between MIS and LMIS (Stat pak)
- **Source Line:** 1535 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 05HIV, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Count tests with Stat-pak OR Statpak = 1 in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "stat-pak"
  - **Reconciliation month filter:** Test Date within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["stat-pak"])`

---

## CCID 55: different between MIS and LMIS (Syphillis)

- **Description:** different between MIS and LMIS (Syphillis)
- **Source Line:** 1540 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 05HIV, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Count tests with syphillisRDT OR syphilisRDT = 1 in reconciliation month
  - **LMIS:** Sum ConQty for items with EID = 8 (Syphilis essential ID)
  - **EID Mapping:** Syphilis = 8
  - **Reconciliation month filter:** Test Date within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 8
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(8)`

---

## CCID 56: different between MIS and LMIS (B test kit)

- **Description:** different between MIS and LMIS (B test kit)
- **Source Line:** 1545 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Sum Testing_B from services in reconciliation month
  - **LMIS:** Sum ConQty for items with EID = 6 (HBV essential ID) and Otype = 1
  - **EID Mapping:** HBV = 6
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 6, Otype = 1
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(6, 1)`

---

## CCID 57: different between MIS and LMIS (C test kit)

- **Description:** different between MIS and LMIS (C test kit)
- **Source Line:** 1550 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Sum Testing_C from services in reconciliation month
  - **LMIS:** Sum ConQty for items with EID = 7 (HCV essential ID) and Otype = 1
  - **EID Mapping:** HCV = 7
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 7, Otype = 1
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(7, 1)`

---

## CCID 58: different between MIS and LMIS (Condom)

- **Description:** different between MIS and LMIS (Condom)
- **Source Line:** 1555 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Sum Condom from services in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "condom"
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["condom"])`

---

## CCID 59: different between MIS and LMIS (3 cc)

- **Description:** different between MIS and LMIS (3 cc)
- **Source Line:** 1560 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Sum NSDist_3cc from services in reconciliation month
  - **LMIS:** Sum ConQty for items with:
    - EID = 1 (Syringe essential ID)
    - Otype = 1
    - Description contains one of: "3cc", "3 ml", "3ml"
    - Description excludes: "low dead", "lds", "1 ml", "1ml"
  - **EID Mapping:** Syringe variants = 1
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 1, Otype = 1, description keywords
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(1, 1, ["3cc", "3 ml", "3ml"], ["low dead", "lds", "1 ml", "1ml"])`

---

## CCID 60: different between MIS and LMIS (1 cc)

- **Description:** different between MIS and LMIS (1 cc)
- **Source Line:** 1565 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Sum "NSD 1cc" OR NSD_1cc from services in reconciliation month
  - **LMIS:** Sum ConQty for items with:
    - EID = 1 (Syringe essential ID)
    - Otype = 1
    - Description contains one of: "1cc", "1 ml", "1ml"
    - Description excludes: "low dead", "lds"
  - **EID Mapping:** Syringe variants = 1
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 1, Otype = 1, description keywords
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(1, 1, ["1cc", "1 ml", "1ml"], ["low dead", "lds"])`

---

## CCID 61: different between MIS and LMIS (low deadspace)

- **Description:** different between MIS and LMIS (low deadspace)
- **Source Line:** 1570 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description, 3Essential
- **Logic:**
  - **MIS:** Sum NSDist_lds from services in reconciliation month
  - **LMIS:** Sum ConQty for items with:
    - EID = 1 (Syringe essential ID)
    - Otype = 1
    - Description contains one of: "low dead", "lds"
  - **EID Mapping:** Syringe variants = 1
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only, EID = 1, Otype = 1, description keywords
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQtyByEssential(1, 1, ["low dead", "lds"])`

---

## CCID 62: different between MIS and LMIS (Water)

- **Description:** different between MIS and LMIS (Water)
- **Source Line:** 1575 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Sum DWater from services in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "water"
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["water"])`

---

## CCID 63: different between MIS and LMIS (Alcohol Swab)

- **Description:** different between MIS and LMIS (Alcohol Swab)
- **Source Line:** 1580 (metrics-clinical.ts)
- **Category:** MIS-LMIS Reconciliation
- **Tables:** 02IService, 7Consumption, 2Description
- **Logic:**
  - **MIS:** Sum AlcoSwab from services in reconciliation month
  - **LMIS:** Sum ConQty for items with Description containing "swab"
  - **Reconciliation month filter:** ISDate within selected month
  - Flag if counts differ
- **Filters:** Reconciliation month only
- **Comparison:** `clinicalCount !== lmisCount`
- **Clues:** Same as CCID 51
- **Helper Functions:** `isInReconciliationMonth()`, `getLmisQty(["swab"])`

---

## CCID 64: Refer for HIV-TB or TB but no CXR/Sputum

- **Description:** Refer for HIV-TB or TB but no CXR/Sputum
- **Source Line:** 1321 (metrics-clinical.ts)
- **Category:** MIS - Refer
- **Tables:** 03RService
- **Logic:**
  - Find referrals with Service = 4 (TB) OR Service = 5 (HIV/TB)
  - Flag if both CXR and Sputum are not true/checked
- **Filters:** `Service in [4, 5]`, `CXR !== true AND Sputum !== true`
- **Comparison:** TB referral without clinical investigations
- **Clues:** `Client ${CCode}: Referred for TB/HIV-TB on ${DateFr} but CXR and Sputum are both unchecked`
- **Helper Functions:** None (direct row scan)

---

## CCID 65: CBS test recorded but 05HIV.cbs not flagged

- **Description:** CBS test recorded but 05HIV.cbs not flagged
- **Source Line:** 1341 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 34CBS_testing, 05HIV
- **Logic:**
  - For each CBS testing record (CCode/Ccode)
  - Check if corresponding 05HIV record exists with cbs = 1
  - Flag if not found or cbs is not 1
- **Filters:** CBS testing records without matching HIV.cbs flag
- **Comparison:** CBS log entry without corresponding HIV cbs flag
- **Clues:** `Client ${ccode}: CBS test recorded on ${CBS_Test_Date} in 34CBS_testing but 05HIV.cbs is not marked as 1`
- **Helper Functions:** Cross-table CCode matching (case-insensitive)

---

## CCID 66: Duplicate CBS testing records

- **Description:** Duplicate CBS testing records
- **Source Line:** 1361 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 34CBS_testing
- **Logic:**
  - Group CBS testing records by CCode + CBS_Test_Date
  - Flag groups with more than one record
- **Filters:** Same client, same date
- **Comparison:** `GROUP BY CCode + CBS_Test_Date HAVING COUNT(*) > 1`
- **Clues:** `Client ${ccode}: Duplicate CBS test record on ${dateStr} (${count} entries)`
- **Helper Functions:** Grouping and duplicate detection

---

## CCID 67: Date mismatch between CBS testing and 05HIV

- **Description:** Date mismatch between CBS testing and 05HIV
- **Source Line:** 1382 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 34CBS_testing, 05HIV
- **Logic:**
  - For each CBS testing record with CBS_Test_Date
  - Find corresponding 05HIV record by CCode
  - Compare CBS_Test_Date with Testing Date
  - Flag if dates differ by more than 1 day
- **Filters:** Date difference > 1 day
- **Comparison:** `Math.abs(cbsDate - hivDate) > 1 day`
- **Clues:** `Client ${ccode}: CBS test date (${cbsDate}) differs from 05HIV test date (${hivDate})`
- **Helper Functions:** Cross-table CCode matching, date comparison

---

## CCID 68: Demographic mismatch between CBS testing and client registry

- **Description:** Demographic mismatch between CBS testing and client registry
- **Source Line:** 1405 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 34CBS_testing, 01Client
- **Logic:**
  - For each CBS testing record
  - Find corresponding client by CCode
  - Compare Age, Gender, Township
  - Flag if any demographic field differs
- **Filters:** Per-field comparison
- **Comparison:** Age, Gender, or Township mismatch
- **Clues:** `Client ${ccode}: Age(CBS=${cbs.Age}, Reg=${client.Age}), Gender(CBS=${cbs.Gender}, Reg=${client.Genders}), Township(CBS=${cbs.Township}, Reg=${client.Township})`
- **Helper Functions:** Client registry lookup, field-by-field comparison

---

## CCID 69: CBS tester code validation

- **Description:** CBS tester code validation
- **Source Line:** 1429 (metrics-clinical.ts)
- **Category:** MIS - CBS
- **Tables:** 34CBS_testing, 35CBS_tester
- **Logic:**
  - Build tester registry map by CBS_tester_code
  - For each CBS testing record:
    - Flag if TesterCode is missing/blank
    - Flag if TesterCode not found in tester registry
    - Flag if tester found but Active !== 1
- **Filters:** TesterCode validation
- **Comparison:** TesterCode exists in registry and is active
- **Clues:** 
  - `Client ${ccode}: CBS tester code is missing/blank`
  - `Client ${ccode}: CBS tester code '${code}' not found in tester registry`
  - `Client ${ccode}: CBS tester '${code}' (${name}) is not active (Active=${status})`
- **Helper Functions:** Tester registry lookup

---

## CCID 70: HIV positive result for client already known HIV-positive

- **Description:** HIV positive result for client already known HIV-positive
- **Source Line:** 1474 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 01Client, 05HIV
- **Logic:**
  - Build exclusion set: clients with any 05HIV.Remark starting with 'H'
  - Build prior positive dates map: earliest positive test per client
  - For each HIV-positive test (Testing_for in HIV codes, Results = 1):
    - Skip if client excluded
    - Check if client was already known positive:
      - Previous HTC Status = 1 at registration, OR
      - Earlier positive result in 05HIV
    - Flag if already known positive
- **Filters:** HIV testing codes [1,3,5,7,12,15,16,18], Results = 1, exclude Remark starting with 'H'
- **Comparison:** New positive result when already known positive
- **Clues:** `Client ${CCode}: HIV-positive result on ${date} (Testing_for=${code}) but already known HIV-positive (${source})`
- **Special:** Excludes clients with any Remark starting with 'H' in 05HIV
- **Helper Functions:** `isHivTestingCode()`, remark exclusion builder, prior positive date tracking

---

## CCID 71: Repeated HIV testing not marked as NAP retesting

- **Description:** Repeated HIV testing not marked as NAP retesting
- **Source Line:** 1506 (metrics-clinical.ts)
- **Category:** MIS - HIV and ART
- **Tables:** 02IService
- **Logic:**
  - Group service visits by CCode where Testing = 1 and date within reporting period
  - For clients with more than one HIV testing row:
    - Sort by ISDate ascending
    - First row can have Retesting NAP = 0/blank (acceptable)
    - Second and later rows MUST have Retesting NAP = 1
    - Flag clients where any later row has Retesting NAP !== 1
- **Filters:** `Testing === 1`, date within reporting period, multiple tests per client
- **Comparison:** Second/later HIV testing rows where Retesting NAP !== 1
- **Clues:** `Client ${CCode}: first HIV testing row on ${firstDate}; later HIV testing row(s) not marked as NAP retesting: ${invalidDates}`
- **Special:** This is the ONLY cross-check that explicitly handles "second/later HIV-testing service rows" after sorting by date
- **Helper Functions:** Per-client grouping, date sorting, slice-and-filter on later rows

---

## Special Rules Summary

### MIS-LMIS Reconciliation (CCIDs 51-63)

**Key Differences from Dashboard Logic:**

1. **Period:** Selected-month only (distinct from cumulative dashboard cutoff)
   - Use `isInReconciliationMonth()` helper
   - Filter: `reconciliationServices` and `reconciliationTests` (pre-filtered arrays)
   - Reconciliation month is passed as parameter (e.g., "2026-05" for May 2026)

2. **LMIS Lookup Methods:**
   - **Keyword-based:** `getLmisQty(keywords, excludeKeywords)` - for CCIDs 51-54, 58, 62-63
   - **Essential-based:** `getLmisQtyByEssential(essentialId, requiredOutType, includeKeywords, excludeKeywords)` - for CCIDs 55-57, 59-61

3. **EID Mappings:**
   - **Syringe variants:** EID = 1 (CCIDs 59, 60, 61)
   - **HBV:** EID = 6 (CCID 56)
   - **HCV:** EID = 7 (CCID 57)
   - **Syphilis:** EID = 8 (CCID 55)

4. **Description Keyword Matching:**
   - Case-insensitive substring matching
   - Multiple keyword support with inclusion/exclusion lists
   - Examples:
     - 3cc: include ["3cc", "3 ml", "3ml"], exclude ["low dead", "lds", "1 ml", "1ml"]
     - 1cc: include ["1cc", "1 ml", "1ml"], exclude ["low dead", "lds"]
     - LDS: include ["low dead", "lds"], no exclusions

5. **Otype Filter:**
   - Used in essential-based lookups
   - Otype = 1 for outgoing consumption
   - Required for CCIDs 56, 57, 59, 60, 61

### CCID 71 Special Sorting Logic

**Unique Requirement:**
- Must handle "second/later HIV-testing service rows" explicitly
- Algorithm:
  1. Group by CCode where Testing = 1 and date within period
  2. Sort each client's rows by ISDate ascending
  3. Take rows.slice(1) - all rows AFTER the first
  4. Filter to those with Retesting NAP !== 1
  5. If any found, flag the client

**Why Special:**
- Only cross-check that requires explicit ordering and position-based logic
- First test is exempt (can be 0 or blank)
- All subsequent tests must be marked as NAP retesting

### CBS Validation (CCIDs 65-69)

**Bidirectional Checks:**
- **CCID 48:** 05HIV.cbs = 1 without CBS testing log → one direction
- **CCID 65:** CBS testing log without 05HIV.cbs = 1 → reverse direction
- Both are needed for complete validation

**Tester Validation (CCID 69):**
- Three-tier validation:
  1. TesterCode present
  2. TesterCode exists in registry
  3. Tester is active (Active = 1)

### Remark Exclusion Pattern

**Applied to CCIDs: 6, 16, 19, 70**

**Logic:**
- Build exclusion set from 05HIV where Remark starts with 'H' (case-insensitive after trim)
- Apply to HIV-positive related checks
- Excludes clients from validation (not just specific records)

**Helper Function:**
```typescript
const excludedCcodes = new Set<string>();
testLogs.forEach((t: any) => {
  if (t.Remark && String(t.Remark).trim().toUpperCase().startsWith("H") && t.CCode) {
    excludedCcodes.add(t.CCode);
  }
});
```

---

## Helper Functions Inventory

### Date and Period Helpers

1. **`isInReconciliationMonth(value)`**
   - Checks if date is within selected reconciliation month
   - Used by: CCIDs 51-63
   - Input: Date value (ISDate, Testing Date, ConDate, etc.)
   - Output: boolean

2. **`isDateInPeriod(date)`**
   - Checks if date is within reporting period
   - Used by: CCID 71 and others
   - Input: Date value
   - Output: boolean

### HIV Testing Code Helpers

3. **`isHivTestingCode(testing_for)`**
   - Checks if Testing_for code is in HIV set [1,3,5,7,12,15,16,18]
   - Used by: CCIDs 10, 14, 70
   - Input: Testing_for code
   - Output: boolean

### LMIS Lookup Helpers

4. **`getLmisQty(keywords, excludeKeywords)`**
   - Keyword-based LMIS quantity lookup
   - Used by: CCIDs 51-54, 58, 62-63
   - Searches 2Description by keywords, sums ConQty from 7Consumption
   - Input: keyword arrays
   - Output: total quantity

5. **`getLmisQtyByEssential(essentialId, requiredOutType, includeKeywords, excludeKeywords)`**
   - Essential-based LMIS quantity lookup
   - Used by: CCIDs 55-57, 59-61
   - Matches by EID, filters by Otype and description keywords
   - Input: EID, Otype, keyword arrays
   - Output: total quantity

### Cross-Check Registration Helpers

6. **`addCrossCheck(ccid, desc, category, tables, columns, description, logic, failures)`**
   - Registers a cross-check with metadata and failures
   - Used by: All CCIDs
   - Builds cross-check object for API response

7. **`addLmisCheck(ccid, desc, clinicalVal, keywords, excludeKeywords, essentialId)`**
   - Specialized wrapper for LMIS checks (keyword or essential)
   - Used by: CCIDs 51-55, 58, 62-63
   - Calls getLmisQty or getLmisQtyByEssential and addCrossCheck

8. **`addLmisEssentialCheck(ccid, desc, clinicalVal, essentialId, requiredOutType, includeKeywords, excludeKeywords)`**
   - Specialized wrapper for LMIS essential checks with Otype
   - Used by: CCIDs 56-57, 59-61
   - Calls getLmisQtyByEssential and addCrossCheck

### Data Structure Helpers

9. **`clientMap`**
   - Map<string, ClientRecord> indexed by CCode
   - Used by: Most MIS checks for client lookup
   - Pre-built at start of metrics calculation

10. **Remark Exclusion Builder**
    - Builds Set<string> of excluded CCodes
    - Used by: CCIDs 6, 16, 19, 70
    - Pattern: Remark starts with 'H' (case-insensitive)

---

## Testing_for Code Reference

### HIV Codes: [1, 3, 5, 7, 12, 15, 16, 18]
- Used by: CCIDs 14, 70
- Pure HIV tests and HIV combo tests

### HBV Codes: [2, 3, 6, 7, 13, 15, 17, 18]
- Used by: CCID 12
- Pure HBV tests and HBV combo tests

### HCV Codes: [4, 5, 6, 7, 14, 16, 17, 18]
- Used by: CCID 13
- Pure HCV tests and HCV combo tests

### Syphilis Codes: [11, 12, 13, 14, 15, 16, 17, 18]
- Used by: CCID 29
- Pure Syphilis tests and Syphilis combo tests

### Combo Test Mapping
- **Testing_for = 18:** All four (HIV + HBV + HCV + Syphilis)
- **Testing_for = 17:** HIV + HBV + HCV
- **Testing_for = 16:** HIV + HCV
- **Testing_for = 15:** HIV + HBV
- **Testing_for = 7:** HIV + HBV + HCV (alternate)
- **Testing_for = 6:** HBV + HCV
- **Testing_for = 5:** HIV + HCV (alternate)
- **Testing_for = 3:** HIV + HBV (alternate)

---

## Implementation Notes for Phase 5

### Data Access Layer Requirements

1. **Date filtering support:**
   - Reconciliation month filter (selected-month)
   - Reporting period filter (cumulative)
   - Both needed for different cross-checks

2. **Multi-table joins:**
   - Client registry lookup (CCode-based)
   - Cross-table matching (services ↔ testing logs ↔ referrals)
   - LMIS table joins (Consumption → Description, Consumption → Essential)

3. **Aggregation support:**
   - Per-client grouping and counting
   - Per-client summing (distributed vs returned)
   - Cross-table count comparisons

### Service Layer Requirements

1. **Cross-check executor:**
   - Run all 60 rules in correct order
   - Collect failures per CCID
   - Return structured results

2. **Helper function library:**
   - Date and period checks
   - HIV testing code validation
   - LMIS quantity lookups
   - Remark exclusion builder

3. **Performance considerations:**
   - Pre-build client map (single pass)
   - Pre-filter reconciliation datasets
   - Cache remark exclusions
   - Avoid redundant cross-table scans

### API Layer Requirements

1. **Cross-check response format:**
   - CCID, description, category
   - Pass/fail status
   - Failure count
   - Failure details array
   - Tables involved
   - Logic description

2. **Configuration inputs:**
   - Reporting period (jan-jun, jul-dec, annual)
   - Reconciliation month (optional, for CCIDs 51-63)
   - LMIS database path/connection (optional)

### Testing Strategy

1. **Unit tests per CCID:**
   - Known-good data (should pass)
   - Known-bad data (should fail with correct clues)
   - Edge cases (empty tables, null values, boundary dates)

2. **Integration tests:**
   - Full 60-rule execution
   - Performance benchmarks
   - Cross-check interdependencies

3. **Validation:**
   - Compare with existing TypeScript results
   - Use Phase 1 evidence data
   - Verify exact failure counts and messages

---

## Excluded CCIDs (11 total)

The following CCIDs do NOT exist in the implementation and should NOT be built:

- **CCID 15:** Not implemented
- **CCID 21:** Not implemented
- **CCID 22:** Not implemented
- **CCID 34:** Not implemented
- **CCID 35:** Not implemented
- **CCID 36:** Not implemented
- **CCID 43:** Not implemented
- **CCID 44:** Not implemented
- **CCID 45:** Not implemented
- **CCID 46:** Not implemented
- **CCID 47:** Not implemented

**Note:** CCIDs are identity numbers, not sequential positions. Display order (S.No) may differ from CCID numbering.

---

## End of Specifications

**Next Steps:**
1. Review this specification with project owner
2. Design Python implementation architecture (Phase 5 work packages)
3. Create test datasets for each CCID
4. Implement in priority order (critical checks first)
5. Validate against Phase 1 evidence results
