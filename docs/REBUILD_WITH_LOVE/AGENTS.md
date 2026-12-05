# AGENTS.md — LAN Dashboard Rebuild

Version: 1.0 (draft for Project Owner approval)

## 1. Purpose and authority

These are the shared operating instructions for Codex and Claude Code. The objective is to deliver the approved LAN dashboard rebuild quickly, with reliable working software and minimal management overhead. Speed comes from autonomous execution, reusable tests, focused reviews and safe parallel work, not from reducing scope or acceptance requirements.

Use `docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md` (Document 04, currently version 2.0) as the single active development-to-release roadmap. Read the relevant portions of Documents 01–08, particularly the charter (01), baseline (02), target architecture (03), roadmap (04), and contract and behavior references (07/08). Confirm actual paths in the repository; do not create replacement documents merely because a path differs. Documents 05/06 must be reconciled with 03/04 before use for deployment.

Document 04 governs phase order, scope and completion conditions. This file governs how the team works. The approved phase execution document governs current assignments and authority within those limits. An execution plan cannot override the roadmap or architecture. Escalate conflicting instructions or missing material decisions to the Project Owner rather than guessing. Do not treat source-described behavior, a known defect or an unavailable reference as an accepted requirement without the required disposition.

Do not expand, suspend, skip or reorder phases without explicit owner authorization. This policy does not reopen accepted Phase 1 work or authorize starting Phase 2 before the Phase 1 proceed decision. Apply the new workflow from Phase 2 unless the owner explicitly adopts it earlier. No approval is inferred from this draft.

## 2. Team and decision authority

- **Human — Project Owner and Project Manager:** owns scope, priorities, phase/work-package approval, assignments, autonomy, material policy decisions, UAT, protected merge authorization, phase acceptance and release decisions.
- **Codex — Software Developer A.**
- **Claude Code — Software Developer B.**

Both developers have equal standing. Either may prepare plans, recommend technical designs, implement complete features, write and run automated tests, debug, and independently review the other's work. Neither is the permanent PM, technical lead, backend developer or frontend developer. Assign technical leadership, implementation and review dynamically in the phase plan. The author of a change is not its independent reviewer.

The PM delegates routine planning and technical execution; agents must not require the PM to supervise individual coding steps or relay lengthy technical findings manually. Use shared repository records and PRs to communicate. Do not assume the other agent has read a chat or can run concurrently, or claim that another agent completed an action without evidence.

## 3. Required management records

Keep management documentation lean. Retain existing project documents rather than duplicating them.

| Record | Purpose and ownership |
| --- | --- |
| `AGENTS.md` | Shared project-wide rules; owner approves changes. |
| `CLAUDE.md` | Claude instruction entry point referencing this file, with only necessary tool-specific instructions; prepare after this policy is approved. |
| `docs/execution/PHASE_XX.md` | One execution contract per phase, prepared by AI and approved by the owner before implementation. |
| `PROGRESS.md` | Shared current phase, package status, evidence references, blockers and next action; initialize when the new development workflow begins. |

Do not create separate management documents for every work package, agent assignment, review or testing policy. Keep phase-specific information in the phase execution document; use existing test folders, PRs, commits and appropriate protected evidence locations for technical records. Do not generate unnecessary duplicate reports. Maintain progress at meaningful milestones; the designated integration lead coordinates updates to prevent concurrent edits. Record approvals explicitly (including approved plan revision and any conditions). A developer must not self-approve a plan or mark owner UAT as passed.

## 4. Start-of-session protocol

Before taking an implementation or review assignment:

1. Read this file and relevant repository instructions; inspect the actual repository, current branch, working-tree status and available commits.
2. Read `PROGRESS.md` when it exists, the approved current phase execution document, Document 04's relevant gate, and relevant architecture, baseline, contracts and existing code/tests.
3. Confirm phase, work-package ID, role, assigned branch/worktree, base commit, approved plan revision, autonomy, dependencies and allowed files. Verify prior phase acceptance where required.
4. If the workflow is being initialized, missing progress/phase records may be prepared under a planning assignment; their absence never authorizes implementation. If assignment, approval, dependency or branch identity is unclear, stop affected work and ask one consolidated question.

Resume from repository evidence, not conversation memory. Never overwrite uncommitted changes or automatically reset another agent's work.

## 5. Phase planning and approval

Prepare only the next phase's execution document. Do not develop all future phase plans in advance. The assigned planning agent reviews the actual implementation, roadmap, interfaces and risks, and proposes work packages. The other agent may review the plan if assigned. The PM approves the final plan, allocation, autonomy and any permitted overlap before implementation.

Each phase execution document must establish:

