# Minimal Outreach Reporting: Data Mapping

Updated: 2026-09-28

Status: Mapping accepted; Summary/Records implemented and reporting checks completed. Current acceptance is in `LAN_VERIFICATION_AND_RELEASE_STATUS.md`; scenarios below are requirements, not a pending implementation checklist.

This mapping uses `outreach_encounters` in `server/outreach/storage/migrations.ts`, `server/outreach/reporting-service.ts`, independent APK source in `D:/outreach`, and shared fixtures in `docs/fixtures/outreach/v1`. The old Mapping-project form path is not the current APK source of truth.

## Report Record and Time Period

| Report value | Source | Rule |
| --- | --- | --- |
| Service record | `outreach_encounters.encounter_id` | Count one current encounter once. Do not count each sync operation or retry. |
| Reporting month | `visit_date` | Include dates from the first through the last day of the selected calendar month. Do not use sync/receipt time. |
| Worker | `owner_id` joined to `outreach_workers.worker_id` | Display the worker username. Group by stable worker ID. |
| Hotspot | `hotspot_id` joined to `outreach_hotspots.hotspot_id` | Display the hotspot name and worker. Group by hotspot ID, so same-name hotspots remain separate. |
| Deleted record | `deleted_at` | Exclude from current reports. |

## Service Totals

| Displayed service | Source field(s) | Calculation |
| --- | --- | --- |
| HIV tests | `hiv` | Count encounters with a recognized performed-test result. |
| Hepatitis B tests | `hbv` | Count encounters with a recognized performed-test result. |
| Hepatitis C tests | `hcv` | Count encounters with a recognized performed-test result. |
| Syphilis tests | `syphilis` | Count encounters with a recognized performed-test result. |
| 3cc syringes distributed | `dist_3cc` | Sum quantity; display as pieces. |
| 1cc syringes distributed | `dist_1cc` | Sum quantity; display as pieces. |
| LDS syringes distributed | `dist_lds` | Sum quantity; display as pieces. |
| Alcohol swabs distributed | `dist_alcohol_swab` | Sum quantity; display as pieces. |
| Sterile water distributed | `dist_sterile_water` | Sum quantity; display as recorded units, subject to confirming the form's unit label. |
| Condoms distributed | `dist_condom` | Sum quantity; display as pieces. |
| 3cc syringes returned | `recollect_3cc` | Sum quantity; display as pieces. |
| 1cc syringes returned | `recollect_1cc` | Sum quantity; display as pieces. |
| LDS syringes returned | `recollect_lds` | Sum quantity; display as pieces. |
| DIC referrals | `refer_dic` | Sum the 0/1 field; display as referrals/encounters referred. |

These are separate measures. Do not add tests, commodity quantities, and referrals into one total. A record may contribute to more than one service measure.

## Synthetic Fixture Calculation

For the single encounter in `sync-create.request.json`, considered as an active current record for September 2026, expected values are:

- Service records: 1; workers: 1; hotspots: 1.
- HIV performed-test count: 1; `Non reactive` is normalized to the APK's `Non-Reactive` result.
- HCV, HBV, and syphilis performed-test counts: 0; fixture value `No` is treated as `Not Tested`.
- Distributed: 3cc = 2, 1cc = 0, LDS = 0, swabs = 2, sterile water = 2, condoms = 1.
- Returned: 3cc = 1, 1cc = 0, LDS = 0; DIC referrals = 0.

This is a fixture interpretation, not a database test run. When applying the full revision fixture as a sequence, revision 2 changes the 3cc, swab, and water quantities from 2 to 3; revision 3 deletes the encounter, so the final current-state report excludes it. The partial fixture's encounter references a missing hotspot and is rejected; it must not appear in report totals.

## Result-Label Contract Issue

The current APK UI defines `Not Done`, `Non-Reactive`, `Reactive`, and `Inconclusive`; it stores `Not Done` as `Not Tested`. The LAN's `sync-validation.ts` only verifies that these result fields are strings of at most 100 characters. It does not enforce that enum.

The shared v1 fixture instead contains `Non reactive` for HIV and `No` for the other three test fields. The owner accepted these reporting compatibility mappings: `Non reactive` means `Non-Reactive`; `No` means `Not Tested`.

Count only `Non-Reactive`, `Reactive`, and `Inconclusive` (including the accepted `Non reactive` alias) as performed tests. Treat `Not Tested`, `Not Done`, and the accepted `No` alias as not performed. Keep any other value out of the performed-test count and return a separate unrecognized-value count so it cannot silently inflate totals. This is a LAN reporting normalization only; the APK and sync contract remain unchanged.

## Record Detail Fields

Primary list: `visit_date`, worker username, hotspot name, and a concise summary of services recorded. Expanded details may show `client_kind`, `user_type`, `gender`, the four current test results, distribution and recollection quantities, and `refer_dic`, subject to approved role access.

Do not include `client_code`, free-text `remark`, device IDs, sync payload, or operation history in routine report responses. Do not infer unique people from encounters or match client codes to MIS.

## Hotspot Summary

Count active encounters once per `hotspot_id` for the selected month and shared worker/hotspot filters. Show hotspot name, worker username, and encounter count. Clicking a row applies that hotspot to Records. A hotspot with zero matching records can be omitted from the selected-month service summary; the view is a service report, not a hotspot directory.

## Regression Scenarios

1. Month boundary dates are included in the correct month, independent of upload time.
2. Replaying the same accepted operation does not double count.
3. An update changes current totals once; a later soft deletion removes the encounter from current totals.
4. Missing-parent/partially rejected encounters do not count.
5. Two hotspots with the same display name but different IDs stay separate.
6. Retiring or revoking a phone does not remove its previously accepted encounters.
7. Unrecognized test labels do not silently inflate performed-test totals.
