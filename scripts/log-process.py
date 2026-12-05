#!/usr/bin/env python3
"""Deterministic Process Step & Modification Ledger Logger for ASE (ADR-011).

Appends structured step entries (`STEP-0001`, `STEP-0002`, ...) to hidden
`.ase/project-memory/state/PROCESS_LOG.md` (or `project-memory/state/PROCESS_LOG.md`)
in 0 LLM read tokens so the Human Owner can:
  1. Study the complete chronological engineering process (both `PLANNED` backlog tasks
     and `UNPLANNED` WBS detours, Quick Tasks, hotfixes, and correction cycles) at project end.
  2. Diagnose anomalies (`BLOCKED` tasks or failed verification cycles) with full causal trace.
  3. Extract repeatable workflow patterns (`--summary` / `pattern_tag`) into automated
     reusable plugins via `/ase-plugin`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

WBS_DOT_RE = re.compile(r"^T-\d{4}(?:\.\d+)+$")
FIRST_PERSON_PLURAL_RE = re.compile(
    r"\b(?:we|we've|we're|we'll|our|ours|us|noi|abbiamo|nostro|nostra|nostri|nostre)\b",
    re.IGNORECASE,
)


def now_stamp() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")


def resolve_memory_dir(root: Path) -> Path:
    encapsulated = root / ".ase" / "project-memory"
    if encapsulated.is_dir():
        return encapsulated
    return root / "project-memory"


def parse_front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    match = re.match(r"\A---\s*\n(.*?)\n---(?:\s*\n|\Z)", text, re.DOTALL)
    if not match:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        m = re.match(r"^([a-zA-Z_][\w-]*):\s*(.*)$", line)
        if m:
            fields[m.group(1)] = m.group(2).strip().strip("'\"")
    return fields


def find_task_file(memory_dir: Path, task_id: str) -> Path | None:
    tasks_dir = memory_dir / "dcp" / "04-implementation" / "tasks"
    if not tasks_dir.is_dir():
        return None
    for p in sorted(tasks_dir.glob("*.md")):
        if p.name.startswith(f"{task_id}-") or p.stem == task_id:
            return p
        fm = parse_front_matter(p)
        if fm.get("id", "").strip() == task_id:
            return p
    return None


def classify_task_origin(memory_dir: Path, task_id: str, explicit_origin: str | None = None) -> str:
    """Classify task step as PLANNED vs. UNPLANNED (<subtype>) while preserving task coherence."""
    if explicit_origin:
        norm = explicit_origin.strip().upper()
        if norm.startswith("PLANNED") or norm.startswith("UNPLANNED"):
            return explicit_origin.strip()

    if not task_id or task_id.lower() == "none":
        return "UNPLANNED (Context/Setup)"

    tfile = find_task_file(memory_dir, task_id)
    fm = parse_front_matter(tfile) if tfile else {}
    parent = fm.get("parent", "").strip()
    external = fm.get("external", "").strip()
    cycles_str = fm.get("correction_cycles", "0").strip()
    cycles = int(cycles_str) if cycles_str.isdigit() else 0

    if cycles > 0:
        return f"UNPLANNED (Correction-Cycle #{cycles})"
    if external.upper().startswith("BUG-"):
        return f"UNPLANNED (Hotfix {external})"
    if WBS_DOT_RE.match(task_id):
        return "UNPLANNED (WBS-Detour)"
    if not parent:
        if tfile and "-adopt-" in tfile.name:
            return "PLANNED (Baseline-Adopt)"
        if tfile and "-plan-" in tfile.name:
            return "PLANNED (Backlog-Plan)"
        return "UNPLANNED (Quick-Task)"
    return f"PLANNED ({parent})"


def auto_capture_git_paths(root: Path) -> list[str]:
    """Capture modified/added/deleted paths and line deltas (+X/-Y) from Git in 0 LLM tokens."""
    deltas: dict[str, str] = {}
    numstat = subprocess.run(
        ["git", "-C", str(root), "diff", "--numstat", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if numstat.returncode == 0:
        for line in numstat.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) == 3:
                added, removed, path = parts[0].strip(), parts[1].strip(), parts[2].strip()
                if added.isdigit() and removed.isdigit():
                    deltas[path] = f"{path} (+{added}/-{removed})"
                else:
                    deltas[path] = path

    status = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-uall"],
        capture_output=True,
        text=True,
        check=False,
    )
    if status.returncode == 0:
        for line in status.stdout.splitlines():
            if len(line) < 4:
                continue
            code = line[:2].strip()
            raw_path = line[3:].strip()
            if " -> " in raw_path:
                raw_path = raw_path.split(" -> ", 1)[1].strip()
            if raw_path not in deltas:
                tag = "new" if code == "??" or "A" in code else ("del" if "D" in code else "mod")
                deltas[raw_path] = f"{raw_path} ({tag})"

    return sorted(deltas.values())[:25]


def ensure_process_log(memory_dir: Path) -> Path:
    log_path = memory_dir / "state" / "PROCESS_LOG.md"
    if not log_path.is_file():
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(
            "# Process & Modification Ledger (`PROCESS_LOG.md`)\n\n"
            "Append-only chronological ledger of every project modification step (both `PLANNED` Wave/Feature tasks and `UNPLANNED` WBS detours, Quick Tasks, hotfixes, and correction cycles), managed deterministically via `scripts/log-process.py`.\n\n"
            "> **Usage:** Hidden inside `.ase/project-memory/state/` during runtime. Open at project completion to study the end-to-end engineering process or extract repeatable automation patterns via `/ase-plugin` (`python3 .ase/scripts/log-process.py --summary`), or inspect during anomaly diagnosis (`Diagnostic Agent`).\n\n"
            "| Step ID | Timestamp | Task ID | Origin | Command | Pattern Tag | What Was Done | Where (Paths) | Verification |\n"
            "|---------|-----------|---------|--------|---------|-------------|---------------|---------------|--------------|\n",
            encoding="utf-8",
        )
    return log_path


def next_step_id(log_text: str) -> str:
    nums = [int(m) for m in re.findall(r"\bSTEP-(\d{4})\b", log_text)]
    nxt = (max(nums) + 1) if nums else 1
    return f"STEP-{nxt:04d}"


def append_process_step(
    root: Path,
    task_id: str,
    command: str,
    trigger: str,
    what: str,
    why: str,
    paths: list[str] | None = None,
    verify_cmd: str = "none",
    verify_result: str = "PASS",
    pattern_tag: str = "none",
    explicit_origin: str | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    memory_dir = resolve_memory_dir(root)
    log_path = ensure_process_log(memory_dir)

    clean_what = FIRST_PERSON_PLURAL_RE.sub("I", what).strip()
    clean_why = FIRST_PERSON_PLURAL_RE.sub("I", why).strip()
    clean_trigger = trigger.strip() or "Assigned task execution"

    origin = classify_task_origin(memory_dir, task_id, explicit_origin)
    resolved_paths = paths if paths else auto_capture_git_paths(root)
    where_str = ", ".join(f"`{p}`" for p in resolved_paths) if resolved_paths else "`working-tree`"

    existing = log_path.read_text(encoding="utf-8")
    step_id = next_step_id(existing)
    ts = now_stamp()
    norm_cmd = command if command.startswith("/") else f"/{command}"
    ver_str = f"`{verify_cmd}` -> `{verify_result}`" if verify_cmd and verify_cmd != "none" else f"`{verify_result}`"

    def _cell(val: str) -> str:
        return val.replace("|", "/").replace("\n", " ").strip()

    table_row = (
        f"| `{step_id}` | {ts} | `{_cell(task_id)}` | `{_cell(origin)}` | `{_cell(norm_cmd)}` | "
        f"`{_cell(pattern_tag)}` | {_cell(clean_what)} | {_cell(where_str)} | {_cell(ver_str)} |\n"
    )
    detail_block = (
        f"\n### {step_id} — {ts} | `{task_id}` (`{origin}`) | `{norm_cmd}`\n"
        f"- **Trigger:** {clean_trigger}\n"
        f"- **What Was Done:** {clean_what}\n"
        f"- **Why (Rationale & Driver):** {clean_why}\n"
        f"- **Where (Modified Paths):** {where_str}\n"
        f"- **Commands & Verification:** {ver_str}\n"
        f"- **Automation Pattern Tag:** `{pattern_tag}`\n"
    )

    lines = existing.splitlines(keepends=True)
    insert_idx = len(lines)
    for idx, ln in enumerate(lines):
        if ln.startswith("### STEP-"):
            insert_idx = idx
            break

    before_table = "".join(lines[:insert_idx]).rstrip("\n") + "\n"
    after_details = "".join(lines[insert_idx:])
    new_text = before_table + table_row + after_details.rstrip("\n") + "\n" + detail_block
    log_path.write_text(new_text, encoding="utf-8")

    return {
        "step_id": step_id,
        "timestamp": ts,
        "task_id": task_id,
        "origin": origin,
        "command": norm_cmd,
        "pattern_tag": pattern_tag,
        "what": clean_what,
        "why": clean_why,
        "paths": resolved_paths,
        "verification": ver_str,
        "log_path": str(log_path),
    }


def summarize_process_log(root: Path, filter_tag: str | None = None) -> dict[str, Any]:
    root = root.resolve()
    memory_dir = resolve_memory_dir(root)
    log_path = memory_dir / "state" / "PROCESS_LOG.md"
    if not log_path.is_file():
        return {
            "total_steps": 0,
            "planned_count": 0,
            "unplanned_count": 0,
            "patterns": {},
            "steps": [],
        }

    steps: list[dict[str, str]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("| `STEP-"):
            continue
        parts = [c.strip().strip("`") for c in s.split("|")[1:-1]]
        if len(parts) >= 9:
            item = {
                "step_id": parts[0],
                "timestamp": parts[1],
                "task_id": parts[2],
                "origin": parts[3],
                "command": parts[4],
                "pattern_tag": parts[5],
                "what": parts[6],
                "where": parts[7],
                "verification": parts[8],
            }
            if filter_tag and item["pattern_tag"] != filter_tag:
                continue
            steps.append(item)

    planned = sum(1 for st in steps if st["origin"].startswith("PLANNED"))
    unplanned = sum(1 for st in steps if st["origin"].startswith("UNPLANNED"))
    patterns: dict[str, list[dict[str, str]]] = {}
    for st in steps:
        tag = st["pattern_tag"]
        if tag and tag != "none":
            patterns.setdefault(tag, []).append(st)

    return {
        "total_steps": len(steps),
        "planned_count": planned,
        "unplanned_count": unplanned,
        "patterns": {k: len(v) for k, v in patterns.items()},
        "automation_candidates": {
            k: [x["what"] for x in v] for k, v in patterns.items() if len(v) >= 1
        },
        "steps": steps,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project root directory.")
    parser.add_argument("--summary", action="store_true", help="Summarize logged steps and automation pattern tags.")
    parser.add_argument("--task", default="none", help="Task ID (e.g. T-0008, T-0008.1).")
    parser.add_argument("--command", default="/ase-task", help="Lifecycle command (/ase-task, /ase-plan, /ase-memo, etc.).")
    parser.add_argument("--origin", default=None, help="Optional explicit origin override (PLANNED or UNPLANNED).")
    parser.add_argument("--trigger", default="", help="What triggered this step.")
    parser.add_argument("--what", default="", help="What modification was performed (in 'I' voice).")
    parser.add_argument("--why", default="", help="Engineering rationale and driver/HAG.")
    parser.add_argument("--paths", default="", help="Optional comma-separated paths (auto-captured from Git if omitted).")
    parser.add_argument("--verify-cmd", default="none", help="Verification command run.")
    parser.add_argument("--verify-result", default="PASS", help="Verification result (PASS, FAIL, NOT RUN).")
    parser.add_argument("--pattern-tag", default="none", help="Reusable pattern tag for /ase-plugin extraction.")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    if args.summary:
        tag_filter = args.pattern_tag if args.pattern_tag != "none" else None
        res = summarize_process_log(args.root, filter_tag=tag_filter)
        print(json.dumps(res, indent=2))
        return 0

    if not args.what or not args.why:
        sys.exit("error: logging a process step requires --what and --why")

    explicit_paths = [p.strip() for p in args.paths.split(",") if p.strip()] if args.paths else None
    res = append_process_step(
        root=args.root,
        task_id=args.task,
        command=args.command,
        trigger=args.trigger,
        what=args.what,
        why=args.why,
        paths=explicit_paths,
        verify_cmd=args.verify_cmd,
        verify_result=args.verify_result,
        pattern_tag=args.pattern_tag,
        explicit_origin=args.origin,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"PASS: recorded {res['step_id']} ({res['origin']}) in {res['log_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
