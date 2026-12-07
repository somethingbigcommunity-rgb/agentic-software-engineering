---
name: ase-task
description: Execute exactly one assigned ASE task with the Iteration Protocol, verification, correction-cycle limit, state updates, and task log entry. Use when asked to run /ase-task or execute the next assigned task.
---

# `/ase-task`

> If the repository's root `AGENTS.md` belongs to the team and is not the ASE rules file, the installer placed the ASE rules in `.agents/AGENTS.md`; every reference to `AGENTS.md` in this skill means that file. When `.ase/` encapsulation is present, `project-memory/`, `artifacts/`, `scripts/`, and `templates/` resolve under `.ase/`. Always speak and draft commit/PR/handover messages in first-person singular (`"I"` / `"Io"`, never `"we"` / `"noi"`).

Execute one assigned task and stop. Follow `AGENTS.md` and the Iteration Protocol in `project-memory/dcp/04-implementation/iteration-protocol.md`. Do not improvise if a required project command, script, or skill is missing.

## 1. Check prerequisites, select, and validate the task

0. Run `python3 scripts/check-prereq.py --command ase-task` (or `.ase/scripts/check-prereq.py --command ase-task`). If it exits with `1` (because `M0`/`M0-A` is incomplete, no task is assigned in `NEXT_TASK.md`, or the assigned task is `BLOCKED`), record the `prerequisite_chain` via `python3 scripts/sync-inputs.py --set-chain "<prereq> -> /ase-task"`, ask the Human Owner for approval to execute the prerequisite command (`/ase-adopt`, `/ase-setup`, or `/ase-plan`) first, and automatically continue into `/ase-task` once approved. If `check-prereq.py` warns of an active `Context Alerts` banner in `NEXT_TASK.md`, ask the Human Owner whether to adjust the task via `/ase-plan` first or clear the alert (`sync-inputs.py --clear-alerts`) and proceed.
1. Read `AGENTS.md` (including `Task execution mode`: `runbook` by default, or `agent`), `project-memory/state/NEXT_TASK.md`, and the referenced task file (including `task_type: discovery | design | implementation | verification | deploy | documentation | ops`). An explicit task ID supplied by the human takes precedence over `NEXT_TASK.md`. If the Human Owner is only discussing or co-designing in chat without assigning a task (`Mode 0 — Conversational Co-Design`), modify zero repository files. Before modifying any file for the assigned task, run `python3 scripts/git-advisor.py --ensure-clean-baseline --task-id <T-ID>` so any pre-existing uncommitted work is snapshotted into a clean baseline commit first. If the Human Owner explicitly says in chat *"execute `T-NNNN` directly as agent"* (or *"generate a runbook for `T-NNNN`"*), honor that per-task override without modifying `AGENTS.md`.
2. Execute no more than one task per invocation. If no task is assigned, the task file is missing, required fields or verifiable criteria are absent, or its status is `DONE` or `BLOCKED`, make no implementation changes; explain the blocker.
3. Check applicable HAGs, dependencies, DCP sections, and ADRs before proceeding. Stop for human approval where required.

## 1A. Default Execution Flow: `Task execution mode: runbook` (2-Pass Just-in-Time Runbook Compiler & Verifier)

When `Task execution mode` is `runbook` (the default in `AGENTS.md`, and no per-task `agent` override was requested):

