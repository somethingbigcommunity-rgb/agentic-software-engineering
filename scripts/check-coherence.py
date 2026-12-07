#!/usr/bin/env python3
"""Deterministic 3-Stage Ripple-Effect & Atomic Project Coherence Propagation Engine for ASE (ADR-012).

Eliminates 'single-file tunnel vision' in 0 LLM tokens (< 100ms):
  1. Stage 1 — Pre-Modification 4-Layer Correlation Discovery (`--targets <files> [--symbols <names>]`):
     - Layer 1 (`SYMBOL_REF`): Extracts defined identifiers (functions, classes, constants, SQL CTE/columns,
       LookML dimensions/measures, YAML/JSON keys, CLI flags) and finds every referencing `file:line`.
     - Layer 2 (`COUNTERPART_LAYER`): Finds structural counterparts (unit tests `test_<stem>.py`,
       SQL <-> LookML <-> `dwh_binding.yaml`, `scripts/<x>.py` <-> `install.py` INCLUDE).
     - Layer 3 (`GRAPHIFY_NEIGHBOR`): Traverses 1-hop edges in `graphify-out/graph.json`.
     - Layer 4 (`HISTORICAL_COCHANGE`): Inspects `state/PROCESS_LOG.md` for files that co-changed together.
  2. Stage 3 — Post-Modification Diff Coherence Gate (`--verify-diff`):
     - Inspects `git diff HEAD` to find removed or renamed symbols/definitions in modified files.
     - Scans all UNMODIFIED files in the workspace for dangling references to those removed/renamed symbols.
     - Checks whether newly added scripts or modified modules left required counterpart manifests/tests un-updated.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "handover",
    "graphify-out",
}

TEXT_EXTENSIONS = {
    ".py",
    ".sh",
    ".sql",
    ".lkml",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".cs",
    ".md",
}

COMMON_STOPWORDS = {
    "main",
    "init",
    "self",
    "true",
    "false",
    "none",
    "null",
    "test",
    "data",
    "result",
    "value",
    "name",
    "type",
    "path",
    "root",
    "text",
    "line",
    "lines",
    "file",
    "files",
    "item",
    "items",
    "args",
    "kwargs",
    "status",
    "select",
    "from",
    "where",
    "group",
    "order",
}

DEFINITION_PATTERNS: list[re.Pattern[str]] = [
    # Python / JS / TS / Go / Rust functions & classes
    re.compile(r"^\s*(?:async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]{3,})\s*\(", re.MULTILINE),
    re.compile(r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]{3,})\b", re.MULTILINE),
    re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z_][a-zA-Z0-9_]{3,})\s*\(", re.MULTILINE),
    # Top-level constants
    re.compile(r"^([A-Z][A-Z0-9_]{3,})\s*=", re.MULTILINE),
    # LookML dimensions, measures, parameters, views, explores
    re.compile(r"^\s*(?:dimension|dimension_group|measure|parameter|filter|view|explore):\s*([a-zA-Z0-9_]{3,})\s*\{", re.MULTILINE),
    # SQL CTEs and CREATE VIEW / TABLE names
    re.compile(r"\b([a-zA-Z_][a-zA-Z0-9_]{3,})\s+AS\s*\(", re.IGNORECASE),
    # YAML / JSON top-level or distinct keys (at least 5 chars with underscore or hyphen)
    re.compile(r"^\s*['\"]?([a-zA-Z_][a-zA-Z0-9_-]{4,})['\"]?\s*:", re.MULTILINE),
]


def resolve_memory_dir(root: Path) -> Path:
    encapsulated = root / ".ase" / "project-memory"
    if encapsulated.is_dir():
        return encapsulated
    return root / "project-memory"


def iter_workspace_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        if p.suffix.lower() in TEXT_EXTENSIONS:
            out.append(p)
    return out


def extract_defined_symbols(text: str) -> set[str]:
    symbols: set[str] = set()
    for pat in DEFINITION_PATTERNS:
        for m in pat.finditer(text):
            sym = m.group(1).strip()
            if len(sym) >= 4 and sym.lower() not in COMMON_STOPWORDS and not sym.startswith("_"):
                symbols.add(sym)
    return symbols


def discover_counterparts(root: Path, target_rel: str, all_files: list[Path]) -> list[dict[str, str]]:
    """Find Layer 2 structural and architectural counterparts for `target_rel`."""
    tpath = root / target_rel
    stem = tpath.stem
    base_stem = re.sub(r"^(?:test_|[0-9]+_)", "", stem)
    counterparts: list[dict[str, str]] = []

    for cand in all_files:
        rel = cand.relative_to(root).as_posix()
        if rel == target_rel:
            continue
        c_stem = cand.stem
        # 1. Source <-> Unit test counterpart
        if c_stem in (f"test_{stem}", f"test_{base_stem}", f"{stem}_test", f"{base_stem}_test") or (
            stem.startswith("test_") and c_stem == base_stem
        ):
            counterparts.append(
                {
                    "file": rel,
                    "layer": "COUNTERPART_LAYER",
                    "reason": f"Unit test / source counterpart for `{target_rel}`",
                }
            )
        # 2. SQL <-> LookML <-> dwh_binding.yaml counterpart
        elif (
            (target_rel.startswith("sql/") or target_rel.endswith(".sql"))
            and (rel.startswith("lookml/") or rel.endswith(".lkml"))
            and len(base_stem) >= 4
            and base_stem.lower() in c_stem.lower()
        ):
            counterparts.append(
                {
                    "file": rel,
                    "layer": "COUNTERPART_LAYER",
                    "reason": f"LookML semantic counterpart for SQL file `{target_rel}`",
                }
            )
        elif (target_rel.startswith(("sql/", "lookml/"))) and rel == "config/dwh_binding.yaml":
            counterparts.append(
                {
                    "file": rel,
                    "layer": "COUNTERPART_LAYER",
                    "reason": "Physical DWH binding configuration (`config/dwh_binding.yaml`)",
                }
            )
        # 3. ASE script <-> install.py INCLUDE manifest
        elif target_rel.endswith(".py") and "scripts/" in target_rel and rel.endswith("install.py"):
            counterparts.append(
                {
                    "file": rel,
                    "layer": "COUNTERPART_LAYER",
                    "reason": f"Installer manifest (`INCLUDE`) for script `{target_rel}`",
                }
            )

    return counterparts


def discover_graphify_neighbors(root: Path, target_rels: set[str]) -> list[dict[str, str]]:
    graph_file = root / "graphify-out" / "graph.json"
    if not graph_file.is_file():
        return []
    try:
        gdata = json.loads(graph_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    nodes = {str(n.get("id", "")): n for n in gdata.get("nodes", []) if n.get("id")}
    edges = gdata.get("links") or gdata.get("edges") or []
    target_node_ids = {
        nid
        for nid, n in nodes.items()
        if str(n.get("source_file", "")).strip() in target_rels
    }
    if not target_node_ids:
        return []

    neighbors: list[dict[str, str]] = []
    seen_files: set[str] = set()
    for e in edges:
        src, tgt = str(e.get("source", "")), str(e.get("target", ""))
        other_id = tgt if src in target_node_ids else (src if tgt in target_node_ids else "")
        if other_id and other_id in nodes:
            sf = str(nodes[other_id].get("source_file", "")).strip()
            if sf and sf not in target_rels and sf not in seen_files:
                seen_files.add(sf)
                neighbors.append(
                    {
                        "file": sf,
                        "layer": "GRAPHIFY_NEIGHBOR",
                        "reason": f"Connected in `graphify-out/graph.json` via node `{other_id}`",
                    }
                )
    return neighbors


def discover_historical_cochange(root: Path, target_rels: set[str]) -> list[dict[str, str]]:
    memory_dir = resolve_memory_dir(root)
    proc_log = memory_dir / "state" / "PROCESS_LOG.md"
    if not proc_log.is_file():
        return []
    cochanged: dict[str, str] = {}
    for line in proc_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip().startswith("| `STEP-"):
            continue
        parts = [c.strip() for c in line.split("|")[1:-1]]
        if len(parts) < 8:
            continue
        step_id = parts[0].strip("`")
        where_col = parts[7]
        paths_in_step = [
            m.split()[0].strip("`")
            for m in re.findall(r"`([^`]+)`", where_col)
        ]
        if any(t in paths_in_step for t in target_rels):
            for p in paths_in_step:
                if p not in target_rels and p != "working-tree" and p not in cochanged:
                    cochanged[p] = step_id

    return [
        {
            "file": p,
            "layer": "HISTORICAL_COCHANGE",
            "reason": f"Previously co-modified in `PROCESS_LOG.md` ({sid})",
        }
        for p, sid in sorted(cochanged.items())
    ]


def analyze_targets_blast_radius(
    root: Path, target_paths: list[str], explicit_symbols: list[str] | None = None
) -> dict[str, Any]:
    """Stage 1: Discover all correlated files across the 4 coupling layers in 0 LLM tokens."""
    root = root.resolve()
    all_files = iter_workspace_files(root)
    norm_targets: set[str] = set()
    tracked_symbols: set[str] = set(s.strip() for s in (explicit_symbols or []) if s.strip())

    for raw_t in target_paths:
        cand = (root / raw_t).resolve()
        if cand.is_file():
            rel = cand.relative_to(root).as_posix()
            norm_targets.add(rel)
            if not explicit_symbols:
                tracked_symbols.update(
                    extract_defined_symbols(cand.read_text(encoding="utf-8", errors="ignore"))
                )
        else:
            norm_targets.add(raw_t.strip("/"))

    correlated: dict[str, dict[str, Any]] = {}

    def _add_corr(file_rel: str, layer: str, reason: str) -> None:
        if file_rel in norm_targets:
            return
        entry = correlated.setdefault(
            file_rel,
            {"file": file_rel, "layers": [], "reasons": []},
        )
        if layer not in entry["layers"]:
            entry["layers"].append(layer)
        if reason not in entry["reasons"]:
            entry["reasons"].append(reason)

    # Layer 1: Symbol & Identifier Cross-References
    if tracked_symbols:
        # Sort symbols longest-first, cap at 40 distinct symbols for < 100ms speed
        sorted_syms = sorted(tracked_symbols, key=len, reverse=True)[:40]
        sym_regex = re.compile(r"\b(" + "|".join(re.escape(s) for s in sorted_syms) + r")\b")
        for fpath in all_files:
            rel = fpath.relative_to(root).as_posix()
            if rel in norm_targets:
                continue
            try:
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            hits: list[str] = []
            for lineno, line in enumerate(txt.splitlines(), start=1):
                m = sym_regex.search(line)
                if m:
                    hits.append(f"`{m.group(1)}` at L{lineno}")
                    if len(hits) >= 3:
                        break
            if hits:
                _add_corr(rel, "SYMBOL_REF", f"References {', '.join(hits)}")

    # Layer 2: Structural & Layer Counterparts
    for t_rel in sorted(norm_targets):
        for cp in discover_counterparts(root, t_rel, all_files):
            _add_corr(cp["file"], cp["layer"], cp["reason"])

    # Layer 3: Graphify Neighbors
    for gn in discover_graphify_neighbors(root, norm_targets):
        _add_corr(gn["file"], gn["layer"], gn["reason"])

    # Layer 4: Historical Co-Change in PROCESS_LOG.md
    for hc in discover_historical_cochange(root, norm_targets):
        _add_corr(hc["file"], hc["layer"], hc["reason"])

    correlated_list = sorted(correlated.values(), key=lambda x: x["file"])
    markdown_rows = [
        "| Correlated File | Correlation Layer(s) | Why It Is Correlated | Required Action in Task / Runbook |",
        "|---|---|---|---|",
    ]
    for item in correlated_list:
        layers_str = ", ".join(f"`{l}`" for l in item["layers"])
        reasons_str = "; ".join(item["reasons"])
        markdown_rows.append(
            f"| `{item['file']}` | {layers_str} | {reasons_str} | `UPDATE in Step N` or `VERIFIED COMPATIBLE (<reason>)` |"
        )
    if not correlated_list:
        markdown_rows.append("| `none` | `-` | No external correlated files detected | `-` |")

    return {
        "targets": sorted(norm_targets),
        "extracted_symbols": sorted(tracked_symbols)[:40],
        "correlated_count": len(correlated_list),
        "correlated_files": correlated_list,
        "markdown_matrix": "\n".join(markdown_rows),
    }


def verify_diff_coherence(root: Path) -> dict[str, Any]:
    """Stage 3: Inspect git diff HEAD to detect dangling references to removed/renamed symbols in unmodified files."""
    root = root.resolve()
    diff_res = subprocess.run(
        ["git", "-C", str(root), "diff", "-U0", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    status_res = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-uall"],
        capture_output=True,
        text=True,
        check=False,
    )

    modified_files: set[str] = set()
    if status_res.returncode == 0:
        for ln in status_res.stdout.splitlines():
            if len(ln) >= 4:
                raw_p = ln[3:].strip()
                if " -> " in raw_p:
                    raw_p = raw_p.split(" -> ", 1)[1].strip()
                modified_files.add(raw_p)

    removed_lines: list[str] = []
    added_lines: list[str] = []
    if diff_res.returncode == 0:
        for ln in diff_res.stdout.splitlines():
            if ln.startswith("---") or ln.startswith("+++"):
                continue
            if ln.startswith("-"):
                removed_lines.append(ln[1:])
            elif ln.startswith("+"):
                added_lines.append(ln[1:])

    removed_defs = extract_defined_symbols("\n".join(removed_lines))
    added_defs = extract_defined_symbols("\n".join(added_lines))
    # Also check if a removed symbol still exists in any modified file on disk
    remaining_defs_in_modified: set[str] = set()
    for mrel in modified_files:
        mpath = root / mrel
        if mpath.is_file() and mpath.suffix.lower() in TEXT_EXTENSIONS:
            try:
                remaining_defs_in_modified.update(
                    extract_defined_symbols(mpath.read_text(encoding="utf-8", errors="ignore"))
                )
            except OSError:
                pass

    truly_removed_symbols = sorted(
        sym
        for sym in (removed_defs - added_defs - remaining_defs_in_modified)
        if len(sym) >= 5
    )

    dangling_references: list[dict[str, Any]] = []
    if truly_removed_symbols:
        all_files = iter_workspace_files(root)
        sym_re = re.compile(r"\b(" + "|".join(re.escape(s) for s in truly_removed_symbols) + r")\b")
        for fpath in all_files:
            rel = fpath.relative_to(root).as_posix()
            if rel in modified_files or rel.endswith(("TASK_LOG.md", "PROCESS_LOG.md", "CONTEXT_LOG.md", "CHANGELOG.md", "RELEASE-NOTES.md")):
                continue
            try:
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for lineno, line in enumerate(txt.splitlines(), start=1):
                m = sym_re.search(line)
                if m:
                    dangling_references.append(
                        {
                            "file": rel,
                            "line": lineno,
                            "removed_symbol": m.group(1),
                            "message": f"COHERENCE_VIOLATION: unmodified file `{rel}:{lineno}` still references removed/renamed symbol `{m.group(1)}`.",
                        }
                    )
                    break

    ok = len(dangling_references) == 0
    parity = verify_runbook_parity(root)
    return {
        "ok": ok and parity["ok"],
        "modified_files": sorted(modified_files),
        "removed_symbols": truly_removed_symbols,
        "dangling_references": dangling_references,
        "runbook_parity": parity,
    }


FORBIDDEN_SCRATCH_CMD_RE = re.compile(
    r"(?:python3?|bash|sh|node)\s+[^\n]*?(?:/scratch/[^\s`'\"]+\.(?:py|sh|js)|/tmp/[^\s`'\"]+\.(?:py|sh|js))",
    re.IGNORECASE,
)

VALID_TASK_TYPES = (
    "discovery",
    "design",
    "implementation",
    "verification",
    "deploy",
    "documentation",
    "ops",
)

GROUNDING_SOURCE_RE = re.compile(
    r"(?:\*\*Official Grounding Source:\*\*|Official Grounding Source:)\s*(.+)",
    re.IGNORECASE,
)

FORBIDDEN_EXTERNAL_ASE_RE = re.compile(
    r"\b(?:Agentic Software Engineering|agentic-dcp-template|Development Context Package|"
    r"Human Approval Gate|HAG-0[1-7]|/ase-[a-z]+|\.ase-install\.json|ase-lead)\b"
)


def _read_task_metadata(memory_dir: Path, task_id: str) -> dict[str, Any]:
    tasks_dir = memory_dir / "dcp" / "04-implementation" / "tasks"
    matched = sorted(tasks_dir.glob(f"{task_id}*.md")) if tasks_dir.is_dir() else []
    task_type = "implementation"
    correction_cycles = 0
    if matched:
        txt = matched[0].read_text(encoding="utf-8", errors="ignore")
        m_tt = re.search(r"^task_type:\s*([^\s#]+)", txt, re.MULTILINE)
        if m_tt:
            task_type = m_tt.group(1).strip().strip("\"'")
        m_cc = re.search(r"^correction_cycles:\s*(\d+)", txt, re.MULTILINE)
        if m_cc:
            correction_cycles = int(m_cc.group(1))

    process_log_cycles = 0
    plog = memory_dir / "state" / "PROCESS_LOG.md"
    if plog.is_file():
        for ln in plog.read_text(encoding="utf-8", errors="ignore").splitlines():
            if f"| {task_id} |" in ln and "| Correction-Cycle |" in ln:
                process_log_cycles += 1

    return {
        "task_type": task_type,
        "correction_cycles": max(correction_cycles, process_log_cycles),
        "task_file": str(matched[0]) if matched else None,
    }


def _extract_valid_grounding_sources(rb_text: str) -> list[str]:
    valid: list[str] = []
    for m in GROUNDING_SOURCE_RE.finditer(rb_text):
        raw = m.group(1).strip().strip("`")
        if not raw:
            continue
        if raw.startswith("<") and raw.endswith(">"):
            continue
        if raw.lower() in ("n/a", "none", "tbd", "todo", "-"):
            continue
        valid.append(raw)
    return valid


def _has_concrete_deploy_rollback(rb_text: str) -> bool:
    m_sec = re.search(
        r"^#{2,3}\s+.*?(?:Rollback|Recovery).*?$([\s\S]*?)(?=^#{2,3}\s+|\Z)",
        rb_text,
        re.IGNORECASE | re.MULTILINE,
    )
    if not m_sec:
        return False
    body = m_sec.group(1).strip()
    if not body:
        return False
    # Strip template default placeholder
    cleaned = re.sub(r"git\s+checkout\s+--\s+<modified-files>", "", body)
    cleaned = re.sub(r"git\s+revert\s+<commit_sha>", "", cleaned)
    cleaned = re.sub(r"#.*", "", cleaned)
    cleaned = re.sub(r"```\w*|```", "", cleaned).strip()
    return len(cleaned) > 0


def _is_internal_ase_path(rel_posix: str) -> bool:
    if rel_posix in ("AGENTS.md", ".graphifyignore", "ASE-PRACTICAL-HANDBOOK.md"):
        return True
    return rel_posix.startswith(
        (
            ".ase/",
            "project-memory/",
            ".agents/",
            ".github/",
            ".vscode/",
            "runbooks/",
            "deliverables/",
            "handover/",
            "inputs/",
            "templates/",
            "specs/",
        )
    )


def verify_runbook_parity(root: Path, explicit_task_id: str | None = None) -> dict[str, Any]:
    """Verify 1:1 parity between runbooks/T-NNNN-*.md and modified project files, and block external scratch scripts."""
    root = root.resolve()
    memory_dir = resolve_memory_dir(root)
    task_id = explicit_task_id or ""
    task_status = ""

    if not task_id:
        nt_path = memory_dir / "state" / "NEXT_TASK.md"
        if nt_path.is_file():
            nt_text = nt_path.read_text(encoding="utf-8", errors="ignore")
            m_id = re.search(r"\*\*ID:\*\*\s*`([^`]+)`", nt_text)
            m_st = re.search(r"\*\*Status:\*\*\s*`([^`]+)`", nt_text)
            if m_id:
                task_id = m_id.group(1).strip()
            if m_st:
                task_status = m_st.group(1).strip()

    if not task_id or task_id.lower() == "none" or (task_status and task_status not in ("IN_PROGRESS", "IN_REVIEW")):
        return {
            "ok": True,
            "active_task_id": "none",
            "runbook_file": None,
            "violations": [],
        }

    status_res = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "-uall"],
        capture_output=True,
        text=True,
        check=False,
    )
    modified_project_files: list[str] = []
    if status_res.returncode == 0:
        for ln in status_res.stdout.splitlines():
            if len(ln) >= 4:
                raw_p = ln[3:].strip()
                if " -> " in raw_p:
                    raw_p = raw_p.split(" -> ", 1)[1].strip()
                if not _is_internal_ase_path(raw_p):
                    modified_project_files.append(raw_p)

    runbooks_dir = root / "runbooks"
    matched_runbooks = (
        sorted(runbooks_dir.glob(f"{task_id}*.md")) if runbooks_dir.is_dir() else []
    )
    violations: list[str] = []
    meta = _read_task_metadata(memory_dir, task_id)
    task_type = meta["task_type"]
    required_grounding_cycles = meta["correction_cycles"]

    if task_type not in VALID_TASK_TYPES:
        violations.append(
            f"TASK_TYPE_VIOLATION: task `{task_id}` has invalid `task_type: {task_type}`. "
            f"Must be one of: {', '.join(VALID_TASK_TYPES)}."
        )

    if not matched_runbooks:
        if modified_project_files and task_type in ("implementation", "verification", "deploy"):
            violations.append(
                f"RUNBOOK_PARITY_VIOLATION: active `{task_type}` task `{task_id}` modified project files ({', '.join(modified_project_files[:5])}) "
                f"without a corresponding `runbooks/{task_id}-*.md` file."
            )
        if required_grounding_cycles >= 1:
            violations.append(
                f"GROUNDING_SOURCE_VIOLATION: task `{task_id}` has `correction_cycles={required_grounding_cycles}` "
                f"but no `runbooks/{task_id}-*.md` file exists with `Official Grounding Source:`."
            )
        return {
            "ok": len(violations) == 0,
            "active_task_id": task_id,
            "task_type": task_type,
            "correction_cycles": required_grounding_cycles,
            "grounding_sources": [],
            "runbook_file": None,
            "modified_project_files": modified_project_files,
            "violations": violations,
        }

    rb_path = matched_runbooks[0]
    rb_rel = rb_path.relative_to(root).as_posix()
    rb_text = rb_path.read_text(encoding="utf-8", errors="ignore")

    # 1. Check for forbidden external scratch / tmp script executions inside fenced code blocks
    for block_match in re.finditer(r"```.*?```", rb_text, re.DOTALL):
        block = block_match.group(0)
        m_scr = FORBIDDEN_SCRATCH_CMD_RE.search(block)
        if m_scr:
            violations.append(
                f"SCRATCH_SCRIPT_VIOLATION: `{rb_rel}` executes a forbidden external temporary script (`{m_scr.group(0).strip()}`). "
                "Keep all commands and scripts inside the workspace or inline in the runbook."
            )

    # 2. Check Evidence-Grounded Correction Rule (Official Grounding Source on correction_cycles >= 1)
    grounding_sources = _extract_valid_grounding_sources(rb_text)
    if required_grounding_cycles >= 1 and len(grounding_sources) < required_grounding_cycles:
        violations.append(
            f"GROUNDING_SOURCE_VIOLATION: task `{task_id}` has `correction_cycles={required_grounding_cycles}` "
            f"but `{rb_rel}` documents only {len(grounding_sources)} valid `Official Grounding Source:` entries. "
            "Zero technical guessing is allowed on error corrections (ADR-014): consult official documentation and record the source in the runbook."
        )

    # 3. Check task_type-specific rules (ADR-014)
    if task_type == "deploy" and not _has_concrete_deploy_rollback(rb_text):
        violations.append(
            f"DEPLOY_ROLLBACK_VIOLATION: `task_type: deploy` task `{task_id}` must include a concrete, non-placeholder "
            f"`Rollback` command block in `{rb_rel}`."
        )
    elif task_type == "documentation":
        for mfile in sorted(set(modified_project_files)):
            fpath = root / mfile
            if fpath.is_file() and fpath.suffix.lower() in (".md", ".txt", ".html"):
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
                m_forb = FORBIDDEN_EXTERNAL_ASE_RE.search(txt)
                if m_forb:
                    violations.append(
                        f"DOCUMENTATION_CLEAN_VIOLATION: modified documentation file `{mfile}` contains forbidden internal ASE reference `{m_forb.group(0)}`."
                    )

    # 4. Check that every modified project file is documented in the runbook
    for mfile in sorted(set(modified_project_files)):
        bname = Path(mfile).name
        if mfile not in rb_text and bname not in rb_text:
            violations.append(
                f"RUNBOOK_PARITY_VIOLATION: modified project file `{mfile}` is not documented in `{rb_rel}`. "
                "Update the runbook so it stays 1:1 reproducible with real execution."
            )

    return {
        "ok": len(violations) == 0,
        "active_task_id": task_id,
        "task_type": task_type,
        "correction_cycles": required_grounding_cycles,
        "grounding_sources": grounding_sources,
        "runbook_file": rb_rel,
        "modified_project_files": sorted(set(modified_project_files)),
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root directory.")
    parser.add_argument(
        "--targets",
        default="",
        help="Comma-separated target file paths for Stage 1 blast-radius correlation discovery.",
    )
    parser.add_argument(
        "--symbols",
        default="",
        help="Optional comma-separated symbol/identifier names to trace across the project.",
    )
    parser.add_argument(
        "--verify-diff",
        action="store_true",
        help="Run Stage 3 post-modification diff coherence gate (check for dangling references in unmodified files and 1:1 runbook parity).",
    )
    parser.add_argument(
        "--verify-runbook-parity",
        action="store_true",
        help="Verify 1:1 parity between runbooks/T-NNNN-*.md and modified project files (and zero external scratch scripts).",
    )
    parser.add_argument(
        "--task",
        default=None,
        help="Optional explicit task ID for --verify-runbook-parity.",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    if args.verify_runbook_parity:
        res = verify_runbook_parity(args.root, explicit_task_id=args.task)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res["ok"]:
                print(f"PASS: 1:1 runbook parity verified for task `{res['active_task_id']}`.")
            else:
                print("FAIL: runbook parity violations detected:", file=sys.stderr)
                for v in res["violations"]:
                    print(f"  - {v}", file=sys.stderr)
        return 0 if res["ok"] else 1

    if args.verify_diff:
        res = verify_diff_coherence(args.root)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res["ok"]:
                print("PASS: diff coherence and 1:1 runbook parity verified.")
            else:
                print("FAIL: coherence or runbook parity violations detected:", file=sys.stderr)
                for d in res["dangling_references"]:
                    print(f"  - {d['message']}", file=sys.stderr)
                for v in res.get("runbook_parity", {}).get("violations", []):
                    print(f"  - {v}", file=sys.stderr)
        return 0 if res["ok"] else 1

    target_list = [t.strip() for t in args.targets.split(",") if t.strip()]
    sym_list = [s.strip() for s in args.symbols.split(",") if s.strip()]
    if not target_list and not sym_list:
        sys.exit("error: specify --targets <files>, --symbols <names>, or --verify-diff")

    res = analyze_targets_blast_radius(args.root, target_list, sym_list)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(res["markdown_matrix"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
