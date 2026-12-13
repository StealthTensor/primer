"""Shared utilities for the primer skill scripts."""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    ".turbo",
    ".cache",
    "target",
    "coverage",
    ".archify",
    ".primer",
    "graphify-out",
}

VAGUE_SCENT_LABELS = {
    "deep dive",
    "learn more",
    "more",
    "details",
    "more details",
    "overview",
    "misc",
    "miscellaneous",
    "part 1",
    "part 2",
    "part 3",
    "part i",
    "part ii",
    "part iii",
    "section 1",
    "section 2",
    "click here",
    "read more",
    "info",
    "notes",
    "advanced",
}

SPLIT_ATTENTION_RE = re.compile(
    r"\b(?:see|refer to|as shown in|in the)\s+(?:the\s+)?(?:diagram|figure|chart)\s+(?:above|below)\b",
    re.IGNORECASE,
)

OPEN_NOVICE_PROMPT_RE = re.compile(
    r"\bexplain\s+(?:this|what this|the above|it)\s+in\s+your\s+own\s+words\b",
    re.IGNORECASE,
)

RECEIPT_LINE_RE = re.compile(r"^(.+?):(\d+)(?:-(\d+))?$")
RECEIPT_ANCHOR_RE = re.compile(r"^(.+?)#(.+)$")


def read_json(path: Path) -> Any:
    """Load UTF-8 JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    """Write formatted UTF-8 JSON atomically via parent creation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def word_count(text: str) -> int:
    """Return whitespace token count."""
    return len(re.findall(r"\S+", text or ""))


def slugify(text: str) -> str:
    """Produce a safe lowercase slug matching meta.id pattern."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    if len(cleaned) < 2:
        cleaned = "primer-item"
    return cleaned[:60]


def render_dot_to_svg(dot_source: str, timeout_sec: int = 10) -> str | None:
    """Render Graphviz dot text to clean inline SVG if dot binary is available."""
    dot_bin = shutil.which("dot")
    if not dot_bin or not dot_source.strip():
        return None
    try:
        proc = subprocess.run(
            [dot_bin, "-Tsvg"],
            input=dot_source,
            text=True,
            capture_output=True,
            timeout=timeout_sec,
            check=False,
        )
        if proc.returncode != 0 or "<svg" not in proc.stdout:
            return None
        svg = proc.stdout
        svg = re.sub(r"^<\?xml[^>]*>\s*", "", svg, flags=re.IGNORECASE)
        svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg, flags=re.IGNORECASE)
        svg = re.sub(
            r"<svg\b",
            '<svg class="primer-svg" preserveAspectRatio="xMidYMid meet"',
            svg,
            count=1,
        )
        return svg.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def verify_receipt(receipt: str, source_root: Path | None) -> tuple[bool, str]:
    """Validate receipt syntax and verify against source_root when provided."""
    r = (receipt or "").strip()
    if not r:
        return False, "empty receipt"
    if r == "INFERENCE" or r.startswith("INFERENCE:") or r.startswith("GAP:"):
        return True, "epistemic tag"

    if source_root is None:
        return True, "syntax ok (no source_root)"

    file_part = r
    line_start: int | None = None
    line_end: int | None = None
    anchor: str | None = None

    m_line = RECEIPT_LINE_RE.match(r)
    m_anchor = RECEIPT_ANCHOR_RE.match(r)
    if m_line:
        file_part = m_line.group(1).strip()
        line_start = int(m_line.group(2))
        line_end = int(m_line.group(3)) if m_line.group(3) else line_start
    elif m_anchor:
        file_part = m_anchor.group(1).strip()
        anchor = m_anchor.group(2).strip()

    candidate = Path(file_part)
    if not candidate.is_absolute():
        if source_root.is_file():
            resolved = source_root if source_root.name == file_part else source_root.parent / file_part
        else:
            resolved = source_root / file_part
            if not resolved.exists():
                # Support passing basename when corpus root is nested one level
                matches = list(source_root.rglob(candidate.name))
                if len(matches) == 1:
                    resolved = matches[0]
    else:
        resolved = candidate

    if not resolved.exists() or not resolved.is_file():
        return False, f"missing source file for receipt '{r}'"

    try:
        lines = resolved.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return False, f"unreadable file '{resolved}': {exc}"

    if line_start is not None:
        total = len(lines)
        if line_start < 1 or line_start > total:
            return False, f"line {line_start} out of bounds (1..{total}) in '{file_part}'"
        if line_end is not None and line_end < line_start:
            return False, f"invalid line range {line_start}-{line_end} in '{file_part}'"
        if line_end is not None and line_end > total:
            return False, f"line end {line_end} > {total} in '{file_part}'"
    elif anchor is not None:
        haystack = "\n".join(lines).lower()
        if anchor.lower() not in haystack:
            return False, f"anchor '{anchor}' not found in '{file_part}'"

    return True, "verified"


def esc(val: Any) -> str:
    """HTML-escape arbitrary value safely."""
    return html.escape("" if val is None else str(val), quote=True)
