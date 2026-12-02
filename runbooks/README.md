# Technical Execution Runbooks (`runbooks/`)

This folder holds AI-generated, step-by-step technical runbooks (`runbooks/T-NNNN-<slug>.md`) compiled by `/ase-task` when `Task execution mode` is set to `runbook` (the default in `AGENTS.md`).

- **How to use:** When `/ase-task` compiles a runbook for the active task `T-NNNN`, open `runbooks/T-NNNN-<slug>.md`, follow the ordered file/CLI steps and verification commands, and reply *"Done"* in chat so `/ase-task` can verify the result and close `T-NNNN`.
- **Technical Working Material Only:** `runbooks/` is strictly for your technical execution. It is **never** included in stakeholder `deliverables/` (`/ase-pack`) or exported `.zip` handover archives (`/ase-export`), and is excluded from Git by default in local mode via `.git/info/exclude`.
