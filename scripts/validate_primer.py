#!/usr/bin/env python3
"""Fail-closed 12-gate cognitive & grounding validator for primer.ir.json."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import (
    OPEN_NOVICE_PROMPT_RE,
    SPLIT_ATTENTION_RE,
    VAGUE_SCENT_LABELS,
    read_json,
    verify_receipt,
    word_count,
)


def _is_vague_label(label: str) -> bool:
    norm = re.sub(r"[^a-z0-9 ]+", "", (label or "").lower()).strip()
    return norm in VAGUE_SCENT_LABELS


def validate_ir(ir: dict[str, Any], source_root: Path | None = None) -> tuple[bool, list[dict[str, Any]]]:
    """Run all 12 cognitive & grounding gates. Returns (passed, gate_results)."""
    gates: list[dict[str, Any]] = []

    def record(gate_id: str, failures: list[str]) -> None:
        gates.append({"gate": gate_id, "passed": len(failures) == 0, "failures": failures})

    meta = ir.get("meta") or {}
    expertise = meta.get("target_expertise", "INTERMEDIATE")

    # Structural schema invariants (G00 integrated cleanly into G01/G02 + explicit check)
    schema_errs: list[str] = []
    if ir.get("schema_version") != "1.0":
        schema_errs.append("schema_version must be '1.0'")
    if not re.match(r"^[a-z0-9][a-z0-9_-]{1,63}$", str(meta.get("id", ""))):
        schema_errs.append("meta.id must match ^[a-z0-9][a-z0-9_-]{1,63}$")
    if meta.get("domain_mode") not in {"research", "codebase", "mixed"}:
        schema_errs.append("meta.domain_mode must be research|codebase|mixed")
    if meta.get("domain_structure") not in {"ILL_STRUCTURED", "WELL_STRUCTURED", "MIXED"}:
        schema_errs.append("meta.domain_structure must be ILL_STRUCTURED|WELL_STRUCTURED|MIXED")
    if expertise not in {"NOVICE", "INTERMEDIATE", "EXPERT"}:
        schema_errs.append("meta.target_expertise must be NOVICE|INTERMEDIATE|EXPERT")
    for req_key in (
        "stage0_calibration",
        "advance_organizer",
        "pass1_skeleton",
        "contrasting_cases",
        "pretests",
        "cft_landscape",
        "pass2_evidence",
        "subgoal_ladder",
        "pass3_rebuild",
        "flashcards",
        "podcast",
    ):
        if req_key not in ir:
            schema_errs.append(f"missing top-level required key '{req_key}'")

    # G01_ADVANCE_ORGANIZER
    f01: list[str] = list(schema_errs)
    ao = ir.get("advance_organizer") or {}
    if len((ao.get("expository_backbone") or "").strip()) < 20:
        f01.append("advance_organizer.expository_backbone must be >= 20 chars")
    if ao.get("mode") == "COMPARATIVE":
        if not (ao.get("familiar_anchor") or "").strip():
            f01.append("COMPARATIVE advance_organizer requires familiar_anchor")
        if not ao.get("critical_divergences"):
            f01.append("COMPARATIVE advance_organizer requires >= 1 critical_divergences entry")
    if not ao.get("reconciliation_hooks"):
        f01.append("advance_organizer.reconciliation_hooks must be non-empty")
    record("G01_ADVANCE_ORGANIZER", f01)

    # G02_SKELETON_BREVITY
    f02: list[str] = []
    p1 = ir.get("pass1_skeleton") or {}
    five_cs = p1.get("five_cs") or {}
    adler = p1.get("adler_skeleton") or {}
    for k in ("category", "context_lineage", "correctness_sanity", "contributions", "clarity_audit"):
        if not five_cs.get(k):
            f02.append(f"pass1_skeleton.five_cs.{k} missing or empty")
    thesis = (adler.get("unitary_thesis") or "").strip()
    if not thesis:
        f02.append("adler_skeleton.unitary_thesis missing")
    elif len(thesis) > 280:
        f02.append(f"adler_skeleton.unitary_thesis exceeds 280 chars ({len(thesis)})")
    part_tree = adler.get("part_tree") or []
    if len(part_tree) < 2:
        f02.append("adler_skeleton.part_tree requires >= 2 major functional parts")
    if not (p1.get("triage_gate") or {}).get("stop_after_pass1_if"):
        f02.append("pass1_skeleton.triage_gate.stop_after_pass1_if required")
    record("G02_SKELETON_BREVITY", f02)

    # G03_PRETEST_BEFORE_TELL
    f03: list[str] = []
    cases = ir.get("contrasting_cases") or []
    pretests = ir.get("pretests") or []
    if len(cases) < 2:
        f03.append(f"contrasting_cases requires >= 2 pairs (found {len(cases)})")
    if len(pretests) < 3:
        f03.append(f"pretests requires >= 3 questions (found {len(pretests)})")
    if not any(q.get("structural_scope") == "GLOBAL_INVARIANT" for q in pretests):
        f03.append("pretests must contain >= 1 GLOBAL_INVARIANT question (anti-narrowing guard)")
    record("G03_PRETEST_BEFORE_TELL", f03)

    # G04_DISTRACTOR_DIAGNOSIS
    f04: list[str] = []
    for q in pretests:
        qid = q.get("id", "?")
        opts = q.get("options") or []
        if len(opts) < 3:
            f04.append(f"pretest {qid} needs >= 3 options")
            continue
        correct_count = sum(1 for o in opts if o.get("is_correct") is True)
        if correct_count != 1:
            f04.append(f"pretest {qid} must have exactly 1 correct option (got {correct_count})")
        for o in opts:
            txt_low = (o.get("text") or "").lower()
            if "all of the above" in txt_low or "none of the above" in txt_low:
                f04.append(f"pretest {qid} option {o.get('id')} uses banned throwaway text")
            if not o.get("is_correct"):
                if not (o.get("diagnosed_misconception_id") or "").strip():
                    f04.append(f"pretest {qid} distractor {o.get('id')} missing diagnosed_misconception_id")
                if not (o.get("naive_intuition_logic") or "").strip():
                    f04.append(f"pretest {qid} distractor {o.get('id')} missing naive_intuition_logic")
    record("G04_DISTRACTOR_DIAGNOSIS", f04)

    # G05_CONFIDENCE_AND_REFUTATION
    f05: list[str] = []
    for q in pretests:
        qid = q.get("id", "?")
        if q.get("confidence_gate_required") is not True:
            f05.append(f"pretest {qid} must enforce confidence_gate_required: true")
        if not (q.get("where_target_appears_next") or "").strip():
            f05.append(f"pretest {qid} missing where_target_appears_next discoverability pointer")
        for o in q.get("options") or []:
            triad = o.get("refutation_triad") or {}
            for field in ("explicit_misconception", "refutation_cue", "scientific_mechanism"):
                if not (triad.get(field) or "").strip():
                    f05.append(f"pretest {qid} option {o.get('id')} missing refutation_triad.{field}")
    record("G05_CONFIDENCE_AND_REFUTATION", f05)

    # G06_ANTI_REDUCTIVE_CFT
    f06: list[str] = []
    cft = ir.get("cft_landscape") or {}
    lenses = cft.get("orthogonal_lenses") or []
    if len(lenses) < 2:
        f06.append("cft_landscape.orthogonal_lenses requires >= 2 lenses")
    for lens in lenses:
        if not (lens.get("where_lens_breaks") or "").strip():
            f06.append(f"lens '{lens.get('lens_name')}' missing where_lens_breaks")
    themes = {t.get("id"): 0 for t in (cft.get("themes") or []) if t.get("id")}
    if len(themes) < 3:
        f06.append(f"cft_landscape.themes requires >= 3 themes (found {len(themes)})")
    mini_cases = cft.get("mini_cases") or []
    if len(mini_cases) < 3:
        f06.append(f"cft_landscape.mini_cases requires >= 3 cases (found {len(mini_cases)})")
    for mc in mini_cases:
        tags = mc.get("tagged_theme_ids") or []
        valid_tags = [t for t in tags if t in themes]
        if len(valid_tags) < 2:
            f06.append(f"mini_case '{mc.get('id')}' must tag >= 2 valid themes")
        for t in valid_tags:
            themes[t] += 1
        if not (mc.get("theme_interactions") or "").strip():
            f06.append(f"mini_case '{mc.get('id')}' missing theme_interactions mutual constraint")
    for tid, count in themes.items():
        if count < 2:
            f06.append(f"theme '{tid}' appears in only {count} mini_cases (need >= 2)")
    for loop in cft.get("dynamic_feedback_loops") or []:
        if len(loop.get("cycle_nodes") or []) < 2:
            f06.append(f"feedback loop '{loop.get('loop_id')}' requires >= 2 cycle_nodes")
    record("G06_ANTI_REDUCTIVE_CFT", f06)

    # G07_SUBGOAL_AND_FADING
    f07: list[str] = []
    ladder = ir.get("subgoal_ladder") or {}
    subgoal_ids = {sg.get("id") for sg in (ladder.get("subgoals") or []) if sg.get("id")}
    if len(subgoal_ids) < 2:
        f07.append("subgoal_ladder.subgoals requires >= 2 functional subgoals")
    stages = ladder.get("stages") or []
    if len(stages) < 2:
        f07.append("subgoal_ladder.stages requires >= 2 stages")
    faded_seen = False
    for st in stages:
        for step in st.get("steps") or []:
            if step.get("subgoal_id") not in subgoal_ids:
                f07.append(f"stage {st.get('stage_num')} step uses unknown subgoal_id '{step.get('subgoal_id')}'")
            if step.get("faded"):
                faded_seen = True
                if not (step.get("anticipative_prompt") or "").strip():
                    f07.append(f"stage {st.get('stage_num')} faded step missing anticipative_prompt")
                if not (step.get("solution") or "").strip():
                    f07.append(f"stage {st.get('stage_num')} faded step missing solution")
    if expertise != "EXPERT" and not faded_seen:
        f07.append("non-EXPERT subgoal_ladder must include >= 1 faded step (faded: true)")
    record("G07_SUBGOAL_AND_FADING", f07)

    # G08_NOVICE_PROMPT_GUARD
    f08: list[str] = []
    if expertise == "NOVICE":
        for st in stages:
            for step in st.get("steps") or []:
                prompt = step.get("anticipative_prompt") or ""
                if OPEN_NOVICE_PROMPT_RE.search(prompt):
                    f08.append(f"NOVICE mode forbids open paraphrase prompt: '{prompt}'")
                if step.get("faded"):
                    if len(step.get("structured_choices") or []) < 2:
                        f08.append(f"NOVICE faded step in stage {st.get('stage_num')} needs >= 2 structured_choices")
                    if not (step.get("anchored_invariant") or "").strip():
                        f08.append(f"NOVICE faded step in stage {st.get('stage_num')} needs anchored_invariant")
    record("G08_NOVICE_PROMPT_GUARD", f08)

    # G09_DISCLOSURE_DEPTH
    f09: list[str] = []
    for part in part_tree:
        for child in part.get("children") or []:
            if isinstance(child, dict) and child.get("children"):
                f09.append(f"part_tree exceeds 2-level cap under '{part.get('part')}'")
    record("G09_DISCLOSURE_DEPTH", f09)

    # G10_SCENT_LABELS
    f10: list[str] = []
    labels_to_check: list[tuple[str, str]] = []
    for part in part_tree:
        labels_to_check.append(("part_tree.part", part.get("part", "")))
    for ac in (ir.get("pass2_evidence") or {}).get("argument_chains") or []:
        if ac.get("deferred_proof_label"):
            labels_to_check.append(("deferred_proof_label", ac["deferred_proof_label"]))
    for q in pretests:
        labels_to_check.append(("pretest.title", q.get("title", "")))
    for loc, lbl in labels_to_check:
        if _is_vague_label(lbl):
            f10.append(f"vague low-scent label at {loc}: '{lbl}'")
    record("G10_SCENT_LABELS", f10)

    # G11_SPATIAL_CONTIGUITY
    f11: list[str] = []
    text_fields: list[str] = [ao.get("expository_backbone", "")]
    for ac in (ir.get("pass2_evidence") or {}).get("argument_chains") or []:
        text_fields.append(ac.get("inference_mechanism", ""))
    for mc in mini_cases:
        text_fields.append(mc.get("vignette", ""))
    for txt in text_fields:
        if SPLIT_ATTENTION_RE.search(txt or ""):
            f11.append(f"split-attention phrase found: '{SPLIT_ATTENTION_RE.search(txt).group(0)}'")
    for d in ir.get("diagrams") or []:
        if not d.get("node_annotations"):
            f11.append(f"diagram '{d.get('id')}' missing direct node_annotations")
    record("G11_SPATIAL_CONTIGUITY", f11)

    # G12_COHERENCE_AND_RECEIPTS
    f12: list[str] = []
    if word_count(ao.get("expository_backbone", "")) > 350:
        f12.append("advance_organizer.expository_backbone > 350 words (exceeds patch budget)")
    for mc in mini_cases:
        wc = word_count(mc.get("vignette", ""))
        if wc > 250:
            f12.append(f"mini_case '{mc.get('id')}' vignette is {wc} words (> 250 max)")
    receipts_to_verify: list[tuple[str, str]] = []
    for mc in mini_cases:
        for r in mc.get("receipts") or []:
            receipts_to_verify.append((f"mini_case:{mc.get('id')}", r))
    p2 = ir.get("pass2_evidence") or {}
    for fa in p2.get("figure_claim_audit") or []:
        receipts_to_verify.append((f"figure_audit:{fa.get('artifact_id')}", fa.get("receipt", "")))
    for ac in p2.get("argument_chains") or []:
        for r in ac.get("receipts") or []:
            receipts_to_verify.append((f"argument:{ac.get('id')}", r))
    for fc in ir.get("flashcards") or []:
        receipts_to_verify.append((f"flashcard:{fc.get('id')}", fc.get("receipt", "")))

    for loc, r in receipts_to_verify:
        ok, msg = verify_receipt(r, source_root)
        if not ok:
            f12.append(f"{loc} invalid receipt: {msg}")

    podcast = ir.get("podcast") or {}
    turns = podcast.get("turns") or []
    if len(turns) < 4:
        f12.append("podcast.turns requires >= 4 debate turns")
    for idx, t in enumerate(turns, 1):
        if not (t.get("takeaway_card") or "").strip():
            f12.append(f"podcast turn {idx} missing permanent takeaway_card (anti-transience guard)")
    record("G12_COHERENCE_AND_RECEIPTS", f12)

    all_passed = all(g["passed"] for g in gates)
    return all_passed, gates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate primer.ir.json against 12 cognitive & receipt gates.")
    parser.add_argument("ir_file", help="Path to primer.ir.json")
    parser.add_argument("--source-root", help="Optional corpus root to verify file:line receipts")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    ir_path = Path(args.ir_file)
    if not ir_path.exists():
        print(f"error: file not found: {ir_path}", file=sys.stderr)
        return 2

    ir = read_json(ir_path)
    src = Path(args.source_root).resolve() if args.source_root else None
    passed, gates = validate_ir(ir, src)

    if args.json:
        import json
        print(json.dumps({"passed": passed, "gates": gates}, indent=2))
    else:
        for g in gates:
            status = "PASS" if g["passed"] else "FAIL"
            print(f"[{status}] {g['gate']}")
            for fail in g["failures"]:
                print(f"   - {fail}")
        passed_count = sum(1 for g in gates if g["passed"])
        print(f"\nSummary: {passed_count}/{len(gates)} gates passed.")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
