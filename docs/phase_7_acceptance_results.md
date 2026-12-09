# Phase 7 user acceptance testing report

## Retest after fixes

**Retest build** `phase-07/integration` at `958426f`  
**Date** 9 December 2026, Myanmar time  
**Decision** Keep Phase 7 open.

The frontend built successfully. The targeted API retest used the demo MIS and LMIS in read-only working copies and isolated application stores. Both supplied files and both copies retained their hashes. Browser checks used a separate local HTTP instance with synthetic data. The table records new evidence for the reported fixes. The full 57-case baseline follows.

| Case or finding | Retest result | Evidence |
| --- | --- | --- |
| Browser sign-in and Client Services mount | Verified locally | The Admin signed in over local HTTP and opened Clients, Documents, and the Supervision screen. Clients rendered its search view. The Supervision list showed “Failed to fetch” after the temporary listener stopped. Trusted HTTPS and the full browser workflows remain unverified. |
| CS-01, CS-02 Search | Verified at API | All 10 sampled demo clients matched both name and ID searches. |
| CS-03 Client detail | Still fails | All 10 URL-encoded MIS IDs containing slashes returned HTTP 404. The detail route still accepts a single path segment. |
| CS-11 NS summary | Verified in part | NS Summary opened in the browser with synthetic data. The demo API returned HTTP 200 and reported 885 participants. Full summary reconciliation and browser timing were outside this retest. |
| CS-13 NS detail | Still fails | The URL now points to the correct handler. All 10 encoded demo participant IDs containing slashes still returned HTTP 404. |
| CS-15 through CS-19 Archived clients | Still unavailable | The new Archived tab displays “Feature Pending,” and the list API still returns 404. The developer summary confirms WP-07D is pending integration. |
| DOC-01, DOC-02, DOC-04, DOC-07, DOC-09 Document workflows | Verified in part | Browse and category filter returned HTTP 200. Upload returned 201, download returned 200 with matching bytes, and an unsupported file type returned 400. Full browser checks for these cases remain pending. |
| DOC-03 Search | Still fails for hyphenated searches | A one-word search returned HTTP 200. Searching a hyphenated demo filename returned HTTP 500 from the search query. |
| DOC-14 through DOC-16 Delete, restore, and permissions | Still fail or blocked | With the required deletion reason, Administrator and Officer delete attempts returned HTTP 500 because `soft_delete_document` is undefined in the handler. Admin restore returned HTTP 500 because `restore_document` is undefined. Officer restore returned HTTP 403. The delete route currently requires sign-in and does not restrict deletion to admins, so the Officer delete denial required by the guide is unverified. |
| SUP-01, SUP-04, SUP-11 Supervisor permissions | Partial fix | Admin created a draft and issued it. Basic Officer draft creation and issuing the Admin's draft returned HTTP 403. The Supervisor test account, which the guide describes as an Officer with supervision permissions, also received 403 when creating a draft. The current check allows Admins only. |
| SUP-02, SUP-03, SUP-05 through SUP-07, SUP-10, SUP-17 | Verified at API | Draft save and reopen retained the value. Comments could be created, edited, and deleted. The issued report rejected an update, and a Guest was denied export. |
| SUP-12, SUP-15 Excel export and comments | Partial fix | The Excel endpoint returned HTTP 200 and the workbook opened with the expected facility. A comment saved to the report was absent from the workbook. PDF and print remain unverified. |

The in-process API retest completed. Automatic approval review stopped the temporary browser server because it could send test or environment information to an unapproved Visual Studio telemetry endpoint. The targeted retest did not run the full 57-case suite.

## Baseline before fixes

**Updated 9 December 2026, Myanmar time**  
**Build tested** `phase-07/integration` at `8130ffb`  
**Acceptance decision** Fail. Keep Phase 7 open.

| Guide cases | Passed in full | Failed | Partial | Blocked | Not run |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 57 | 0 | 10 | 15 | 27 | 5 |

## Scope and evidence

The first run tested the application with a synthetic client and isolated test accounts. The follow-up loaded the supplied demo `MY6.accdb` and `LMY6.accdb` through the application’s ADO loader, using read-only copies. The demo MIS contains 950 client rows, 3,566 service rows, and 820 HIV test rows. The test code reconciled selected API responses with the underlying MIS rows. File hashes confirmed the original and working files were unchanged. No app code was edited.