1. **Pass 1 — Just-in-Time Runbook Compilation & 4-Layer Correlation Discovery (`status: TODO` → `IN_PROGRESS`):**
   - Run `python3 scripts/check-coherence.py --targets <target-files>` (or `.ase/scripts/check-coherence.py`) in `0` LLM tokens to discover **every correlated file** across symbol references (`SYMBOL_REF`), structural counterparts (`COUNTERPART_LAYER`), Graphify neighbors (`GRAPHIFY_NEIGHBOR`), and `PROCESS_LOG.md` co-changes (`HISTORICAL_COCHANGE`).
   - Inspect the target files and correlated files **in read-only mode** (reflecting the latest state from all prior tasks). Do **not** modify application code or execute task shell commands yourself.
   - Using `templates/runbook-template.md` (or `.ase/templates/runbook-template.md`), write the complete, copy-paste-ready technical runbook to **`runbooks/<T-NNNN-slug>.md`** at the workspace root (`runbooks/` is a visible technical working folder that is never included in `deliverables/` or `/ase-export`), populating **`## 2.5 Correlated Files & Ripple-Effect Matrix`** and including steps to update **all** correlated files inside `T-NNNN` (unless a correlated change crosses an `HAG-02`..`05` boundary, in which case propose a WBS `T-NNNN.1` sub-task):
     - **Section 1:** Objective, risk class (`low | medium | high`), and active `HAG-03`/`04`/`05` checkpoints.
     - **Section 2:** Pre-Flight Check (`pwd`, `git status --short`, branch check).
     - **Section 3:** Ordered Step-by-Step Implementation Instructions (`Step 1..N`) with clickable file links (`[file](file:///...#L10-L25)`), exact code blocks/replacements, and exact CLI/SQL commands for the Human Owner to run.
     - **Section 4:** Verification & Acceptance Criteria Checklist (exact `Fast CI` / test commands and expected outputs mapped to `REQ-NNN` / `US-NNN`).
     - **Section 5:** Rollback / Recovery Commands.
   - Set the task `status` in `dcp/04-implementation/tasks/<T-NNNN-slug>.md` to `IN_PROGRESS`, record `[runbooks/<T-NNNN-slug>.md](../../../runbooks/<T-NNNN-slug>.md)` in its execution report, and update `state/NEXT_TASK.md` to `IN_PROGRESS`.
   - **Single-Channel Output Rule:** Output **only** a 2–4 line message in chat with the clickable link to `[runbooks/<T-NNNN-slug>.md](file:///...)` telling the Human Owner to execute the runbook and reply *"Done"* (or paste any error) when finished—**never** paste or repeat the runbook contents in chat! Stop and wait.

2. **Pass 2 — Post-Execution Verification & Closure (`status: IN_PROGRESS` with `runbooks/<T-NNNN-slug>.md` present → `DONE`):**
   - When the Human Owner finishes executing the runbook and replies *"Done"* (or re-runs `/ase-task`):
     - Inspect `git status --short`, `git diff`, `python3 scripts/check-coherence.py --verify-diff` (to confirm zero dangling references in unmodified correlated files), and any terminal output provided by the Human Owner against the task's acceptance criteria (`verify-external-clean.py` on external files).
     - **If any criterion or check failed:** Increment `correction_cycles` once (up to 3 before `BLOCKED`), consult official documentation first (**Zero Technical Guessing Rule**, `ADR-014`), update `runbooks/<T-NNNN-slug>.md` in-place with `Official Grounding Source:` and the exact intermediate fix/command (`1:1 Runbook Parity` — never use external `scratch/` or `/tmp/` scripts), and point the Human Owner to the corrected step in chat.
     - **If all criteria pass:** Confirm `python3 scripts/check-coherence.py --verify-runbook-parity` passes (`0` undocumented modified files, `0` `scratch/` references). Because the Human Owner executed the changes personally, `HAG-01` acceptance is satisfied. Set the task `status` to `DONE`, append one row to `state/TASK_LOG.md` via `scripts/append-task-log.py`, append the step to `.ase/project-memory/state/PROCESS_LOG.md` via `python3 scripts/log-process.py --task <T-ID> --command /ase-task --trigger "Runbook task execution" --what "<what I changed>" --why "<rationale & driver>" [--pattern-tag "<tag>"]`, rebuild `TRACEABILITY.md` via `scripts/build-traceability.py`, advance `state/NEXT_TASK.md`, automatically execute `python3 scripts/git-advisor.py --auto-commit-task <T-ID>` (committing the task locally in both `personal` and `work` modes and recording `commit_sha`), and in chat output **at most 4 lines** (`Single-Channel Output Rule`: clickable link to the updated task file + `check-prereq.py --post` next-step prompt).

---

## 1B. Direct Agent Execution Flow: `Task execution mode: agent` (or On-Demand Chat Override)