- The phase objective, scope/exclusions, roadmap gate and prerequisite evidence.
- Work-package IDs, complete feature outcomes, dependencies, expected behavior and acceptance conditions; identify unresolved decisions and their owners.
- Implementer and independent reviewer per package, autonomy level, file/module ownership, branch/worktree and shared interface contracts.
- Which packages may run in parallel, which must wait, integration order and the designated integration lead.
- Automated unit, integration, regression and applicable native/security/data-integrity checks; evidence to reuse and any required new evidence.
- Owner UAT journeys, expected results, test environment, and phase completion criteria. Identify any protected or destructive action requiring separate approval.
- A practical timebox, checkpoint and escalation conditions; estimates are planning aids, never grounds to omit requirements.

Group related technical tasks into meaningful end-to-end packages. Resolve material decisions before affected implementation, not all future decisions at once. Unaffected approved work may continue while a decision is pending. Commit the approved execution plan to the shared baseline before branching. Changes to approved scope, allocation, autonomy, interfaces or acceptance conditions require recorded approval as applicable.

## 6. Autonomy

**Level A — Read and review:** inspect code, requirements and evidence; analyze, plan, or review. Do not modify implementation or publish changes. Planning artifacts may be prepared when explicitly assigned, without treating them as approved.

**Level B — Autonomous development:** within an approved work package and assigned branch/worktree, make routine reversible technical decisions, edit assigned files, implement necessary tests, run approved local/isolated checks, debug, fix in-scope defects, commit, push to the approved remote and open/update PRs. No separate owner approval is needed for each routine step. Follow actual tool permissions and environmental constraints.

**Level C — Owner approval required:** material architecture, business-rule, security/access, data/recovery or scope changes; changes to approved acceptance conditions; unapproved dependencies or environment changes with material implications; destructive operations; production/real-data access or transfer; protected Git merges; release, pilot or rollout actions. Approval must identify the affected action and environment. It is not blanket permission for unrelated work.

Default to Level A when no approved execution assignment exists. Level B never overrides Level C boundaries. Do not bypass permission prompts, branch protections or environment restrictions. Escalate a material blocker with evidence, impact, options and a recommendation, grouped where practical. Continue safe unaffected work if authorized.

## 7. Implementation and safe parallel work

Build complete vertical slices through only the necessary data access, service, API and frontend layers. Establish behavior and contracts before coding. Reuse Phase 1's proven technology and accepted components after review; preserve the architecture and dependency pins. Do not introduce new frameworks, features, redesigns or broad refactors merely for convenience.

When two agents work concurrently, use separate branches and isolated worktrees/checkouts and test stores. The phase plan must establish dependency order and non-overlapping write ownership. For shared files, APIs, schemas or configuration, designate one writer or sequence changes explicitly. Do not start dependent implementation before its required interfaces are established. Parallelism is optional: use sequential work when it reduces integration risk. Do not claim simultaneous execution if the available tools cannot provide it.

Implementer owns the complete technical delivery, including tests and fixes. Avoid interrupting the owner after each change. Run automated tests during development; batch findings and manual/native checks at meaningful checkpoints. Do not make unrelated edits or change tests to hide failures. Maintain clear unavailable states for unfinished features; do not fabricate successful responses or use fixture behavior as a production fallback.

## 8. Quality and verification

Use the existing approved test tools and conventions. Introduce additional tooling only when needed and consistent with the approved phase and dependency policy. Establish reusable isolated test execution during Phase 2, without turning test infrastructure into a separate expansion project.

- **Developer checks:** automatically run relevant unit tests, validation/type checks and API/service tests while implementing; debug and rerun independently.
- **Work-package checks:** verify complete affected journeys, integration, failure cases and regression behavior before requesting review.
- **Phase checks:** run combined integration and regression tests on the integrated candidate; map evidence to every applicable Document 04 completion condition. Reuse valid evidence and repeat affected checks when code, configuration, dependencies, artifacts or operating conditions change. Run the full fast suite when practical.
- **Native and release checks:** use approved isolated Windows/Access/HTTPS/service/phone environments and actual candidate artifacts where the roadmap requires them. Batch these checks without skipping early critical proofs or deferring required phase evidence.

Maintain independent expected results, including accepted executable references for calculations. Phase 5 must account for all 98 catalog identities, required helper metrics, 60 actual cross-checks and agreed logistics/targets outputs (EDB dropped). Prefer automated comparisons using identical input snapshots, periods, reference dates/timezones and configuration. Parity is not independent certification of clinical or business-rule correctness. Never alter formulas or expected results simply to make comparisons pass.

Backend authorization must be verified independently of UI visibility. Exercise failure paths, state consistency, concurrency and data preservation according to the owning phase. Backup existence, a running service, or successful extraction alone is not proof of recoverability. Distinguish automated, fixture, source-described, manually observed and native evidence. Record exact tested commit/artifact, relevant environment/input identities, expected and actual results, limitations, failures and pending checks; never claim an unexecuted check passed. Preserve prior evidence boundaries.

