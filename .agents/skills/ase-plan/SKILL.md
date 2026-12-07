---
name: ase-plan
description: Turn an approved project idea into a minimal Lite MVP specification and traceable backlog, or continuously update Project Memory from call notes, screenshots, and inputs/ (/ase-plan, /ase-memo, /ase-context). Use when asked to run /ase-plan, /ase-memo, /ase-context, update project memory/context, or re-plan existing ASE work.
---

# `/ase-plan` (and Interchangeable Aliases `/ase-memo` & `/ase-context`)

> If the repository's root `AGENTS.md` belongs to the team and is not the ASE rules file, the installer placed the ASE rules in `.agents/AGENTS.md`; every reference to `AGENTS.md` in this skill means that file. When `.ase/` encapsulation is present, `project-memory/`, `specs/`, `scripts/`, and `templates/` resolve under `.ase/`. Always use first-person singular (`"I"`, addressing the Human Owner as `"you"`, never `"we"`).

`/ase-plan`, `/ase-memo`, and `/ase-context` are interchangeable entry points with three modes:
- **Mode 0 — Conversational Co-Design Mode (Pre-Task Chat Discussion):** When the Human Owner discusses ideas, problems, or architecture in chat without asking to create/update the backlog, modify **zero** repository files and discuss directly in chat.
- **Mode 1 — Continuous Context & Memory Update Mode (`/ase-memo`, `/ase-context`, `/ase-plan <note>`, or natural chat paste/screenshot):** Incrementally ingests `inputs/` and chat notes/screenshots, auto-applies Bucket 1 non-HAG updates immediately without opening a `T-NNNN` task, queries Graphify (`--query-graph`) in 0 tokens, and gates Bucket 2 normative changes (`HAG-02`..`HAG-06`), chaining into Mode 2 upon approval when the backlog or architecture must be reshaped.
- **Mode 2 — Backlog, Wave & WBS Detour Planning Mode (`/ase-plan`):** Creates or updates one Lite planning increment (`mvp-specification.md`, `REQ-NNN`, `W-NN`, `F-NNN`, `US-NNN`, `T-NNNN` / `T-NNNN.1`), assigning each task its explicit `task_type` (`discovery | design | implementation | verification | deploy | documentation | ops`).

## 0. Step 0 Prerequisite Check & Mode Triage (`check-prereq.py` + `sync-inputs.py`)

1. Run `python3 scripts/check-prereq.py --command ase-plan` (or `--command ase-memo` / `--command ase-context`, using `.ase/scripts/check-prereq.py` when encapsulated).
   - **Upstream Prerequisite Chaining:** If `check-prereq.py` exits with `1` (e.g. `M0`/`M0-A` is not `PASS` or a cloned release folder is waiting for `/ase-switch`), record the `prerequisite_chain` via `python3 scripts/sync-inputs.py --set-chain "<prereq> -> /ase-plan"`, ask the Human Owner for approval to execute the prerequisite command first, and **automatically continue** into `/ase-plan` once approved.
2. Run `python3 scripts/sync-inputs.py --status --ensure-graphifyignore` (or `.ase/scripts/sync-inputs.py`) to inspect `inputs/` via SHA-256 digests (`state/INPUTS_STATE.json`):
   - **Read ONLY `new_files` and `modified_files` in `inputs/`**, never re-reading `unchanged_files` from earlier months (`🔻 Reduce Token Cost`).
3. **Autonomous 2-Bucket HAG Triage (Mode 1 — Continuous Context & Memory Update):**
   Whenever the Human Owner invokes `/ase-memo`, `/ase-context`, pastes call/meeting notes or screenshots in chat, or drops files in `inputs/`:
   - **Bucket 1 (Non-HAG Descriptive & Informational Context — Auto-Applied Immediately with Zero Task Ceremony):**
     - Patch non-HAG rows of `dcp/00-project-management/project-charter.md` (*Chi*, *Perché*, *Quando*, *Come* governance) via `python3 scripts/sync-inputs.py --patch-charter "Key=Value"`.
     - Patch non-architectural team conventions in `dcp/03-design/conventions.md` and environment blockers in `state/KNOWN_ISSUES.md`.
     - If `graphify-out/graph.json` exists, run `python3 scripts/sync-inputs.py --query-graph "<module-or-concept>"` (`0` tokens, `< 50ms`) to find connected files, check for Graphify **God-Node** coupling (`HAG-02`), and identify impacted open tasks (`T-NNNN`).
     - Append the chronological entry to `state/CONTEXT_LOG.md` (and set `Context Alerts` on `state/NEXT_TASK.md` if open tasks are affected) via `python3 scripts/sync-inputs.py --append-log --source "<source>" --summary "<summary>" --updated "<files>" --hag-status "<NONE | PENDING:HAG-XX>" [--alert-next-task "<warning>"]`.
     - Mark ingested `inputs/` files via `python3 scripts/sync-inputs.py --mark-ingested`.
   - **Bucket 2 (HAG-Governed Normative Changes — Gated Before Modifying Normative Files):**
     - If the note/screenshot triggers **`HAG-02`** (architecture, ADR, or backlog scope/task reshape), **`HAG-03`** (auth, GDPR/PII, data model, destructive migration), **`HAG-04`** (FinOps/cloud/query/token cost or SLA ceiling), **`HAG-05`** (new external dependency/license), or **`HAG-06`** (gate waiver):
       1. Apply all Bucket 1 updates first and log `PENDING:HAG-XX` in `state/CONTEXT_LOG.md`.
       2. Run `python3 scripts/check-prereq.py --post --command ase-memo` and record the pending chain (`python3 scripts/sync-inputs.py --set-chain "/ase-memo -> /ase-plan"`).
       3. Present the **Memory Update Receipt** (*1. Auto-Applied Bucket 1 Updates*, *2. Impacted Open Tasks / Graphify Nodes*, *3. Combined HAG + Reactive Chain Approval Prompt to execute Mode 2 `/ase-plan`*) and wait for confirmation.
   - If the update contains only Bucket 1 items (no backlog or HAG changes), present the Memory Update Receipt and stop without opening a `T-NNNN` task!