When `AGENTS.md` sets `Task execution mode` to `agent` (or the Human Owner explicitly asks in chat to *"execute `T-NNNN` directly as agent"*), follow Sections 2–4 below **while still enforcing Zero Hidden `scratch/` Scripts and 1:1 Runbook Parity** (you must still create and update `runbooks/<T-NNNN-slug>.md` with every single command, query, and intermediate fix you execute, and never create temporary scripts in `scratch/` or `/tmp/`):
4. If the task is already on `task/<ID>`, continue there. Otherwise create or switch to `task/<ID>` from the current `main`. Do not overwrite or discard existing work.
5. Set the task status to `IN_PROGRESS`. Load only relevant cards from `.agents/skills/ase-roles/SKILL.md`; do not activate every role.

## 2. Inspect and plan

Follow Iteration Protocol steps 1–3: inspect relevant project context and code, reuse existing modules/utilities before creating new abstractions (`AGENTS.md` §12), identify affected files and architecture/cost/dependency conflicts (`HAG-02`, `HAG-03`, `HAG-04`, `HAG-05`), and apply the risk-specific primary drivers (`risk: low` → Usability UX/DX & Simplicity; `risk: medium` → Quality/Correctness & Runtime Cost/Latency; `risk: high` → Security/Privacy & Blast Radius), then record a concise implementation and verification plan in the task's execution report. If the task conflicts with approved architecture or requires an unapproved external dependency (`HAG-05`) or cost/latency increase (`HAG-04`), stop and report it.

## 3. Implement and verify

Implement only the assigned task. Map every acceptance criterion to evidence. Run the project's declared focused checks and `scripts/ci/fast.sh` when available and applicable. Report missing commands explicitly; never treat a skipped or unavailable check as passing.

When verification fails:

1. Treat the complete verification run as one failed cycle, even if several commands in that run fail.
2. Increment `correction_cycles` once and record the command, expected and actual results in the task report.
3. If the count is 1 or 2, **trial-and-error guessing is strictly forbidden (`ADR-014`)**: consult authoritative official documentation first (official docs via web search, CLI `--help` / `pydoc` / module inspection, or dedicated documentation skills/MCPs), record `Failed Command / Error`, `Root Cause`, `Official Grounding Source`, and `Verified Fix Applied` in `runbooks/<T-NNNN-slug>.md`, and use `templates/correction-prompt.md` to make a bounded correction, then rerun the failed check and relevant regressions.
4. At count 3, do not attempt another correction. Set `BLOCKED`, record the Change Impact Analysis (root cause, affected artifacts, proposed changes, regression checks, and human decision needed), append one log entry using the script below, and stop.

Do not reset the cycle count during a task run. A later human-authorized restart must be explicit in the task history.

If a required specialist review cannot be obtained, record it as `UNAVAILABLE`, not as a successful review. A documented checklist by the implementing agent is useful evidence but is not independent review; record the remaining limitations and keep the task `IN_REVIEW` until the Human Owner decides whether the project's acceptance criteria allow closure. Do not waive an active gate without its required approval.

## 4. Review and close

After all criteria pass:

1. Record changed files, verification commands/results, evidence, known issues, and architecture deviations in the task report.
2. Set status to `IN_REVIEW` and inspect the complete diff. For any modified or created external-facing files (application code, `plugins/**`, external `docs/**`, or `*.pdf` files — everything outside `project-memory/`, `.agents/`, `.github/`, `templates/`, `scripts/`), run `python3 scripts/verify-external-clean.py <external-paths>` and record its `PASS` output in the task report. If review, `verify-external-clean.py`, or CI finds a problem, return it to `IN_PROGRESS`, count one failed verification cycle, and resolve findings within the remaining correction-cycle budget.
3. Commit task changes with a message starting `T-NNNN:`. Then run `python3 scripts/build-traceability.py --mode <project-mode>` and review its warnings/errors. If it updates `TRACEABILITY.md`, commit that generated file with the same task ID. This is a generated state artifact; never edit it by hand.
4. Follow the repository's preliminary check and merge procedure for `task/<ID>` into `main`; never merge into `accepted`.
5. Confirm the configured CI on `main` is green. If the project is local-only and has no CI automation, run its declared Fast CI command on `main` and record the result explicitly as local gate evidence, not hosted CI. Only after the applicable gate passes set status to `DONE`. If review, merge, or the applicable gate is pending, unavailable, or failing, leave the task `IN_REVIEW` or return it to `IN_PROGRESS` for a failed check; do not log it as closed.
6. For a terminal `DONE` or `BLOCKED` task, append exactly one row to `project-memory/state/TASK_LOG.md` with the helper script. Do not hand-edit or rewrite the log:

   ```sh
   python3 scripts/append-task-log.py \
     --log project-memory/state/TASK_LOG.md \
     --date YYYY-MM-DD \
     --task T-NNNN \
     --parent US-NNN \
     --engine antigravity \
     --outcome DONE \
     --cycles 0 \
     --note "Short outcome"
   ```

   Use an empty `--parent` if the task has no parent. Use the actual project engine (`antigravity` or `vscode`), date, final cycle count, and a concise note. If the helper fails, surface the error and do not claim the log was updated.

