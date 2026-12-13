#!/usr/bin/env python3
"""Render ultra-dense Atlas/Caveman PRIMER.md and hashcards flashcards.md (+ optional Anki .apkg)."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import read_json


def compile_brief_md(ir: dict[str, Any]) -> str:
    """Render concise high-density Atlas-style markdown brief from primer.ir.json."""
    meta = ir["meta"]
    ao = ir["advance_organizer"]
    p1 = ir["pass1_skeleton"]
    five = p1["five_cs"]
    adler = p1["adler_skeleton"]
    cft = ir["cft_landscape"]
    p2 = ir["pass2_evidence"]
    p3 = ir["pass3_rebuild"]

    lines: list[str] = [
        "---",
        f"id: {meta['id']}",
        f"mode: {meta['domain_mode']} | structure: {meta['domain_structure']} | level: {meta['target_expertise']}",
        f"source: {meta['source_root']}",
        "---",
        "",
        f"# {meta['title']}",
        "",
        f"**Thesis (Adler <=280c):** {adler['unitary_thesis']}",
        f"**Category:** {five['category']} ({adler['classification']}) | **Clarity:** {five['clarity_audit']['structure_score']}/5",
        "",
        "## 1. Advance Organizer & Critical Divergences",
        ao["expository_backbone"],
        "",
    ]

    if ao.get("familiar_anchor"):
        lines.append(f"**Anchor:** {ao['familiar_anchor']}")
        if ao.get("valid_mappings"):
            lines.append("| Familiar | Target |")
            lines.append("|---|---|")
            for m in ao["valid_mappings"][:6]:
                lines.append(f"| {m['familiar']} | {m['target']} |")
        if ao.get("critical_divergences"):
            lines.append("")
            lines.append("| False Assumption (Danger) | Actual Reality |")
            lines.append("|---|---|")
            for d in ao["critical_divergences"][:6]:
                lines.append(f"| {d['familiar_assumption']} | {d['target_reality']} |")
        lines.append("")

    lines.extend(["## 2. Architecture Skeleton & Reading Order"])
    for part in adler["part_tree"]:
        lines.append(f"- **{part['part']}** — {part['role_in_whole']}")
        for ch in part.get("children") or []:
            lines.append(f"  - *{ch['subpart']}*: {ch['role_in_part']}")
    if meta.get("reading_order"):
        lines.append(f"- **Order:** {' -> '.join(meta['reading_order'])}")
    lines.append("")

    lines.extend(["## 3. Contrasting Cases (Structural Diffs)", "| Dimension | Case A | Case B | Causal Rule |", "|---|---|---|---|"])
    for cc in ir["contrasting_cases"]:
        ca = f"{cc['case_a']['label']}: {cc['case_a']['observed_outcome']}"
        cb = f"{cc['case_b']['label']}: {cc['case_b']['observed_outcome']}"
        lines.append(f"| {cc['target_dimension']} | {ca} | {cb} | {cc['synthesis_bridge']} |")
    lines.append("")

    lines.extend(["## 4. Top Misconceptions (Trap -> Mechanism)"])
    for pt in ir["pretests"]:
        correct = next((o for o in pt["options"] if o["is_correct"]), None)
        traps = [o for o in pt["options"] if not o["is_correct"]]
        trap_str = "; ".join(f"{t.get('diagnosed_misconception_id')}: {t['text']}" for t in traps[:2])
        if correct:
            lines.append(f"- **{pt['target_concept']}** — *Traps:* {trap_str}. **Truth:** {correct['text']}")
    lines.append("")

    lines.extend(["## 5. CFT Lenses & Failure Boundaries"])
    for lens in cft["orthogonal_lenses"]:
        lines.append(f"- **{lens['lens_name']}:** {lens['what_it_explains']} *(Breaks when: {lens['where_lens_breaks']})*")
    for loop in cft.get("dynamic_feedback_loops") or []:
        lines.append(f"- **Loop ({loop['polarity']}):** {' -> '.join(loop['cycle_nodes'])} *(Static flaw: {loop['failure_if_static']})*")
    lines.append("")

    lines.extend(["## 6. Evidence Audit & Term Boundaries", "| Term | Canonical | Confusable With | Boundary |", "|---|---|---|---|"])
    for t in p2["term_ledger"][:8]:
        lines.append(f"| {t['source_term']} | {t['canonical_concept']} | {t['confusable_with']} | {t['boundary_distinction']} |")
    lines.append("")
    for fa in p2["figure_claim_audit"][:6]:
        lines.append(f"- **Audit [{fa['verdict']}] {fa['artifact_id']}:** {fa['claim']} — {fa['checks']} (`{fa['receipt']}`)")
    lines.append("")

    lines.extend(["## 7. Rebuild Invariants, Break Tests & Open Gaps"])
    for inv in p3["invariants"][:5]:
        lines.append(f"- **Invariant:** {inv}")
    for abt in p3["assumption_break_tests"][:4]:
        lines.append(f"- **If `{abt['assumption']}` breaks:** {abt['failure_mode']}")
    for u in p2["solved_vs_open"].get("unsolved") or []:
        lines.append(f"- **OPEN GAP:** {u}")

    syn = p3.get("syntopical_matrix") or {}
    if syn.get("issues"):
        lines.append("")
        lines.append("## 8. Syntopical Conflicts")
        for iss in syn["issues"][:5]:
            lines.append(f"- **[{iss['conflict_type']}] {iss['neutral_question']}** — {iss['fault_line']}")

    return "\n".join(lines).strip() + "\n"


def compile_hashcards_md(ir: dict[str, Any]) -> str:
    """Render flashcards.md compatible with hashcards (Q:/A: and cloze format)."""
    meta = ir["meta"]
    lines = [
        f"# Flashcards — {meta['title']}",
        "",
        f"<!-- Generated by primer ({meta['id']}). Compatible with eudoxia0/hashcards & FSRS drills. -->",
        "",
    ]
    for fc in ir["flashcards"]:
        ctype = fc["card_type"]
        lines.append(f"<!-- id:{fc['id']} type:{ctype} tag:{fc['principle_tag']} receipt:{fc['receipt']} -->")
        if ctype == "cloze" and "[" in fc["front"] and "]" in fc["front"]:
            lines.append(f"C: {fc['front']}")
            lines.append(f"A: {fc['back']} ({fc['principle_tag']} | {fc['receipt']})")
        else:
            lines.append(f"Q: {fc['front']}")
            lines.append(f"A: {fc['back']} [{fc['principle_tag']} | {fc['receipt']}]")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def export_anki_apkg(ir: dict[str, Any], out_apkg: Path) -> None:
    """Export flashcards to Anki .apkg using local genanki or ephemeral uv run."""
    meta = ir["meta"]
    deck_id = int(hashlib.sha256(meta["id"].encode("utf-8")).hexdigest()[:8], 16)
    model_id = deck_id ^ 0x5A5A5A5A
    cards_payload = [
        {
            "front": fc["front"],
            "back": f"{fc['back']}<br><small><b>Principle:</b> {fc['principle_tag']} | <code>{fc['receipt']}</code></small>",
            "tags": [meta["id"].replace("-", "_"), fc["card_type"]],
        }
        for fc in ir["flashcards"]
    ]

    inline_py = """