The 9 December browser run reached the built dashboard’s sign-in page on local HTTP. Submitting the isolated Admin account produced “Failed to fetch.” The test listener was no longer accepting connections when checked afterward. The browser result does not establish a login defect by itself. Earlier API login with the demo Officer account succeeded. The guide specifies HTTPS, while several frontend calls are hard-coded to `http://localhost:8000`. Trusted HTTPS, the 375 px layout, and browser interactions beyond login remain unverified.

Automatic approval review stopped the broader local API run because it could send environment or test information to an unapproved external Visual Studio telemetry endpoint. The run did not produce a results file. The results below use the completed synthetic and demo checks, the observed browser result, and source review of the same commit.

**Fail** means a verified result contradicts the guide or the required entry point is missing in source. **Partial** means a lower-level check succeeded while part of the case remains unverified. **Blocked** means a prerequisite or a failed workflow prevented the check. **Not run** means no reliable evidence is available for the specific behavior.

## Client Services

| Case | Result | Evidence |
| --- | --- | --- |
| CS-01 Search by name | Partial | Demo API found all 10 sampled clients. Browser search and timing remain unverified. |
| CS-02 Search by MIS ID | Partial | Demo API found all 10 sampled clients. Browser search and timing remain unverified. |
| CS-03 Client detail | Fail | All 10 demo details returned 404 using the same URL encoding as the frontend. All 950 demo client rows used IDs with slashes, and the detail route accepts a single path segment. |
| CS-04 Signed-out access | Partial | Search and a routable synthetic detail request returned 401 when signed out. Browser handling remains unverified. |
| CS-05 Mobile responsiveness | Blocked | Browser sign-in did not complete in the follow-up. The Client Services component also references hooks that are missing from its imports. |
| CS-06 Untested list | Partial | The API returned exactly the expected 298 IDs without an HIV test record. Browser display remains unverified. |
| CS-07 Untested filters | Partial | The demo age filter returned 153 clients, all ages 30–40. Remaining filters and browser controls remain unverified. |
| CS-08 Untested sorting | Partial | The API returned all 298 clients in ascending age order. Other sort options and browser controls remain unverified. |
| CS-09 CSV export | Partial | The CSV contained exactly the expected 298 client IDs. Browser download remains unverified. |
| CS-10 Source reload | Not run | Initial demo pair load and source status succeeded. Reload and stale selection behavior remain unverified. |
| CS-11 NS summary | Fail | The API counted 885 participants, matching a separate MIS count. The mounted Client Services screen has no NS Summary entry point. |
| CS-12 NS participant list | Blocked | The mounted screen has no NS Summary entry point from which to open the list. |
| CS-13 Individual NS details | Fail | All 10 sampled encoded detail requests returned 404. The NS detail URL is also attached to the general client detail handler. |
| CS-14 NS risk assessment | Blocked | Participant detail could not be opened and its displayed risk could not be checked against the guide. |
| CS-15 Archived list | Fail | The intended URL returned 404 and fell through to the general client detail handler. Source review found no dedicated route or navigation entry. |
| CS-16 Archived filtering | Blocked | Archived list unavailable. |
| CS-17 Archived reason | Blocked | Archived detail workflow unavailable. |
| CS-18 Archived search | Blocked | Archived search workflow unavailable. |
| CS-19 Archived read-only controls | Blocked | Archived detail workflow unavailable. Access file hashes independently confirmed the database copies were unchanged. |

## Documents

