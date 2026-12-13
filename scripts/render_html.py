#!/usr/bin/env python3
"""Render standalone single-file offline primer.html from validated primer.ir.json."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import esc, read_json, render_dot_to_svg


def _fallback_diagram_svg(diagram: dict[str, Any]) -> str:
    """Build crisp inline SVG when Graphviz dot is absent or only annotations exist."""
    nodes = diagram.get("node_annotations") or []
    width = max(680, len(nodes) * 180 + 40)
    height = 170
    parts = [
        f'<svg class="primer-svg" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#0f766e"/></marker></defs>',
    ]
    for idx, na in enumerate(nodes):
        x = 24 + idx * 180
        y = 32
        note = na.get("inline_note", "")[:46]
        parts.append(
            f'<rect x="{x}" y="{y}" width="152" height="96" rx="8" fill="#f2efe9" stroke="#0f766e" stroke-width="2"/>'
        )
        parts.append(
            f'<text x="{x + 10}" y="{y + 24}" font-family="system-ui,sans-serif" font-size="13" font-weight="700" fill="#1a1917">{esc(na["node"][:22])}</text>'
        )
        parts.append(
            f'<text x="{x + 10}" y="{y + 48}" font-family="system-ui,sans-serif" font-size="10.5" fill="#5c5852">{esc(note[:24])}</text>'
        )
        if len(note) > 24:
            parts.append(
                f'<text x="{x + 10}" y="{y + 64}" font-family="system-ui,sans-serif" font-size="10.5" fill="#5c5852">{esc(note[24:])}</text>'
            )
        if idx < len(nodes) - 1:
            parts.append(
                f'<line x1="{x + 152}" y1="{y + 48}" x2="{x + 178}" y2="{y + 48}" stroke="#0f766e" stroke-width="2" marker-end="url(#arrow)"/>'
            )
    parts.append("</svg>")
    return "".join(parts)


def enrich_diagrams(ir: dict[str, Any]) -> dict[str, Any]:
    """Compile dot_source into inline SVG where missing and build safe fallback SVG."""
    enriched = copy.deepcopy(ir)
    for d in enriched.get("diagrams") or []:
        if not d.get("svg_markup"):
            svg = render_dot_to_svg(d.get("dot_source", ""))
            d["svg_markup"] = svg if svg else _fallback_diagram_svg(d)
    return enriched


def render_html(ir: dict[str, Any], out_html: Path) -> Path:
    """Inject enriched IR JSON into primer-template.html safely."""
    template_path = SKILL_DIR / "assets" / "primer-template.html"
    template = template_path.read_text(encoding="utf-8")

    enriched = enrich_diagrams(ir)
    enriched["_runtime"] = {"has_podcast_mp3": (out_html.parent / "podcast.mp3").exists()}
    json_blob = json.dumps(enriched, ensure_ascii=False).replace("</", "<\\/")
    title = esc(enriched["meta"]["title"])

    html_out = template.replace("{{TITLE}}", title).replace("{{PRIMER_JSON}}", json_blob)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html_out, encoding="utf-8")
    return out_html


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render standalone offline primer.html.")
    parser.add_argument("ir_file", help="Path to primer.ir.json")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    args = parser.parse_args(argv)

    ir = read_json(Path(args.ir_file))
    out = render_html(ir, Path(args.out))
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