## 1. Check project and input for Mode 2 (Backlog & Roadmap Planning)

1. Read `AGENTS.md`, `project-memory/dcp/00-project-management/project-charter.md`, `project-memory/state/PROJECT_STATE.md`, `IMPLEMENTATION_STATUS.md`, `NEXT_TASK.md`, `CONTEXT_LOG.md`, the relevant DCP requirements and implementation files, and applicable ADRs.
2. Proceed only when `PROJECT_STATE.md` records `M0 | PASS` or `M0-A | PASS` and the project mode is Lite.
3. Use the user's supplied idea or planning change. If none is provided, ask for it; do not invent product scope.
4. Load only relevant role cards from `.agents/skills/ase-roles/SKILL.md`. Consult the Product & Project Manager and Solution Architect cards; involve other roles only when the scope or risk requires them.

## 2. Open the planning task

1. If the user supplies a planning-task ID, resume that task only if its status is `IN_REVIEW` and it has pending approval or post-approval work; switch to its `task/<ID>` branch without discarding changes. Otherwise, when exactly one planning task is `IN_REVIEW`, resume it and its branch. If there are multiple pending planning tasks and no ID was supplied, ask which to resume. Do not create a duplicate task for an open plan.
2. If there is no planning task to resume, allocate an ID with `python3 scripts/next-id.py --type task`, then create or switch to `task/<ID>` from `main` without discarding existing work.
3. Create `project-memory/dcp/04-implementation/tasks/<ID>-plan-<slug>.md` from `templates/task-template.md`. Leave `parent` empty: a planning task is not an implementation task in the backlog, and the traceability matrix only links implementation tasks under a User Story or Work Package. Record the Wave or Feature being planned in the task's notes and report instead. Use the configured engine, `risk: medium`, `status: IN_PROGRESS`, and `correction_cycles: 0`.
4. Give this planning task criteria covering the approved plan, stable IDs, updated state files, and validation of all generated references. Record the request and a concise proposal in its execution report.
5. Do not set `NEXT_TASK.md` to the planning task; it is a separate, bounded planning operation.

## 3. Prepare the Lite plan proposal

1. Read the relevant DCP sections and current backlog before proposing changes. For a new project, prepare:
   - `project-memory/dcp/01-requirements/mvp-specification.md`;
   - `functional-requirements.md` entries using `REQ-NNN`;
   - one or more Wave specifications using `W-NN`;
   - Feature specifications (`F-NNN`, or `WP-NNN` for non-functional Work Packages);
   - User Story files (`US-NNN`);
   - execution-ready task files (`T-NNNN`) with explicit risk and observable criteria.
