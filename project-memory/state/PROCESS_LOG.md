# Process & Modification Ledger (`PROCESS_LOG.md`)

Append-only chronological ledger of every project modification step (both `PLANNED` Wave/Feature tasks and `UNPLANNED` WBS detours, Quick Tasks, hotfixes, and correction cycles), managed deterministically via `scripts/log-process.py`.

> **Usage:** Hidden inside `.ase/project-memory/state/` during runtime. Open at project completion to study the end-to-end engineering process or extract repeatable automation patterns via `/ase-plugin` (`python3 .ase/scripts/log-process.py --summary`), or inspect during anomaly diagnosis (`Diagnostic Agent`).

| Step ID | Timestamp | Task ID | Origin | Command | Pattern Tag | What Was Done | Where (Paths) | Verification |
|---------|-----------|---------|--------|---------|-------------|---------------|---------------|--------------|
