---
name: ase-adopt
description: "Adopt ASE Lite in an existing or local-only repository (P0-A, local Git mode): read the code, rebuild a minimal as-is DCP, record stack and test commands, and get the as-is baseline approved (M0-A). Use when asked to run /ase-adopt, use ASE on an existing/work repository, or onboard ASE without changing the team's Git process."
---

# `/ase-adopt`

> If the repository's root `AGENTS.md` belongs to the team and is not the ASE rules file, the installer placed the ASE rules in `.agents/AGENTS.md`; every reference to `AGENTS.md` in this skill means that file. When installed in encapsulated mode (Option 1A default), `project-memory/`, `artifacts/`, `scripts/`, and `templates/` live inside `.ase/` (`.ase/project-memory/`, `.ase/artifacts/`, `.ase/scripts/`, `.ase/templates/`).

Prepare ASE Lite in `local` Git mode on a repository that already exists (or that the Human Owner will not connect to the ASE GitHub workflow). The goal is a small, verified **as-is baseline** that lets `/ase-plan` and `/ase-task` work immediately. Do not redesign, refactor, or fix the application here. Always communicate in first-person singular (`"I"`, addressing the Human Owner as `"you"`, never `"we"`).

Never commit, push, create or switch branches, open PRs, install dependencies, or change CI, remote settings or application code. Do not read or record secrets (`.env`, credentials, tokens, private keys); describe them only as "configuration present".

## 1. Check prerequisites, topology role (`standalone | orchestrator | member`), and `.ase/` encapsulation

0. Run `python3 .ase/scripts/check-prereq.py --command ase-adopt` (or `scripts/check-prereq.py --command ase-adopt`) and `python3 .ase/scripts/ase-topology.py --scan` (or `scripts/ase-topology.py --scan`).
   - If `check-prereq.py` exits with `1` (because `M0 | PASS` is already active in `remote` mode), stop and remind the Human Owner to run `/ase-plan`.
   - **Check the detected topology `role` from `ase-topology.py --scan`:**
     - **`role: orchestrator` (Father Umbrella Workspace containing child sub-projects):**
       - The Father is a conversational orchestrator over `member_children` and `unmanaged_children`—it does **not** have application code or `scripts/ci/fast.sh` at the Father root!
       - **Never run or keep `scripts/ci/fast.sh` or `scripts/ci/gate.sh` in an Umbrella Father (or in any repository where `scripts/ci/fast.sh` does not exist on disk).** For `role: orchestrator`, set `Fast CI command` and `Gate CI command` in `AGENTS.md` to `` `python3 .ase/scripts/ase-topology.py --rollup` `` (or `` `none` ``).
       - If `unmanaged_children` are detected (sub-project folders without `.ase/`), proactively ask the Human Owner during the baseline proposal if you should onboard them via `python3 .ase/scripts/ase-topology.py --onboard-child <subfolder>`.
     - **`role: member` (Child Project inside an Umbrella Father):**
       - If `<child>/.ase/project-memory/state/HANDOFF.json` contains a pending `ONBOARD_ADOPT` handoff (`HO-NNNN`), acknowledge it (`python3 .ase/scripts/ase-topology.py --ack <HO-NNNN>`) and complete it (`--complete <HO-NNNN>`) when `M0-A | PASS` is recorded.
1. **Verify `.ase/` encapsulation and check for stray template clones before proceeding:**
   - Confirm that the workspace uses the encapsulated `.ase/` layout (`.ase/project-memory/`, `.ase/specs/`, `.ase/scripts/`, `.ase/templates/`) with visible `deliverables/` and IDE hooks (`.agents/`, `.github/`, `AGENTS.md`, `.vscode/settings.json`) at the repository root (run `python3 <template>/install.py . --verify-layout` if available, or check the folders directly).
   - Check whether a raw clone of `agentic-dcp-template` (e.g., `ase-tool/agentic-dcp-template/` or `agentic-dcp-template/`) is sitting inside the project workspace outside `.ase/template/`. If found, stop and warn the Human Owner so it can be moved into `.ase/template/` or outside the project workspace and excluded from Git before proceeding.
2. Read `AGENTS.md`, `.ase/project-memory/state/PROJECT_STATE.md` (or `project-memory/state/PROJECT_STATE.md` in `--flat` mode) and existing adoption tasks in `dcp/04-implementation/tasks/`.
3. If `PROJECT_STATE.md` already records `M0-A | PASS` and no update was requested, report the baseline read-only and stop.
4. Confirm with the Human Owner: that ASE files stay encapsulated in `.ase/` and local (default) or are versioned, the branch they work on, whether AI assistant (Antigravity / Copilot) use on this code is permitted by their organization, and whether Graphify may be used locally. Do not proceed without the organizational confirmation.
5. Create (or resume) one task `<ID>-adopt-<slug>.md` with `python3 .ase/scripts/next-id.py --type task` (or `scripts/next-id.py`) and `.ase/templates/task-template.md`: empty `parent`, `risk: medium`, `engine: antigravity` (or `vscode`), `status: IN_PROGRESS`, `correction_cycles: 0`. Load the Solution Architect and Technical Lead perspectives; no other roles are needed.