2. Use the document templates in `templates/`. Keep Lite planning proportional: plan only the approved MVP and avoid detailed artifacts that will be stale before they are needed.
3. Map each requirement to at least one User Story, each User Story to a Feature, and each Feature to a Wave. Each implementation task has a parent User Story or Work Package and at least one verifiable criterion.
4. Set task risk to `low`, `medium`, or `high` based on impact. Do not downgrade risk to avoid a gate. Apply the primary optimization drivers for `/ase-plan` (`AGENTS.md` §12): minimize Time-to-Value, Cost (`HAG-04`), and Coupling/Dependencies (`HAG-05`), and maximize User Usability (UX/DX), Security (`HAG-03`), and Traceability. Identify active HAGs (`HAG-02` for architecture, `HAG-03` for auth/data, `HAG-04` for cost/latency, `HAG-05` for any new external dependency) and stop to ask the Human Owner where approval is required.
5. **Single-Channel Output Rule (Hard 4-Line Chat Cap):** Before any normative DCP or backlog file is written or changed, write the proposed MVP scope, requirements, hierarchy, IDs, risks, criteria, and file changes into the planning task file (`dcp/04-implementation/tasks/<ID>-plan-<slug>.md`), and in chat output **at most 4 lines** (clickable link to `[<ID>-plan-<slug>.md](file:///...)` + explicit approval question—**never** paste or summarize the proposal tables/items in chat). The command invocation alone is not approval of generated scope.
6. For an approved decision governed by an HAG, create an `ADR-NNN` record from `templates/adr-template.md` after the Human Owner approves it. Do not record an unapproved proposal as an accepted ADR.

If approval is pending, set the planning task to `IN_REVIEW`, record the proposal on `task/<ID>` and wait. Do not modify the normative backlog or `NEXT_TASK.md`. The Human Owner can approve or revise the proposal in the current conversation, or resume it with `/ase-plan <T-NNNN>` in a later conversation. If the Human Owner rejects the proposal, set the planning task to `BLOCKED`, record the decision and append exactly one `BLOCKED` row through `scripts/append-task-log.py` on the task branch, then stop without merging.

## 4. Allocate IDs and apply the approved plan

After explicit approval:

1. Allocate every new ID with `scripts/next-id.py` (`requirement`, `wave`, `feature`, `work-package`, `user-story`, `task`, or `adr`). Never reuse a gap or renumber an existing item. Re-check the next ID immediately before creating each artifact.
2. Write approved requirements in `functional-requirements.md`; create User Stories under `project-memory/dcp/01-requirements/user-stories/`; create Wave, Feature and Task files in their corresponding `project-memory/dcp/04-implementation/` folders.
3. For re-planning, preserve each item's ID and filename. Update `parent` and affected links when moving an item between Waves. Do not delete, silently rewrite, or re-number existing approved scope; present material changes for approval first.
4. Update `mvp-specification.md` with the approved scope and approval date. It links to requirements and stories instead of duplicating them.
5. Update `IMPLEMENTATION_STATUS.md` with the approved MVP, planned Waves/Features, and task status. Set `NEXT_TASK.md` to the first approved, ready `TODO` implementation task; do not replace an existing active assignment without human approval. If no task is ready, state why and leave it unassigned.

## 5. Validate and close the planning task

1. Verify IDs are unique, each parent/reference resolves, all criteria are observable, risk and engine values are valid, and `NEXT_TASK.md` points to an existing `TODO` implementation task (or clearly states why none is assigned).
2. Record changed files, approval evidence, validation results, and remaining issues in the planning task's execution report.
3. Set the planning task to `IN_REVIEW`; inspect the full diff, run the declared preliminary checks, commit with a `T-NNNN:` message, and follow the repository's authorized merge procedure into `main`. Never merge into `accepted`.
4. Run the configured CI on `main`, or the declared Fast CI command as local gate evidence when hosted CI is not configured. If a check fails, count one correction cycle, make only a bounded plan correction, and rerun the relevant checks. At three failed cycles, set `BLOCKED`, record the impact, and stop without merging the blocked branch.
5. Set the planning task to `DONE` only after the approved artifacts and state updates pass validation and the applicable gate passes on `main`. For `DONE` or `BLOCKED`, append exactly one task-log entry using `scripts/append-task-log.py` and record the planning step in `.ase/project-memory/state/PROCESS_LOG.md` via `python3 scripts/log-process.py --task <ID> --command /ase-plan --trigger "Backlog planning" --what "I created/updated the approved backlog and assigned NEXT_TASK.md" --why "Traceable task decomposition (HAG-02)"`; never hand-edit the logs.
6. **Single-Channel Output Rule (Hard 4-Line Chat Cap):** Record the full planning summary, `git-advisor.py` commands, and optional follow-up notes inside the planning task's execution report on disk, and in chat output **at most 4 lines** (clickable link to `[NEXT_TASK.md](file:///...)` / `[<ID>-plan-<slug>.md](file:///...)` + the single approval question for the next step):
   - **Optional Stakeholder PDF (`project-plan` / `architecture-dossier`):** Offer to generate a stakeholder-level executive PDF (`build-stakeholder-pdf.py` from `templates/stakeholder-pdf-template.json`, saving the spec in `.ase/specs/` and the PDF in `deliverables/02-planning/` or `deliverables/03-architecture/`, using `context_profile: "work"` with Sopra Steria Group palette/metadata or `"personal"` with a project-suited palette, verified clean via `verify-external-clean.py`).
   - **Proactive Reusable Domain Plugin (`/ase-plugin`):** If 2 or more planned Features/Waves share domain-specific guardrails or deterministic validation scripts that are reusable across similar projects, propose packaging them into an ASE-external plugin under `plugins/<slug>/` (HAG-02).
   - **Git Milestone Proposal (`plan`):** Run `python3 scripts/git-advisor.py --milestone plan --task-id <ID>` (or `.ase/scripts/git-advisor.py`) and include the milestone Git proposal based on remote connectivity (`no-remote` vs `github-remote`), `.ase-install.json` versioned state, and `Project context` (`personal`: offer to execute upon confirmation; `work`: provide commands for manual execution only).
   - **Reactive Downstream Command Chain (`check-prereq.py --post`):** Run `python3 scripts/check-prereq.py --post --command ase-plan`, record the pending chain (`python3 scripts/sync-inputs.py --set-chain "/ase-plan -> /ase-task"`), and ask the Human Owner for approval to execute `/ase-task` on the newly assigned task (do not auto-run `/ase-task` without confirmation).

