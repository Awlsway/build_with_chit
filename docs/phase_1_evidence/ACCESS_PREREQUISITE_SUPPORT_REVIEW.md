# Access prerequisite and operating-profile review

Owner disposition, 26 November: the owner accepts continuing development with
the tested ADO/ACE solution's support limitation and defers the clean-install test.
Phase 1 is closed with exceptions under PHASE_1_CLOSURE.md. Research findings
below remain valid; the earlier pending-decision recommendation is superseded.
No Microsoft endorsement, license waiver or production approval follows.

Reviewed: 26 November 2026. Scope: Phase 1 of roadmap 04 only.
Status: documentation review completed; prerequisite installation and vendor-supported
service operation are not accepted. No architecture/runtime/driver changes made.

## Owner explanation and recommendation

The encrypted-file reader works on the tested machines. The unresolved issue is
whether its deployment is an appropriate, maintainable choice for unattended use.
Keep React, FastAPI, Python services and repositories. Do not approve the present
ACE-in-service arrangement as Microsoft-supported merely because native tests pass.
More reboot tests cannot answer this documentation/support question.

Recommended next decision: retain the overall architecture and settle the reader's
operating profile before Phase 2. A narrow execution/adapter adjustment, if needed,
belongs to Phase 1's failed-proof/technology review. Present any proposed change to
the owner before implementation. No alternative reader, snapshot store, database
migration, interactive import workflow or loading policy is selected by this report.

## What the current code and evidence establish

| Component | Established fact | Limit |
| --- | --- | --- |
| Reader | Python ctypes/Windows COM creates ADODB.Connection with Microsoft.ACE.OLEDB.16.0; Mode=1; reads selected protected Access copies in a bounded subprocess | It still uses Microsoft ACE; process isolation does not replace that provider |
| Service path | WinSW runs the frozen Python API under a dedicated standard local account; source calls share a lock; worker inherits the service execution context | A separate worker/profile/lock does not prove a supported interactive desktop scenario |
| Native reads | ACE provider file version 16.0.5320.1000 passed on DESKTOP-D0MOCER; encrypted reads, protected hashes and selected figures passed | Provider version/ProgID alone is insufficient evidence of Office product, license, install channel or current support entitlement |
| Application runtime | Frozen Python 3.11.9 x64; PyInstaller 6.17.0; WinSW 2.12.0 NET461 wrapper; frontend assets included | App package excludes ACE. Developer Python/Node setup is not an office prerequisite |
| Target | Existing-dashboard coexistence PC with a working provider | No clean/offline ACE prerequisite installation has been demonstrated |

Inspected source: backend/app/repositories/ado_worker.py, access_ado.py,
backend/app/service_runtime.py, deployment/native-preflight.ps1,
backend/requirements*.txt and docs/PROOF_PACKAGE_MANIFEST.json.
Native results and exact runtime identity: PHASE_1_PROGRESS.md.

## Microsoft findings and interpretation

### Runtime supply and Office compatibility [S1]

Microsoft 365 Access Runtime supplies OLE DB/ODBC/DAO connectivity and x86/x64
downloads. Existing Click-to-Run Office affects the installed Runtime version.
Windows Installer Office is incompatible; volume-licensed Office 2019 has a
documented external-interface exposure limitation. These constraints require an
Office inventory before choosing an installer.

### Service use [S1]

Microsoft describes service/server-side, unattended, concurrent-identity and
highly reentrant scenarios among unintended uses. Its examples include execution
without a logged-on user and a web application calling the engine. Supported
examples emphasize desktop use and certain transfers with a logged-on user/hive.

Our inference: the direct service/API reader cannot be described as Microsoft-
supported on this documentation alone. Its successful technical proof is valid;
having a standard identity and initialized profile does not establish vendor
endorsement. This is an operating-support finding, not a finding that encrypted
files cannot be read or a determination that all service use violates a license.

### Lifecycle [S2, S3]

The standalone Access Database Engine 2016 Redistributable has reached end of
support. The Download Center states 14 October 2025 and recommends Microsoft 365
Access Runtime. The lifecycle page displays the boundary in a UTC timestamp
corresponding to the end of that Pacific-time date. Do not promote the 2016
redistributable as a newly supported default in November 2026.