## 2. Discover the system and elicit `6W+1H` context (3-Tier Discovery Order)

Follow this strict **3-Tier Lookup Order** to minimize token usage and human friction:

1. **Tier 1 — Check `inputs/` FIRST:**
   - Inspect all files inside the root `inputs/` directory (client briefs, RFPs, meeting notes, PDFs, ticket exports, schemas, `notes.md`). Extract every `6W+1H` fact (*Chi, Cosa, Perché, Dove, Quando, Quanto, Come*) already answered in `inputs/`.
2. **Tier 2 — Fallback to Repository Metadata Only for Unanswered Gaps:**
   - Only for technical/architectural facts not already answered in `inputs/`, inspect `README*`, build manifests (`package.json`, `pom.xml`, `build.gradle*`, `pyproject.toml`, `requirements*.txt`, `go.mod`, `*.csproj`, `Cargo.toml`, `Dockerfile`, `docker-compose*`), CI definitions (`.github/workflows`, `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines.yml`), existing agent instructions, top-level layout, entry points, and test folders. Use `git log --oneline -20` and `git branch --show-current`.
   - If Graphify is permitted and installed (via the `graphify` skill in Antigravity), you may build a local graph (`graphify-out/` stays local) to find modules, god nodes and dependencies.
3. **Tier 3 — Context-Adaptive `6W+1H` Interview (`work` vs. `personal`, Every Question Skippable):**
   - Show the Human Owner what you extracted from `inputs/` and the repository, then ask **only** the remaining unresolved questions according to `Project context` (`work` vs. `personal`), using `.ase/templates/project-charter-template.md` (`dcp/00-project-management/project-charter.md`):
     - **`Project context: work` (Complete Enterprise & Client Profile):**
       1. *CHI:* Delivery org & practice (`Sopra Steria Group S.p.A.`), Client org & domain, your name/role (for `"I"` deliverables), RACI / reviewers / target audience, and Confidentiality level.
       2. *PERCHÉ:* Business problem, target KPIs, and ranked Optimization Drivers.
       3. *COSA:* Engagement type, in-scope deliverables, strict **out-of-scope untouchable perimeter**, and upstream dependencies/assumptions.
       4. *DOVE:* `DEV`/`UAT`/`PRE-PROD`/`PROD` environment topology, cloud/DB/datasets, integrations, Git host, and external ticket prefix (`Jira`/`Azure Boards`).
       5. *QUANDO:* Start/UAT/Go-Live dates, milestones, and `/ase-status` / SAL cadence.
       6. *QUANTO (`HAG-04`):* Data volumetry/scale, latency SLAs, and cloud/query FinOps cost ceiling (e.g. max bytes billed).
       7. *COME (`HAG-03`, `HAG-05`):* Tech stack & dependency rules, GDPR/PII & security rules, and Fast/Gate verification commands.
     - **`Project context: personal` (Lean Profile):**
       Ask only the 6 essentials not already in `inputs/`: *(1) Goal & Problem, (2) Target Users & PDF Theme, (3) Stack & Runtime, (4) Cost/Dependency Guardrails (`HAG-04`/`05`), (5) Out-of-Scope, (6) Git & Test Command*.
   - **First-Class Skip Rule (Both `work` and `personal`):** The Human Owner may skip any question, field, or section they evaluate as not relevant. Record skipped items as `SKIPPED (not relevant)` in `dcp/00-project-management/project-charter.md`—never block `M0-A` on skipped context fields.

Record facts with their source file (`inputs/...` or repo path). Mark anything inferred as `ASSUMPTION`, anything skipped by the owner as `SKIPPED (not relevant)`, and anything unknown as `UNKNOWN`; do not invent architecture.

## 3. Propose the baseline (Single-Channel Output Rule — Hard 4-Line Chat Cap)

Write the baseline proposal into the adoption task file (`.ase/project-memory/dcp/04-implementation/tasks/<ID>-adopt-<slug>.md`), and in chat output **at most 4 lines** (the clickable link to the task file + the `HAG-02` approval question—**never** copy or summarize the proposal tables/sections in chat):

- **Configuration** for the `AGENTS.md` table: `Lite`, `antigravity` (or `vscode`), `Task execution mode` (`runbook` by default, or `agent` if requested by the Human Owner), `Project context` (`work` or `personal`), `Git mode` `local`, `Working branch` (current branch), `Accepted branch` `none`, `Review policy` (`solo-owner` unless a reviewer exists), `Stack`, `Fast CI command` and `Gate CI command`:
  - **CRITICAL:** Never leave `Fast CI command` or `Gate CI command` set to the template placeholder `scripts/ci/fast.sh` or `scripts/ci/gate.sh` unless those exact scripts exist in the repository!
  - If `role == "orchestrator"` (Umbrella Father), set `Fast CI command` and `Gate CI command` to `` `python3 .ase/scripts/ase-topology.py --rollup` ``.
  - Otherwise, use the repository's real existing test command (e.g. `pytest`, `npm test`, `mvn -q test`), or set it to `` `none` `` if no test command exists yet.