import json, sys
import genanki
payload = json.loads(sys.stdin.read())
model = genanki.Model(
    payload["model_id"],
    "Primer Atomic Model",
    fields=[{"name": "Front"}, {"name": "Back"}],
    templates=[{
        "name": "Card 1",
        "qfmt": "{{Front}}",
        "afmt": "{{FrontSide}}<hr id=answer>{{Back}}",
    }],
)
deck = genanki.Deck(payload["deck_id"], payload["title"])
for c in payload["cards"]:
    deck.add_note(genanki.Note(model=model, fields=[c["front"], c["back"]], tags=c["tags"]))
genanki.Package(deck).write_to_file(payload["out"])
"""
    import json
    payload = json.dumps(
        {
            "deck_id": deck_id,
            "model_id": model_id,
            "title": f"Primer::{meta['title']}",
            "cards": cards_payload,
            "out": str(out_apkg.resolve()),
        }
    )

    # Try current python first, then uv run --with genanki
    try:
        import genanki  # type: ignore  # noqa: F401
        cmd = [sys.executable, "-c", inline_py]
    except ImportError:
        cmd = ["uv", "run", "--with", "genanki", "python", "-c", inline_py]

    out_apkg.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(cmd, input=payload, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Anki export failed: {proc.stderr.strip()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render PRIMER.md and flashcards.md from primer.ir.json.")
    parser.add_argument("ir_file", help="Path to validated primer.ir.json")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--anki", action="store_true", help="Also export deck.apkg via genanki/uv")
    args = parser.parse_args(argv)

    ir = read_json(Path(args.ir_file))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    brief_path = out_dir / "PRIMER.md"
    cards_path = out_dir / "flashcards.md"
    brief_path.write_text(compile_brief_md(ir), encoding="utf-8")
    cards_path.write_text(compile_hashcards_md(ir), encoding="utf-8")
    print(f"Wrote {brief_path} and {cards_path}")

    if args.anki:
        apkg_path = out_dir / "deck.apkg"
        export_anki_apkg(ir, apkg_path)
        print(f"Wrote {apkg_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