## Identifier helper

Run from the project root:

```sh
python3 scripts/next-id.py --type requirement
python3 scripts/next-id.py --type wave
python3 scripts/next-id.py --type feature
python3 scripts/next-id.py --type work-package
python3 scripts/next-id.py --type user-story
python3 scripts/next-id.py --type task
python3 scripts/next-id.py --type task --under T-0008      # WBS sub-task T-0008.1, T-0008.2
python3 scripts/next-id.py --type task --under T-0008.1    # Nested WBS sub-task T-0008.1.1
python3 scripts/next-id.py --type adr
```

The helper scans only canonical artifact locations and the append-only task log. If it fails, surface the error and do not guess an ID.

## Roadmap Interruptions (`WBS T-NNNN.1` & Return Stack) and Pivots

When mid-project findings, urgent defects, or pivots interrupt the planned roadmap, use one of these two structured patterns (after Human Owner approval):

1. **Task Interruption & Return Stack (`PAUSED` in `NEXT_TASK.md` — covers both Inner Micro-Sequences and Urgent Hotfixes):**
   - Mechanically, an **Inner Micro-Sequence (Detour)** and an **Urgent Hotfix** use the **exact same pause-and-resume mechanism**: set the interrupted task (e.g. `T-0008`) to `status: PAUSED`, place `T-0008` on the `Return Stack (PAUSED tasks to resume)` in `state/NEXT_TASK.md`, queue the 1..N interrupting tasks in `NEXT_TASK.md`, and automatically pop `T-0008` from the Return Stack when the interruption finishes.
   - Choose the ID and `parent` based only on **whether the interruption belongs to the paused task's scope**:
     - **In-scope detour or fix (`WBS T-0008.1`, `T-0008.2`, `T-0008.1.1`):** When the inserted steps or bug fix are needed to complete `T-0008` itself (or its User Story/Feature), allocate WBS dotted IDs with `python3 scripts/next-id.py --type task --under T-0008` (`parent: T-0008`, optionally setting `external: BUG-NNN`) so it is immediately clear those steps were inserted later inside `T-0008`.
     - **Out-of-scope urgent hotfix (`BUG-NNN` + `T-NNNN`):** Only when an urgent defect belongs to a *different, unrelated* Feature/Wave (where rolling it under `T-0008` would pollute `T-0008`'s Feature traceability), allocate a top-level task `T-NNNN` with `parent` set to the affected Feature/Story (and `external: BUG-NNN`) while still pausing `T-0008` on the Return Stack.
2. **Roadmap Pivot (`Pivot / Re-scope`):**
   - Never delete or renumber existing IDs. Mark obsolete tasks/stories/features as `status: SUPERSEDED` (adding `superseded_by: <ID or ADR-NNN>`) or `status: DEFERRED` (adding `deferred_to: <W-NN>`), log terminal transitions in `state/TASK_LOG.md`, record an `ADR-NNN` if architecture changed (`HAG-02`), and insert the new replacement items.

## Local Git mode

When `AGENTS.md` sets `Git mode` to `local`:

- The prerequisite is `M0-A | PASS` in `PROJECT_STATE.md` (from `/ase-adopt`) instead of `M0 | PASS`.
- Do not create branches, commit or merge. Apply the approved plan in the working tree; the planning task becomes `DONE` after the validation in section 5 passes and the Human Owner confirms the result.
- **Quick task.** For a single bounded change (bug fix, small feature, investigation) the Human Owner may ask for one task instead of a Wave plan. Create one task from `templates/task-template.md` with an empty `parent` (or the related `F-NNN`/`WP-NNN` if one exists), observable criteria and a risk class; show it and assign it in `NEXT_TASK.md` after approval. No MVP specification, Wave or User Story is required. A parentless task is reported as a traceability warning, which is accepted in Lite.
