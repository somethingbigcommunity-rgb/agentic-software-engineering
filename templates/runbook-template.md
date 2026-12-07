---
task_id: T-NNNN
parent: US-NNN
task_type: implementation
risk: low
execution_mode: runbook
parity_mode: 1:1-strict
status: IN_PROGRESS
---
# Runbook `T-NNNN` — <Task Title>

> **Technical Execution Runbook (`1:1 Execution Parity — Zero Hidden Steps`):** Every command, query, file modification, and intermediate fix for `T-NNNN` must be recorded in this file in exact execution order. Never use external temporary scripts in `scratch/` or `/tmp/`. When finished (or if any step fails), reply in chat so `/ase-task` can verify the criteria and mark `T-NNNN` `DONE`.

## 1. Objective, Risk & HAG Checkpoints

- **Objective:** <1–2 sentence summary>
- **Task File:** `<path to dcp/04-implementation/tasks/T-NNNN-slug.md>`
- **Risk Class:** `low | medium | high`
- **Active HAG / Driver Guardrails:** `<NONE | HAG-03 Security/Data | HAG-04 Cost/Latency | HAG-05 Dependencies>`

## 2. Pre-Flight Check

Run in your terminal before starting:

```sh
pwd
git status --short
```

## 2.5 Correlated Files & Ripple-Effect Matrix (`check-coherence.py`)

> Every correlated file discovered by `python3 .ase/scripts/check-coherence.py --targets <files>` must be either updated in Step 3 below or explicitly marked `VERIFIED COMPATIBLE (<reason>)` so zero correlated files are left out of sync.

| Correlated File | Correlation Layer(s) | Why It Is Correlated | Action in This Runbook |
|---|---|---|---|
| `<path/to/correlated_file>` | `SYMBOL_REF` / `COUNTERPART_LAYER` | `<symbol or layer link>` | `UPDATE in Step N` or `VERIFIED COMPATIBLE (<reason>)` |

## 3. Step-by-Step Implementation Instructions

### Step 1 — <Short action title>
- **Target File:** `[<basename>](file:///absolute/path/to/file#L1-L20)`
- **Action:** <Create file / Replace lines L10–L25 / Append section>

```<lang>
<exact copy-pasteable code or command>
```

### Step 2 — Intermediate Fixes & Evidence-Grounded Correction Cycles (`Zero Guessing Rule`)
- *Record here in exact chronological order any intermediate command, query, or fix discovered during execution. Whenever `correction_cycles >= 1`, you MUST consult official documentation before applying any fix and complete a `Correction Cycle N` block below (`check-coherence.py --verify-runbook-parity` blocks closure if `Official Grounding Source:` is missing):*

#### Correction Cycle 1 (Required when `correction_cycles >= 1`)
- **Failed Command / Error:** `<exact error output or N/A if correction_cycles == 0>`
- **Root Cause:** `<why it failed>`
- **Official Grounding Source:** `<URL of official documentation consulted OR exact CLI --help / pydoc inspection command + authoritative syntax/rule>`
- **Verified Fix Applied:** `<exact change applied based on official docs>`

## 4. Verification & Acceptance Criteria Checklist

Run the verification command(s) below and confirm each criterion passes:

```sh
<declared Fast CI command and focused test command>
```

- [ ] **Criterion 1 (`REQ-NNN` / `US-NNN`):** <Expected observable output>

## 5. Rollback / Recovery Commands (If Needed)

```sh
git checkout -- <modified-files>
# Or after automatic per-task commit (IN_REVIEW -> DONE):
git revert <commit_sha>
```