- **As-is DCP** (short, facts first):
  - `dcp/00-project-management/README.md`: purpose of the system as stated in the repo, owner/team if stated, and how the Human Owner receives work (tickets, requests).
  - `dcp/02-architecture/as-is.md`: components and modules, entry points, data stores, external integrations, deployment hints, and a small Mermaid diagram if useful.
  - `dcp/03-design/conventions.md`: language versions, frameworks, code style, folder conventions, error handling, test conventions observed in the code.
  - `dcp/05-verification-validation/README.md`: how to build, run and test locally; which checks the team CI runs.
  - `state/KNOWN_ISSUES.md`: risks noticed (missing tests, outdated dependencies, TODO hot spots) without fixing them.
- Requirements, User Stories and an MVP are **not** reconstructed now; they are created later only for the work actually assigned.

## 4. Apply and verify

After approval:

1. Fill the `AGENTS.md` configuration table and write the approved DCP files and state. Keep each file short; link to repository files instead of copying them. Follow the **Single-Channel Output Rule** (`AGENTS.md` §11.4: write persistent documents only to disk and give a concise clickable link in chat, never repeating file contents in chat).
2. **Verify baseline command (Never block `/ase-adopt` on a missing `scripts/ci/fast.sh`):**
   - **If `role == "orchestrator"` (Umbrella Father):** Run `python3 .ase/scripts/ase-topology.py --rollup` to generate `.ase/project-memory/state/FEDERATION_STATE.json`, and for any `unmanaged_children` the Human Owner approved onboarding, run `python3 .ase/scripts/ase-topology.py --onboard-child <subfolder>`.
   - **If `role == "standalone"` or `role == "member"`:** If a real `Fast CI command` is declared (and is not `none`), run it once unchanged and record the result. A failure or missing command during `/ase-adopt` is **never** a blocker that stops adoption or marks the task `BLOCKED`—record any failure in `state/KNOWN_ISSUES.md` (or record `NOT RUN` if `none` or missing tool/service) and proceed to complete `M0-A | PASS`.
   - **If `role == "member"` with an active `ONBOARD_ADOPT` handoff (`HO-NNNN`):** Run `python3 .ase/scripts/ase-topology.py --complete <HO-NNNN> --summary "I completed M0-A adoption and verified the baseline."`.
3. Run `python3 scripts/build-traceability.py --mode lite` and confirm it executes.
4. Confirm the ASE files are not staged or tracked unless the Human Owner chose to version them: `git status --short` must not list them in `local` footprint.
5. Set `PROJECT_STATE.md` to `M0-A | PASS` with the approval date, stack, and baseline summary; leave `M0` as `NOT APPLICABLE (local Git mode)`. Set the task `DONE`, append one row with `scripts/append-task-log.py`, and log the baseline step in `.ase/project-memory/state/PROCESS_LOG.md` via `python3 .ase/scripts/log-process.py --task <ID> --command /ase-adopt --trigger "Initial M0-A baseline adoption" --what "I established the M0-A as-is baseline and project configuration" --why "Enable traceable task execution (HAG-02)"`.

## 5. Hand off (Single-Channel Output Rule — Hard 4-Line Chat Cap)

Record the written files, Fast result, known issues, and `git-advisor.py` output in the task's execution report on disk, and in chat output **at most 4 lines** pointing to `[PROJECT_STATE.md](file:///...)` and asking if the Human Owner wants to chain into `/ase-plan` (or generate an optional `as-is-report` PDF / `/ase-plugin`):

- one bounded change → `/ase-plan` quick task, then `/ase-task`;
- a larger feature → `/ase-plan` with the feature description;
- before the team PR → `/ase-review` in local mode for a review report and PR draft;
- **proactive plugin proposal (if applicable):** if discovery revealed domain-specific guardrails, multi-tool conventions, or reusable verification scripts that could benefit similar projects, proactively ask whether the Human Owner wants to package them into an ASE-external plugin via `/ase-plugin` (`plugins/<slug>/`);
- **optional stakeholder PDF proposal:** ask whether the Human Owner wants to generate an optional stakeholder-level **As-Is Discovery & Architecture Baseline PDF** (`doc_type: "as-is-report"`, saved to `deliverables/01-discovery/` with its spec in `.ase/specs/`, using the configured `work` Sopra Steria Group profile or `personal` project-suited profile) via `build-stakeholder-pdf.py`;
- **Git Milestone Proposal (`m0`):** run `python3 .ase/scripts/git-advisor.py --milestone m0 --task-id <ID>` (or `scripts/git-advisor.py`) and present the milestone Git recommendation based on whether a GitHub remote is connected (`no-remote` vs `github-remote`) and `Project context` (`personal`: offer to execute the proposed Git/GitHub commands upon confirmation; `work`: present the commands for manual execution only, never executing Git mutations as an agent).

Stop; do not start product work.
