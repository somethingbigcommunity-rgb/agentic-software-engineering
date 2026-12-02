---
task_id: T-NNNN
parent: US-NNN
risk: low
execution_mode: runbook
status: IN_PROGRESS
---
# Runbook `T-NNNN` — <Task Title>

> **Technical Execution Runbook (`Task execution mode: runbook`):** Follow the ordered steps below to execute `T-NNNN`. When finished (or if any step fails), reply in chat so `/ase-task` can verify the criteria and mark `T-NNNN` `DONE`.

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

## 3. Step-by-Step Implementation Instructions

### Step 1 — <Short action title>
- **Target File:** `[<basename>](file:///absolute/path/to/file#L1-L20)`
- **Action:** <Create file / Replace lines L10–L25 / Append section>

```<lang>
<exact copy-pasteable code or command>
```

## 4. Verification & Acceptance Criteria Checklist

Run the verification command(s) below and confirm each criterion passes:

```sh
<declared Fast CI command and focused test command>
```

- [ ] **Criterion 1 (`REQ-NNN` / `US-NNN`):** <Expected observable output>

## 5. Rollback / Recovery Commands (If Needed)

```sh
git checkout -- <modified-files>
```
