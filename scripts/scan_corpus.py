#!/usr/bin/env python3
"""Deterministic corpus reconnaissance & reading-queue generator for primer."""

from __future__ import annotations

import argparse
import ast
import os
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import SKIP_DIRS, word_count, write_json

DOC_EXTS = {".md", ".mdx", ".txt", ".rst", ".org"}
CODE_EXTS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".rb",
    ".sh",
}
MANIFEST_NAMES = {
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "README.md",
    "AGENTS.md",
    "ARCHITECTURE.md",
    "SKILL.md",
    "INDEX.md",
}

TS_JS_EXPORT_RE = re.compile(
    r"^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function|class|interface|type|const|let)\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.MULTILINE,
)
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)")


def iter_files(root: Path) -> list[Path]:
    """Collect regular non-skipped text files deterministically."""
    if root.is_file():
        return [root]
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            p = Path(dirpath) / fname
            if p.suffix.lower() in DOC_EXTS | CODE_EXTS or fname in MANIFEST_NAMES:
                out.append(p)
    return out


def extract_markdown_info(text: str) -> dict[str, Any]:
    """Extract headings, Takeaway/Gaps slices, tables, and internal links."""
    lines = text.splitlines()
    headings: list[dict[str, Any]] = []
    takeaways: list[dict[str, Any]] = []
    gaps: list[str] = []
    links: list[str] = []

    current_h2 = ""
    mode: str | None = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal buf
        body = " ".join(s.strip() for s in buf if s.strip())
        if not body:
            buf = []
            return
        if mode == "takeaway":
            takeaways.append({"section": current_h2 or "Document", "text": body[:600]})
        elif mode == "gaps":
            gaps.append(f"{current_h2}: {body[:400]}" if current_h2 else body[:400])
        buf = []

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            flush()
            level = len(stripped) - len(stripped.lstrip("#"))
            title = stripped.lstrip("#").strip()
            if level <= 3:
                headings.append({"line": idx, "level": level, "title": title})
            if level == 2:
                current_h2 = title
            low = title.lower()
            if level == 3 and ("takeaway" in low or low == "summary" or "tl;dr" in low):
                mode = "takeaway"
            elif level == 3 and ("gap" in low or "open question" in low or "unknown" in low):
                mode = "gaps"
            else:
                mode = None
            continue
        if mode in {"takeaway", "gaps"}:
            buf.append(stripped)
        for m in MD_LINK_RE.finditer(line):
            target = m.group(1).strip()
            if target and not target.startswith(("http://", "https://", "mailto:")):
                links.append(Path(target).name)

    flush()
    table_rows = sum(1 for l in lines if l.strip().startswith("|") and "---" not in l)
    return {
        "headings": headings[:40],
        "takeaways": takeaways[:20],
        "gaps": gaps[:15],
        "table_rows": table_rows,
        "local_links": sorted(set(links)),
    }


def extract_code_info(path: Path, text: str) -> dict[str, Any]:
    """Extract symbols and imports from Python or JS/TS/other source files."""
    symbols: list[dict[str, Any]] = []
    imports: list[str] = []
    if path.suffix.lower() == ".py":
        try:
            tree = ast.parse(text)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    kind = "class" if isinstance(node, ast.ClassDef) else "func"
                    symbols.append({"kind": kind, "name": node.name, "line": node.lineno})
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module.split(".")[0])
        except SyntaxError:
            pass
    else:
        for m in TS_JS_EXPORT_RE.finditer(text):
            line_no = text[: m.start()].count("\n") + 1
            symbols.append({"kind": "symbol", "name": m.group(1), "line": line_no})
    return {"symbols": symbols[:35], "imports": sorted(set(imports))[:25]}


def build_scan_report(target: Path) -> dict[str, Any]:
    """Scan target directory/file and produce deterministic primer.scan.json."""
    root = target.resolve()
    base = root.parent if root.is_file() else root
    files = iter_files(root)

    file_records: list[dict[str, Any]] = []
    in_degree: dict[str, int] = {}
    doc_count = 0
    code_count = 0
    total_lines = 0
    total_words = 0

    for f in files:
        rel = str(f.relative_to(base))
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        n_lines = len(lines)
        n_words = word_count(text)
        total_lines += n_lines
        total_words += n_words
        ext = f.suffix.lower()
        is_doc = ext in DOC_EXTS
        if is_doc:
            doc_count += 1
        elif ext in CODE_EXTS:
            code_count += 1

        rec: dict[str, Any] = {
            "path": rel,
            "name": f.name,
            "kind": "doc" if is_doc else ("manifest" if f.name in MANIFEST_NAMES else "code"),
            "lines": n_lines,
            "words": n_words,
            "bytes": len(text.encode("utf-8")),
            "is_manifest": f.name in MANIFEST_NAMES,
        }
        if is_doc:
            md_info = extract_markdown_info(text)
            rec.update(md_info)
            for linked in md_info["local_links"]:
                in_degree[linked] = in_degree.get(linked, 0) + 1
        elif ext in CODE_EXTS:
            rec.update(extract_code_info(f, text))
        file_records.append(rec)

    for rec in file_records:
        hub_bonus = 30 if rec["is_manifest"] else 0
        hub_bonus += in_degree.get(rec["name"], 0) * 15
        if any(tok in rec["name"].lower() for tok in ("index", "overview", "arch", "main", "server", "cli", "app")):
            hub_bonus += 20
        if rec.get("takeaways"):
            hub_bonus += 10
        rec["priority_score"] = hub_bonus + min(rec["lines"], 1000) // 40

    doc_words = sum(r["words"] for r in file_records if r["kind"] == "doc")
    code_words = sum(r["words"] for r in file_records if r["kind"] != "doc")

    if doc_count > 0 and code_count == 0:
        domain_mode = "research"
    elif code_count > 0 and (doc_count >= 3 or (doc_count > 0 and doc_words > max(300, code_words * 2))):
        domain_mode = "mixed"
    elif code_count > 0:
        domain_mode = "codebase"
    else:
        domain_mode = "research"

    reading_queue = [
        {
            "path": r["path"],
            "kind": r["kind"],
            "lines": r["lines"],
            "priority_score": r["priority_score"],
            "why_first": (
                "manifest/hub"
                if r["is_manifest"] or in_degree.get(r["name"], 0) > 0
                else ("structured takeaways" if r.get("takeaways") else "core module")
            ),
        }
        for r in sorted(file_records, key=lambda x: (-x["priority_score"], x["path"]))
    ]

    existing_tools = {
        "has_graphify_out": (base / "graphify-out").exists(),
        "has_archify_out": (base / ".archify").exists(),
        "has_git": (base / ".git").exists(),
    }

    return {
        "source_root": str(root),
        "domain_mode": domain_mode,
        "stats": {
            "file_count": len(file_records),
            "doc_count": doc_count,
            "code_count": code_count,
            "total_lines": total_lines,
            "total_words": total_words,
            "estimated_raw_read_minutes": max(1, round(total_words / 220)),
        },
        "existing_tools": existing_tools,
        "reading_queue": reading_queue[:30],
        "files": file_records,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan repository or research folder for primer.")
    parser.add_argument("target", help="Directory or file to scan")
    parser.add_argument("--out", help="Output JSON path (default: stdout)")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.exists():
        print(f"error: target does not exist: {target}", file=sys.stderr)
        return 2

    report = build_scan_report(target)
    if args.out:
        write_json(Path(args.out), report)
        print(f"Scanned {report['stats']['file_count']} files ({report['stats']['total_lines']} lines, mode={report['domain_mode']}) -> {args.out}")
    else:
        import json
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