7. Update `NEXT_TASK.md` and other descriptive state only when the task provides enough evidence to do so. When completing an inner WBS sequence task (`T-NNNN.1`, `T-NNNN.2`, `T-NNNN.1.1`), advance `NEXT_TASK.md` to the next task in `Queued next in inner sequence`; when the inner sequence is empty, pop the `Return Stack (PAUSED tasks to resume)` in `NEXT_TASK.md` and restore the paused parent task (`T-NNNN`) back to `IN_PROGRESS` (or `TODO`). Do not hand-edit `TRACEABILITY.md`; rebuild it with `scripts/build-traceability.py`.
8. Log the step in `.ase/project-memory/state/PROCESS_LOG.md` via `python3 scripts/log-process.py --task <T-ID> --command /ase-task --trigger "Task execution" --what "<what I changed>" --why "<rationale & driver>" [--pattern-tag "<tag>"]`, run `python3 scripts/check-prereq.py --post --command ase-task`, record all status/files/checks/git-advisor details in the task file on disk, and in chat output **at most 4 lines** (`Single-Channel Output Rule`: clickable link to `[<T-ID-slug>.md](file:///...)` + `HAG-01` / next-command approval prompt—never repeat the execution report in chat).

## Local Git mode

When `AGENTS.md` sets `Git mode` to `local`, these rules replace the branch, commit, merge and CI steps above:

- Work in the current working tree and branch. Do not create or switch branches, commit, push, or open PRs. Require the Human Owner to confirm before starting if the worktree already has unrelated changes, and never discard them.
- Run the declared `Fast CI command` (not `scripts/ci/fast.sh`) and the focused checks for the change. If it is `none`, record that no automated check exists; do not claim one passed.
- After the criteria pass, run `build-traceability.py --mode lite` and `log-process.py`, set the task `IN_REVIEW`, write the `git status --short`, `git diff` summary, and `git-advisor.py --milestone task --task-id <ID>` output into the task file on disk, and in chat output **at most 4 lines** (`Single-Channel Output Rule`: clickable link to the task file + `HAG-01` acceptance prompt). Place any reconciliation or verification outputs in `deliverables/04-verification/` and verify them with `verify-external-clean.py`.
- Enforce the `Project context` execution policy from `git-advisor.py` (`ADR-014`):
  - **100% Automatic Per-Task Local Commit (`IN_REVIEW -> DONE` in ALL modes):** Once the Human Owner accepts the diff (`HAG-01`), set the task `DONE`, append the `TASK_LOG.md` row, and **immediately execute `python3 scripts/git-advisor.py --auto-commit-task <ID>`** in both `personal` and `work` modes (in `work` unversioned mode, `--auto-commit-task` automatically excludes `.ase/` and `runbooks/`, verifies zero-ASE-footprint, and commits only clean project files in first-person singular `"I ..."`). The Human Owner never runs manual `git commit` commands at task closure.
  - **`Project context: personal` (remote actions):** Offer to execute `git push` (if a remote is connected) upon confirmation.
  - **`Project context: work` (remote actions):** Present any remote `git push` / PR commands for the Human Owner to run manually, and **never** execute `git push`, branch, or remote commands yourself.
- Set the task `DONE`, append the task-log row, and run `git-advisor.py --auto-commit-task <ID>` only after the Human Owner states that the diff is accepted (HAG-01 in local mode). If the human rejects it, count one failed cycle and correct within the budget.