| Case | Result | Evidence |
| --- | --- | --- |
| DOC-01 Browse | Fail | Admin browse returned 422 asking for a query field named `request`. |
| DOC-02 Filter | Blocked | Browse fails before results are displayed. |
| DOC-03 Search | Fail | Admin search returned 422 asking for the same query field. |
| DOC-04 Download | Blocked | The normal browse/upload workflow is unavailable. The download handler also uses the same untyped request parameter. |
| DOC-05 Preview | Blocked | No document could be opened from the list. |
| DOC-06 Download permissions | Blocked | Document opening and download behavior remain unverified. The guide makes this case conditional on a role without download access. |
| DOC-07 Single-file upload | Fail | Admin multipart PDF upload returned 422 asking for `request` before file processing. |
| DOC-08 Drag-and-drop upload | Blocked | Browser workflow and upload route both blocked. |
| DOC-09 File type validation | Blocked | Upload fails before file-type validation. |
| DOC-10 Upload-size limit | Blocked | Upload fails before size validation. The guide also leaves the maximum size unresolved. |
| DOC-11 Upload progress | Blocked | No successful upload could be started. |
| DOC-12 Upload error handling | Blocked | Normal upload error states could not be exercised through the browser. |
| DOC-13 Delete confirmation | Blocked | No document could be opened from the list. |
| DOC-14 Soft delete and audit | Blocked | The document workflow did not provide a usable fixture. Delete and audit behavior remain unverified. |
| DOC-15 Admin restore | Blocked | No document was successfully soft-deleted. |
| DOC-16 Officer delete permissions | Blocked | The normal delete workflow and its authorization result remain unverified. |

FastAPI treats an untyped handler parameter named `request` as an input field. The same declaration appears across the document routes. The 422 responses above were reproduced on browse, search, and upload.

## Supervision

| Case | Result | Evidence |
| --- | --- | --- |
| SUP-01 Create draft | Partial | The Supervisor test account created a draft through the API with HTTP 201. |
| SUP-02 Save draft | Partial | The API saved an observation with HTTP 200. Browser save remains unverified. |
| SUP-03 Reopen draft | Partial | The exact saved observation was returned again by the API. |
| SUP-04 Supervisor-only creation | Fail | A basic Officer created a draft with HTTP 201. The app accepts the same Officer role for both test users. Guest received 403. |
| SUP-05 Add comment | Partial | The API created a comment with HTTP 201. Display remains unverified. |
| SUP-06 Edit comment | Not run | An edit handler exists. The updated comment was not verified. |
| SUP-07 Delete comment | Not run | A delete handler exists. Comment removal was not verified. |
| SUP-08 Save all changes | Partial | The single-observation save passed. Combined persistence of all sections and comments remains unverified. |
| SUP-09 Issue report | Partial | The issue request returned HTTP 200. Browser status and confirmation remain unverified. |
| SUP-10 Lock issued report | Partial | The API returned HTTP 403 for a post-issue draft update. Browser read-only controls remain unverified. |
| SUP-11 Supervisor-only issue | Not run | Draft creation distinguishes neither role. A dedicated Officer issue check did not produce a result. |
| SUP-12 Excel export | Fail | The issued draft returned HTTP 500 because `_apply_section_header_style` is undefined. |
| SUP-13 PDF export | Blocked | Source shows a Print button and Excel export. The guide allows print-to-PDF, but no PDF artifact was produced for review. |
| SUP-14 Print preview | Blocked | The issued-report print preview could not be reached through the browser. |
| SUP-15 Comments in exports | Blocked | Excel export failed and no PDF/print output was available. |
| SUP-16 Signature fields | Blocked | No usable output was available to check the guide’s conditional typed signature fields. |
| SUP-17 Export viewing permissions | Not run | The role-specific export check did not produce a result. |

## Integration and regression

| Case | Result | Evidence |
| --- | --- | --- |
| IT-01 Cross-module navigation | Blocked | Browser sign-in failed to reach the authenticated navigation. |
| IT-02 Performance | Blocked | Several required operations fail and no complete set of valid timings was captured. |
| IT-03 Authorization consistency | Fail | Guest denial worked for Client Services search and Supervision draft creation. The basic Officer was allowed to create a draft against the guide’s Supervisor rule. |
| IT-04 Mobile layout across modules | Blocked | The authenticated browser screens were not reached at 375 px. |
| RT-01 Phase 2–6 regression | Partial | Demo Officer API login and source status worked. Calculation reports, exports, print, and full browser regression remain unverified. |

## Findings to resolve before retest

1. Fix document route request binding so browse, search, upload, and follow-on workflows can be tested.
2. Fix detail routing for MIS IDs containing slashes, connect the NS detail handler and UI, and implement the planned Archived Clients entry point.
3. Restore the missing Client Services imports so the browser can open its view.
4. Fix Supervision Excel export and enforce or formally resolve the guide’s distinction between basic Officers and Supervisors.
5. Align the frontend API address and Phase 7 launch configuration. Verify browser login and the remaining cases over the intended HTTPS setup.

Phase 7 sign-off is pending.