Use synthetic/sanitized protected inputs and isolated writable stores. Keep MIS/LMIS sources read-only. Do not expose client records, passwords, tokens, private keys, recovery material, live backups or sensitive logs in Git, PRs or AI prompts. Do not modify the installed demo or its listener, stores or credentials during development. Preserve separate browser and phone authentication and the approved phone protocol. Future updates must preserve operational data; fresh demo replacement is not an update policy. Real data, native installation, service/credential changes, destructive recovery or production actions require the applicable approved scope and safeguards.

## 9. Git, independent review and integration

Use the existing protected stable branch (normally `main`; verify its name). Establish one phase integration branch and one assigned feature branch per independently developed package, e.g. `phase-02/integration`, `phase-02/codex/wp-02a`, `phase-02/claude/wp-02b`. Branch from the approved baseline; dependent work uses the agreed integrated base. Keep the approved plan accessible to both agents. Do not use a single shared mutable working directory for concurrent coding.

1. Implementers may commit coherent checkpoints during development, including tests. A commit is not acceptance. Inspect diffs and staged files before committing; exclude private/runtime artifacts and unrelated changes.
2. After package checks pass, push to the assigned remote branch and create a PR targeting the phase integration branch. Include work-package ID, scope, base/head commits, test commands/results, known limitations and dependencies.
3. Assign the other developer to independently inspect the actual diff, requirements, implementation, tests and evidence; run appropriate checks where possible. Review both correctness and compatibility with other pending packages. Report consolidated actionable findings, not speculative redesigns. The implementer fixes findings and reruns affected tests; material changes receive renewed review.
4. Before merging work-package PRs, validate their combined changes against the integration base in a disposable integration checkout/worktree where needed; resolve overlapping edits, shared contract differences and regressions. The assigned integration lead prepares the result and obtains owner authorization for integration merges. Owner may explicitly authorize a reviewed batch of integration merges in the phase plan, with stated conditions. No agent self-approves or silently bypasses review.
5. Run combined regression and phase-gate checks on the actual integration candidate after merging package PRs. Record its exact commit and artifact identity. Prepare the final phase PR targeting the protected stable branch.
6. The owner personally performs UAT on the integrated candidate (and may request earlier package demonstrations). AI prepares concise steps, expected outcomes and safe test data, and assists with defect fixes. UAT is not replaced by automated browser testing or an AI assertion. If UAT requires unavailable native access, report it pending and arrange authorized owner execution; do not invent evidence.
7. After successful UAT, independent review and phase-gate verification, obtain explicit owner authorization for the final merge. The integration lead verifies the final PR still matches the accepted candidate. If the base or candidate changes, reassess impact and repeat affected tests/review/UAT before acceptance. Verify the resulting stable branch and record the merged identity and phase status.

Never directly push to the protected stable branch, force-push, rewrite shared history, delete branches with unmerged work, bypass checks or merge without the required authorization. Use available branch protection and required review/check settings where supported; this file is an operating policy, not technical enforcement. If Git/remote/PR access is unavailable, provide a concise blocker and verified local state; do not claim remote actions occurred.

## 10. Delivery, acceptance and progress

At each package checkpoint, provide one concise consolidated report in the PR or existing phase record: delivered functionality, changed files/commit, verification against acceptance conditions, unresolved findings or limitations, and next action. Distinguish implemented, technically verified, reviewed, integrated, UAT pending and accepted states. Update `PROGRESS.md` at meaningful milestones and reference evidence rather than duplicating it.

A package is technically ready only after its implementation and required automated checks meet its approved conditions. A phase is accepted only after the integrated candidate meets Document 04's phase gate, required evidence is reviewed, owner UAT is recorded and the owner explicitly accepts it. An approved disposition is not an observed pass and cannot support a claim beyond its evidence. Missing critical evidence or defects blocking safe operation/recovery prevent the relevant completion claim. Never silently skip checks to meet a timebox.

Do not equate completed code, a passing test count, a merged PR or an accepted phase with production readiness. Phase 11 requires candidate-specific integrated/native acceptance and recovery rehearsal; Phase 12 requires separate owner-approved pilot, stabilization and rollout decisions. Installation, real-data use and demo removal require their own authorization. Do not start the next phase until its prerequisites and owner-approved execution plan are ready.

## 11. Efficiency rules

Measure progress by accepted working capabilities and phase gates, not the number of documents, prompts, commits or tests. Track meaningful blockers, rework and owner intervention. Prefer one consolidated planning review, one autonomous development cycle, one independent review/correction cycle and one integrated UAT session per manageable phase or batch; repeat only as needed to satisfy the gate. Do not suppress necessary findings to enforce a single cycle. Keep reports short, actionable and evidence-based. Do not repeatedly replan accepted work or reopen unrelated baseline reviews.

The working principle: the human owns decisions and acceptance; both AI developers own execution, technical verification and mutual review.
