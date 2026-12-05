# WP-05F technical UAT results

**Date** 2 December 2026  
**Candidate** phase-05/integration at 0286a6ddacc6c57e1195938e3850bc8be82c2292  
**Result** Failed. Owner sign-off is pending.

The real application and native loader ran on an isolated loopback port with synthetic accounts and protected copies of the Phase 1 MIS/LMIS pair. Both source and copy hashes matched before and after. The test server stopped gracefully. Port 8000 was unavailable before and after. The documented Uvicorn target names a module-level app that the module does not export, so the test launched create_app with isolated configuration.

| Criterion | Result | Evidence |
| --- | --- | --- |
| AC-1 Service integration | Fail | The legacy /api/data handler registers before the Phase 5 router and handles clinical requests. |
| AC-2 Regression suite | Fail and incomplete | 451 unit tests passed. All 34 focused calculation and performance cases hit setup errors because their shared fixture sets adapter='ado', which AppConfig rejects. The full suite collected 811 tests. Automatic approval review rejected continuing the run after flagging possible telemetry to an unapproved Visual Studio endpoint. No full-suite pass count was obtained. |
| AC-3 Clinical KPIs | Fail | Native HTTP 200 returned one legacy Reach KPI and no snapshot version. Legacy Reach matched 885, 719 and 166 across the three periods. The 98 KPI response was not reached. |
| AC-4 Logistics | Fail | Native HTTP 500. The Alert response model requires desID and description that some service alerts omit. |
| AC-5 Cross-Checks | Fail | Native HTTP 500. The CheckResult model requires s_no, while the engine supplies ccid. |
| AC-6 Stock on Hand | Fail | Native HTTP 200 returned zero items. The handler reads items from the logistics service response, which supplies item_balances instead. |
| AC-7 Cutoff refresh | Partial | Admin cutoff returned 200 and advanced the snapshot from 1 to 2. SOH reported version 2. The calculation handlers do not use the stored cutoff to filter their inputs, and browser polling was not verified. |
| AC-8 Reload refresh | Partial | A test-only trigger called the real loader and advanced the snapshot from 2 to 3. Product-triggered reload and browser refresh were not verified. |
| AC-9 Authorization | Pass for guards | Calculation requests returned 401 for anonymous and 403 for guest. Officer and admin reached their handlers. Cutoff was denied to anonymous, guest and officer and allowed for admin. |
| AC-10 Responsiveness | Partial | All 34 health requests sampled during successful reload returned 200. Interactive tab switching and spinner behavior remain unverified. |
| AC-11 Performance | Fail | First officer clinical request took 2,318 ms against the 2,000 ms limit. The warm admin repeat took 1,543 ms. Error responses and empty output cannot establish calculation throughput. Post-load RSS was about 137 MiB, measured once. |
| AC-12 Failed load preserves state | Pass for failed native reload | Invalid test credentials caused the real loader to fail. The accepted snapshot stayed at version 3 with the same source identities and both sources present. |

The Phase 5 React source built successfully in isolation. The application served the older index-C-aLKnzL.js bundle, which lacks the Phase 5 integrations. The isolated build produced index-CUx8ISmn.js. Rendered browser checks and screenshots remain pending.

The developer should remove the duplicate clinical route, align the Logistics and Cross-Checks response models with service output, wire SOH to item_balances, and verify calculations use the agreed cutoff. Correct the fixture and factory launch instructions, then build the frontend in the location the candidate serves before repeating the affected acceptance checks.

See WP_05F_HTTP_EVIDENCE.json for HTTP statuses, timings, source hashes and observed snapshot transitions. Private test output remains under .private/wp05f-uat.