This does not identify the spare PC's exact installed Office product or establish
that every provider named 16.0 is the 2016 redistributable. No installed component
was removed or upgraded in this review.

### Cost and distribution [S4; S1 EULA heading]

Microsoft's Access deployment guidance describes Access Runtime download, use
and redistribution without a purchase. A paid full Access application is therefore
not established as necessary merely for supplying the Runtime.

That statement is not blanket permission to copy individual Office DLLs or proof
that the dashboard's deployment scenario is supported. Select the official
prerequisite package, preserve its notices and review its actual accompanying
terms before distribution. The Runtime support page's EULA section is explicitly
titled for the 2016 redistributable; do not silently treat that text as the exact
terms for every later Click-to-Run package. Installer-specific license acceptance
and distribution are still not completed. No copied Office binaries are bundled.

### Offline installation [S5, S6]

ODT has separate download and configure modes. An offline prerequisite requires
the actual downloaded product/language payload, not only a small setup launcher.
The configuration supports a local source, explicit version/channel and 64-bit
selection. Installed Office architecture must match; a forced architecture
migration is not part of this proof. A strict offline test must demonstrate
installation without network access rather than assume a fallback setting proves it.

## Prerequisite disposition for this candidate

| Item | Proposed handling | Current status |
| --- | --- | --- |
| Windows/application architecture | Windows x64 with the exact x64 frozen candidate | Tested on coexistence PC; clean target not agreed |
| ACE bitness and provider | x64 provider registration plus successful actual encrypted-pair read; current code requires ACE OLE DB 16.0 | Passed for existing spare-PC installation |
| New prerequisite supply | Evaluate official Microsoft 365 Access Runtime x64 against chosen target's Office product/channel and actual provider registration | Recommended prerequisite candidate, not downloaded/installed/accepted here |
| Existing 32-bit or MSI Office | Flag incompatibility for a separate decision; no forced Office replacement, /passive workaround or architecture conversion | Not authorized or performed |
| Offline assets | Identify ODT/setup version, exact Runtime build/channel/language, official signatures, hashes, payload, notices and terms before one clean-target run | Not supplied; no claim that the current USB package installs ACE offline |
| Service wrapper/runtime | Keep pinned WinSW and frozen application; account/profile/TLS/ACL setup already demonstrated | Clean-target dependency sufficiency remains to be checked there |
| Operating support | Distinguish working service evidence from Microsoft-supported scenario | Current direct service/ACE profile cannot be endorsed as supported from reviewed sources |

No need to ask the owner for another database password, install Access on the
laptop, collect more copies of the same reports, or repeat the working service
test to complete this paper review.

## Phase 1 decision boundary

The research task is complete. It does not close the required clean-Windows proof,
deliver a licensed/offline prerequisite payload, or authorize Phase 2. Recommended
disposition: keep the four layers and resolve the reader operating-profile decision
explicitly. Do not choose unsupported deployment solely to make a phase status green.
Any owner acceptance of a documented support risk must be explicit and must not
be represented as Microsoft approval. Any change to 04's clean-target requirement
also needs an explicit decision; acceptance of coexistence figures is not that change.

## Authoritative references (reviewed 26 November 2026)

- S1: Microsoft, Download and install Microsoft 365 Access Runtime. Installation
  notes; Details; Additional Information; EULA heading.
  https://support.microsoft.com/en-us/access/download-and-install-microsoft-365-access-runtime
- S2: Microsoft Download Center, Access Database Engine 2016 Redistributable.
  https://www.microsoft.com/en-us/download/details.aspx?id=54920
- S3: Microsoft Lifecycle, Access Database Engine 2016 Redistributable.
  https://learn.microsoft.com/en-us/lifecycle/products/access-database-engine-2016-redistributable
- S4: Microsoft, Deploy an Access application, Runtime download/distribution.
  https://support.microsoft.com/en-us/access/deploy-an-access-application
- S5: Microsoft Learn, Overview of the Office Deployment Tool.
  https://learn.microsoft.com/en-us/microsoft-365-apps/deploy/overview-office-deployment-tool
- S6: Microsoft Learn, Configuration options for the Office Deployment Tool.
  https://learn.microsoft.com/en-us/microsoft-365-apps/deploy/office-deployment-tool-configuration-options
