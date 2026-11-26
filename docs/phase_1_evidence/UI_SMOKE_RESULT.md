# Browser smoke observation

## Latest: Python ADO candidate

The ADO-only application read the protected private pair via its isolated Python
worker and ACE OLE DB 16.0. In-app browser: login 200, data 200, retained card 885
with matching breakdowns and visible Python ADO candidate label. No Node reader
was used. Temporary loopback server stopped afterwards. This is current evidence;
the earlier helper observations below are historical. One local card is not full
UI/mobile parity or clean-target trusted HTTPS/service acceptance.

25 November 2026. Scope: local synthetic-account browser check only.

Source: built frontend and FastAPI browser app in D:\LAN2. Temporary launcher:
tools/browser-smoke-server.py, independent fresh SQLite under ignored .private.
Listener: synthetic loopback HTTP 127.0.0.1:8454; not trusted HTTPS or a service.
Browser: connected Chrome, temporary tab, visible/accessibility state observed.

| Action | Observed result |
| --- | --- |
| Open the local app | Dashboard title, fresh-account login fields and disabled unfinished modules appeared; HTML/JS/CSS returned 200 |
| Sign in using the isolated synthetic officer | POST /api/login 200; period/reload/sign-out controls appeared |
| Load with deliberately absent source configuration | GET /api/data?period=annual 503; source_pair_unavailable visibly displayed; shell stayed available |

No actual source rows were sent to this browser. No source-success/card rendering
or visual parity acceptance is claimed. Missing configuration is distinct from
the separately recorded protected-file ODBC failure. Favicon returned 404;
favicon/assets completeness remains later foundation work. No browser security
warning was bypassed. The temporary server was stopped after observation.

## Subsequent actual-input helper experiment

Launcher: browser-smoke-server.py --helper-experiment, fresh isolated account
store, actual protected copies. Chrome extension unavailable; connected in-app
browser used the same loopback server. POST /api/login 200; GET /api/data?period=annual
200. Card visibly displayed Prevention Reach 885 with the experimental-reader
banner and targets unavailable label. Breakdown: Male 882, Female 3; under 25: 68,
25 and above: 817; Outreach 438, DIC 447; PWID 885. Unbuilt modules were disabled.

Verified flow: copied Access pair → read-only helper → Python calculation →
authenticated FastAPI → React card. Browser received aggregate data, not client
rows. Temporary server stopped afterwards. No clean-Windows, WinSW, trusted
HTTPS, full-view/mobile parity or real-phone acceptance is established.
