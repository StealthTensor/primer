"""Unit and integration tests for primer skill."""

from __future__ import annotations

import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from primer_lib import verify_receipt
from install_global import install_global
from render_brief import compile_brief_md, compile_hashcards_md
from render_html import render_html
from render_podcast import compile_podcast_artifacts, normalize_for_tts
from scan_corpus import build_scan_report
from validate_primer import validate_ir


def make_valid_ir(source_root: str = "/tmp/sample-src") -> dict:
    """Construct a complete valid primer.ir.json fixture passing all 12 gates."""
    return {
        "schema_version": "1.0",
        "meta": {
            "id": "sample-rag-system",
            "title": "Sample Closed-Corpus RAG Verification",
            "subtitle": "Architectural invariants and failure modes",
            "domain_mode": "mixed",
            "domain_structure": "ILL_STRUCTURED",
            "target_expertise": "NOVICE",
            "source_root": source_root,
            "estimated_minutes": {"pass1": 5, "pass2": 20, "pass3": 30},
            "reading_order": ["README.md", "pipeline.py"],
        },
        "stage0_calibration": {
            "first_step_prompts": [
                {
                    "id": "s0-1",
                    "prompt": "A draft links to a real judgment ID, yet asserts a rule the paragraph never states. What is the first check to add?",
                    "options": ["Regex citation syntax check", "Entailment check over source span", "Longer LLM prompt"],
                    "correct_index": 1,
                    "concept_tag": "Misgrounding",
                    "why_first_step": "Link existence does not check semantic proposition support.",
                },
                {
                    "id": "s0-2",
                    "prompt": "Storage MVP handles 1M paragraph vectors + BM25 on a solo budget. First database choice?",
                    "options": ["Separate vector + search cluster", "Single Postgres with pgvector + pg_search", "In-memory list"],
                    "correct_index": 1,
                    "concept_tag": "MVP Storage",
                    "why_first_step": "Single Postgres holds metadata, graph, BM25, and vectors cleanly at 1M scale.",
                },
            ],
            "routing_notes": {
                "novice": "Show isolated pipeline stages and structured prediction choices.",
                "intermediate": "Map against standard RAG and highlight citation divergences.",
                "expert": "Collapse worked steps; jump straight to verifier gates and tradeoffs.",
            },
        },
        "advance_organizer": {
            "mode": "COMPARATIVE",
            "expository_backbone": "Closed-corpus verification treats retrieval and drafting separately from deterministic verification: models cite only by retrieved ID, deterministic parsers resolve IDs and quotes, and semantic verifiers only flag rather than auto-pass.",
            "familiar_anchor": "Standard enterprise RAG (embed -> retrieve -> generate with citations)",
            "valid_mappings": [
                {"familiar": "Hybrid BM25 + dense", "target": "RRF over numbered paragraph chunks"},
                {"familiar": "Metadata filter", "target": "Court hierarchy + bench strength filter"},
            ],
            "critical_divergences": [
                {
                    "familiar_assumption": "Resolved source link proves answer accuracy",
                    "target_reality": "Real links still misground holdings (~28% court sanction errors)",
                }
            ],
            "reconciliation_hooks": ["Every verification stage maps to one of eight hallucination failure classes."],
        },
        "pass1_skeleton": {
            "five_cs": {
                "category": "prototype_system",
                "context_lineage": ["Legal RAG evaluation", "Deterministic citation resolution"],
                "correctness_sanity": {"valid_assumptions": True, "red_flags": []},
                "contributions": [{"claim": "Deterministic gates block existence/quote errors before LLM judges", "novelty": "architectural"}],
                "clarity_audit": {"structure_score": 4, "bottlenecks": ["Treatment graph availability"]},
            },
            "adler_skeleton": {
                "classification": "practical",
                "unitary_thesis": "Constrain generation to retrieved IDs, block quote/entity errors deterministically, and push inline verification before export.",
                "core_problems": ["Fabricated cites", "Misgrounded holdings", "Passive link neglect"],
                "part_tree": [
                    {
                        "part": "Closed-Corpus Retrieval Engine",
                        "role_in_whole": "Supplies paragraph-ID evidence packs",
                        "children": [{"subpart": "Hybrid Postgres Index", "role_in_part": "Fuses BM25 and dense vectors"}],
                    },
                    {
                        "part": "Layered Verification Pipeline",
                        "role_in_whole": "Filters ungrounded claims prior to sign-off",
                        "children": [{"subpart": "Deterministic Gates", "role_in_part": "Exact citation and substring checks"}],
                    },
                ],
            },
            "triage_gate": {
                "stop_after_pass1_if": ["You only need architectural stack sizing"],
                "proceed_to_pass2_if": ["You are implementing verifier gates or chunking"],
            },
        },
        "contrasting_cases": [
            {
                "id": "cc-1",
                "title": "Link Existence vs Proposition Entailment",
                "target_dimension": "Verification Granularity",
                "case_a": {"label": "Existence-Only Checker", "parameters": "Resolves citation ID to DB row", "observed_outcome": "Passes real case cited for opposite holding"},
                "case_b": {"label": "Deterministic + Entailment Stack", "parameters": "ID resolve + exact quote + span judge", "observed_outcome": "Flags misgrounded proposition before sign-off"},
                "noticing_prompt": "Why does Case A fail even with zero fabricated citations?",
                "synthesis_bridge": "Existence verifies document identity, not proposition entailment.",
            },
            {
                "id": "cc-2",
                "title": "Swarm Drafter vs Single Drafter",
                "target_dimension": "Context Coherence & Cost",
                "case_a": {"label": "Multi-Agent Section Writers", "parameters": "5 independent writers in parallel", "observed_outcome": "15x token cost + cross-section contradictions"},
                "case_b": {"label": "Parallel Readers + Single Drafter", "parameters": "Workers return 1k summaries; 1 drafter writes", "observed_outcome": "Consistent outline-as-contract at lower cost"},
                "noticing_prompt": "What property of writing breaks parallel agent fan-out?",
                "synthesis_bridge": "Read tasks parallelize cleanly; coherent writing shares global constraints.",
            },
        ],
        "pretests": [
            {
                "id": "pt-global",
                "title": "Closed-Corpus Guarantee Boundary",
                "target_concept": "Misgrounding vs Fabrication",
                "structural_scope": "GLOBAL_INVARIANT",
                "question_stem": "If an LLM is strictly constrained to cite only retrieved corpus IDs, what error class still slips through?",
                "confidence_gate_required": True,
                "where_target_appears_next": "Pass 2 Figure Audit & CFT Case 1",
                "peer_rationales": {
                    "supporting_distractor": "Closed corpus blocks invented IDs so remaining issues are only formatting typos.",
                    "supporting_correct": "Models can attach a real ID to an unsupported or reversed proposition.",
                },
                "options": [
                    {
                        "id": "A",
                        "text": "None — closed-corpus IDs eliminate legal hallucination",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M1_LINK_EQUIVALENCE",
                        "naive_intuition_logic": "Assumes valid URL/ID equals faithful holding.",
                        "refutation_triad": {
                            "explicit_misconception": "Closed-corpus linking eliminates all hallucinations.",
                            "refutation_cue": "However, real-link systems fail ~45% of court error categories.",
                            "scientific_mechanism": "A real judgment can still be misquoted or cited for a holding it never stated.",
                        },
                    },
                    {
                        "id": "B",
                        "text": "Misgrounded holdings and obiter presented as ratio",
                        "is_correct": True,
                        "diagnosed_misconception_id": None,
                        "naive_intuition_logic": None,
                        "refutation_triad": {
                            "explicit_misconception": "Real citations guarantee truthful claims.",
                            "refutation_cue": "Even resolved IDs fail without span-level entailment.",
                            "scientific_mechanism": "Existence resolution leaves proposition support unverified, requiring span checks.",
                        },
                    },
                    {
                        "id": "C",
                        "text": "Only missing punctuation in reporter strings",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M2_SYNTAX_ONLY",
                        "naive_intuition_logic": "Reduces legal verification to string formatting.",
                        "refutation_triad": {
                            "explicit_misconception": "Remaining errors are purely cosmetic syntax.",
                            "refutation_cue": "However, semantic inversion carries full sanction risk.",
                            "scientific_mechanism": "Wrong holdings void judgments regardless of citation formatting.",
                        },
                    },
                ],
            },
            {
                "id": "pt-verifier",
                "title": "LLM Verifier Reliability Limit",
                "target_concept": "Deterministic vs Probabilistic Gates",
                "structural_scope": "LOCAL_MECHANISM",
                "question_stem": "Why must deterministic quote/ID checks block export while LLM judges only flag?",
                "confidence_gate_required": True,
                "where_target_appears_next": "Pass 2 Argument Chains & Subgoal Ladder",
                "options": [
                    {
                        "id": "A",
                        "text": "Deterministic checks hit ~100% precision on IDs/quotes while LLM checkers miss 18-40% of pincite errors",
                        "is_correct": True,
                        "diagnosed_misconception_id": None,
                        "naive_intuition_logic": None,
                        "refutation_triad": {
                            "explicit_misconception": "LLM judges match exact string matching.",
                            "refutation_cue": "In benchmarks LLM verifiers top out near 69% F1.",
                            "scientific_mechanism": "Exact string/DB lookup eliminates false positives on objective facts before probabilistic judging.",
                        },
                    },
                    {
                        "id": "B",
                        "text": "LLM judges are only slower, not less accurate",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M3_ACCURATE_JUDGE",
                        "naive_intuition_logic": "Assumes frontier LLM self-critique is reliable.",
                        "refutation_triad": {
                            "explicit_misconception": "LLM verifiers only lose on latency.",
                            "refutation_cue": "However, accuracy caps far below production safety.",
                            "scientific_mechanism": "Probabilistic models miss subtle negations and wrong paragraph citations.",
                        },
                    },
                    {
                        "id": "C",
                        "text": "Deterministic regex already verifies semantic ratio vs obiter",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M4_REGEX_SEMANTICS",
                        "naive_intuition_logic": "Overestimates rule-based text parsing.",
                        "refutation_triad": {
                            "explicit_misconception": "Regex handles legal reasoning.",
                            "refutation_cue": "However, ratio vs obiter is semantic, not lexical.",
                            "scientific_mechanism": "Code checks strings; only semantic judges + lawyers assess holding applicability.",
                        },
                    },
                ],
            },
            {
                "id": "pt-ui",
                "title": "Inline Verification Push",
                "target_concept": "Lawyer Review UI",
                "structural_scope": "LOCAL_MECHANISM",
                "question_stem": "Why do optional clickable citation links fail to catch errors in practice?",
                "confidence_gate_required": True,
                "where_target_appears_next": "Pass 2 CFT Case 3",
                "options": [
                    {
                        "id": "A",
                        "text": "Link hover/click rates stay under 25% so unpushed verification is skipped",
                        "is_correct": True,
                        "diagnosed_misconception_id": None,
                        "naive_intuition_logic": None,
                        "refutation_triad": {
                            "explicit_misconception": "Lawyers click every footnote link.",
                            "refutation_cue": "Empirical click rates fall under 25%.",
                            "scientific_mechanism": "Side-by-side claim-to-passage pairing and mandatory sign-off remove optional friction.",
                        },
                    },
                    {
                        "id": "B",
                        "text": "Browsers block outbound localhost URLs in markdown",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M5_BROWSER_BLOCK",
                        "naive_intuition_logic": "Blames technical link mechanics over user behavior.",
                        "refutation_triad": {
                            "explicit_misconception": "Links fail for technical reasons.",
                            "refutation_cue": "The bottleneck is human attention cost, not transport.",
                            "scientific_mechanism": "Context-switching friction suppresses manual verification.",
                        },
                    },
                    {
                        "id": "C",
                        "text": "Lawyers prefer raw PDFs over highlighted spans",
                        "is_correct": False,
                        "diagnosed_misconception_id": "M6_RAW_PDF",
                        "naive_intuition_logic": "Confuses authenticity with manual scroll labor.",
                        "refutation_triad": {
                            "explicit_misconception": "Full raw PDFs verify faster.",
                            "refutation_cue": "Sentence-level attribution measurably cuts verification minutes.",
                            "scientific_mechanism": "Direct span alignment preserves authenticity while slashing search time.",
                        },
                    },
                ],
            },
        ],
        "cft_landscape": {
            "orthogonal_lenses": [
                {
                    "lens_name": "Deterministic Verification Lens",
                    "what_it_explains": "Existence, exact quotes, metadata, and entity ledger alignment.",
                    "where_lens_breaks": "Cannot tell whether a true quote comes from counsel submission vs binding ratio.",
                },
                {
                    "lens_name": "Cognitive UX & Accountability Lens",
                    "what_it_explains": "Why inline push UI + mandatory gate prevent rubber-stamping.",
                    "where_lens_breaks": "Cannot fix upstream missing corpus coverage or absent overruled tags.",
                },
            ],
            "dynamic_feedback_loops": [
                {
                    "loop_id": "loop-drift",
                    "title": "Silent Fallback Drift",
                    "polarity": "reinforcing",
                    "cycle_nodes": ["Sparse DB coverage", "Retriever misses", "Model falls back to memory", "Fabricated cite enters draft"],
                    "failure_if_static": "Treating retrieval quality statically hides fallback failure under sparse topics.",
                }
            ],
            "themes": [
                {"id": "t-grounding", "title": "Closed-World Grounding", "core_tension": "Recall completeness vs zero fabrication"},
                {"id": "t-cost", "title": "Token & Latency Budget", "core_tension": "Deep verification vs 10m budget"},
                {"id": "t-ux", "title": "Forced Human Sign-Off", "core_tension": "Frictionless UX vs non-skippable audit"},
            ],
            "mini_cases": [
                {
                    "id": "mc-1",
                    "title": "Real Link, Opposite Holding",
                    "vignette": "Drafter cites valid SC judgment ID, yet reverses holding because paragraph was an overruled concession.",
                    "tagged_theme_ids": ["t-grounding", "t-ux"],
                    "theme_interactions": "Closed-world grounding stops invented IDs, forcing UX + semantic check to catch holding inversion.",
                    "epistemic_tag": "FACT",
                    "lens_commentaries": [
                        {"lens_name": "Deterministic Verification Lens", "interpretation": "Passes ID and substring checks cleanly."},
                        {"lens_name": "Cognitive UX & Accountability Lens", "interpretation": "Amber obiter warning forces lawyer check before export."},
                    ],
                    "receipts": ["README.md:1"],
                },
                {
                    "id": "mc-2",
                    "title": "Parallel Research vs Single Writer",
                    "vignette": "Three search workers gather authorities concurrently; one drafter consumes compact authority cards.",
                    "tagged_theme_ids": ["t-grounding", "t-cost"],
                    "theme_interactions": "Compact ID cards keep token cost bounded while preserving verified verbatim extracts.",
                    "epistemic_tag": "FACT",
                    "receipts": ["README.md:1"],
                },
                {
                    "id": "mc-3",
                    "title": "Abstention Under Sparse Corpus",
                    "vignette": "Query hits niche tribunal rule missing from DB; pipeline prints AUTHORITY NEEDED instead of guessing.",
                    "tagged_theme_ids": ["t-cost", "t-ux"],
                    "theme_interactions": "Zero extra LLM retry burn while surfacing explicit red placeholder to advocate.",
                    "epistemic_tag": "FACT",
                    "receipts": ["README.md:1"],
                },
            ],
            "schema_assembly_challenge": {
                "novel_scenario": "New High Court order arrives scanned in regional script with missing citator edges.",
                "required_theme_ids": ["t-grounding", "t-ux"],
                "expert_rubric": "Route scanned page to VLM OCR, tag unknown treatment amber, require lawyer verification sign-off.",
            },
        },
        "pass2_evidence": {
            "isolated_to_interactive": {
                "isolated_elements": [
                    {"name": "Citation Resolver", "standalone_role": "Maps cite string -> DB primary key"},
                    {"name": "Exact Quote Matcher", "standalone_role": "Checks normalized substring at paragraph"},
                ],
                "coupled_system_note": "Both deterministic gates run before semantic NLI so LLM judges never rubber-stamp fake strings.",
            },
            "term_ledger": [
                {"source_term": "Misgrounded", "canonical_concept": "Real cite failing claim support", "confusable_with": "Fabricated", "boundary_distinction": "ID resolves in DB yet passage refutes/omits claim"},
                {"source_term": "Ratio", "canonical_concept": "Binding legal principle of decision", "confusable_with": "Obiter", "boundary_distinction": "Necessary to outcome rather than passing remark"},
                {"source_term": "Case Card", "canonical_concept": "Document-level structured summary", "confusable_with": "Paragraph chunk", "boundary_distinction": "Holds facts/issue/held once per judgment"},
            ],
            "figure_claim_audit": [
                {"artifact_id": "Bench-1", "claim": "Verifier reaches 69% F1", "checks": "Independent test set across error classes", "verdict": "supported", "receipt": "README.md:1"}
            ],
            "argument_chains": [
                {
                    "id": "ac-1",
                    "title": "Why LLM Verifiers Cannot Gate Alone",
                    "proposition": "Export gating requires deterministic existence/quote checks ahead of LLM review.",
                    "premises": ["LLM verifiers miss 18-40% pincite swaps", "Substring + DB resolution is exact"],
                    "inference_mechanism": "Eliminate objective failure classes deterministically before probabilistic checks.",
                    "deferred_proof_label": "Error-class catch breakdown (deterministic vs semantic)",
                    "deferred_proof": "Parser + DB catches H1/H2; exact match catches H3; NLI + judge flag H4.",
                    "receipts": ["README.md:1"],
                },
                {
                    "id": "ac-2",
                    "title": "Why Single Drafter Beats Writer Swarms",
                    "proposition": "One drafter over an outline contract avoids cross-section drift.",
                    "premises": ["Shared fact ledger requires global consistency", "Multi-writer fan-out burns 15x tokens"],
                    "inference_mechanism": "Centralize generation while parallelizing read-only search.",
                    "receipts": ["README.md:1"],
                },
            ],
            "solved_vs_open": {
                "solved": ["Deterministic ID/quote blocking"],
                "unsolved": ["Open Indian negative-treatment citator graph"],
                "unread_refs": ["Indian Kanoon MCP API limits"],
            },
        },
        "subgoal_ladder": {
            "subgoals": [
                {"id": "SG1", "functional_label": "Resolve Citation Identity", "applicability_condition": "Any citation string in draft"},
                {"id": "SG2", "functional_label": "Verify Verbatim Quote Span", "applicability_condition": "Any quoted text attached to ID"},
            ],
            "stages": [
                {
                    "stage_num": 1,
                    "mode": "FULL_WORKED_EXAMPLE",
                    "title": "Complete Deterministic Verification Pass",
                    "steps": [
                        {"subgoal_id": "SG1", "action_or_code": "doc = db.resolve(cite_id)", "rationale": "Rejects invented citations before semantic step."},
                        {"subgoal_id": "SG2", "action_or_code": "assert norm(quote) in norm(doc.paras[p])", "rationale": "Blocks altered quotations at exact pinpoint."},
                    ],
                },
                {
                    "stage_num": 2,
                    "mode": "BACKWARD_FADED_MINUS_1",
                    "title": "Backward-Faded Verification Gate",
                    "steps": [
                        {"subgoal_id": "SG1", "action_or_code": "doc = db.resolve(cite_id)", "rationale": "Identity confirmed first."},
                        {
                            "subgoal_id": "SG2",
                            "action_or_code": "[FADED STEP]",
                            "rationale": "Verify quote text at pinpoint paragraph.",
                            "faded": True,
                            "anticipative_prompt": "Given resolved doc, which deterministic check guarantees verbatim fidelity?",
                            "structured_choices": ["Normalized substring in doc.paras[p]", "Ask drafter LLM if quote looks right"],
                            "anchored_invariant": "Deterministic gates never trust model memory for quotes.",
                            "solution": "assert norm(quote) in norm(doc.paras[p])",
                            "self_repair_hint": "Subgoal SG2 prevents altered words/negations inside real citations.",
                        },
                    ],
                },
            ],
        },
        "pass3_rebuild": {
            "explicit_assumptions": ["Every cited judgment resides in indexed DB"],
            "implicit_assumptions": ["Paragraph numbering matches official reporter"],
            "invariants": ["Draft cites by ID only; export stays disabled until red flags clear"],
            "rejected_alternatives": [{"alternative": "Autonomous multi-writer swarm", "tradeoff_or_failure": "15x token burn + conflicting facts"}],
            "assumption_break_tests": [{"assumption": "DB holds case", "failure_mode": "Valid obscure order triggers false fake flag unless labeled UNVERIFIED-UNCOVERED"}],
            "syntopical_matrix": {
                "neutral_vocabulary": [{"neutral_term": "Verified Cite", "aliases": {"VendorA": "Linked", "Us": "ID+Quote+Span Checked"}}],
                "issues": [
                    {
                        "neutral_question": "Does link resolution prevent hallucination?",
                        "positions": {"VendorA": "Yes via linked DB", "Research": "No — misses 45% misgrounding/misquotes"},
                        "conflict_type": "REAL_CONFLICT",
                        "fault_line": "Link resolution checks document existence, not proposition support.",
                    }
                ],
            },
        },
        "diagrams": [
            {
                "id": "diag-1",
                "title": "Verification Flow",
                "dot_source": "digraph G { rankdir=LR; Draft -> Resolver -> QuoteCheck -> Judge -> SignOff; }",
                "node_annotations": [
                    {"node": "Resolver", "inline_note": "Exact DB primary-key lookup"},
                    {"node": "QuoteCheck", "inline_note": "Normalized substring at para"},
                    {"node": "Judge", "inline_note": "Flag-only cross-family NLI"},
                ],
                "step_sequence": [
                    {"step_title": "ID Gate", "active_nodes": ["Draft", "Resolver"], "state_note": "Blocks ungrounded strings"},
                    {"step_title": "Quote & Span Gate", "active_nodes": ["QuoteCheck", "Judge"], "state_note": "Separates exact matches from semantic flags"},
                ],
            }
        ],
        "flashcards": [
            {"id": "fc-1", "card_type": "qa", "front": "What error class passes closed-corpus ID linking?", "back": "Misgrounded holdings & false quotes (~45%).", "principle_tag": "Verification", "receipt": "README.md:1"},
            {"id": "fc-2", "card_type": "cloze", "front": "Deterministic gates [block] export while LLM judges only [flag].", "back": "Deterministic=block; LLM=flag", "principle_tag": "Layered Gates", "receipt": "README.md:1"},
            {"id": "fc-3", "card_type": "qa", "front": "Why single drafter over writer swarm?", "back": "Shared context + lower token cost vs 15x.", "principle_tag": "Orchestration", "receipt": "README.md:1"},
            {"id": "fc-4", "card_type": "contrast", "front": "Existence check vs Entailment check", "back": "Existence verifies ID; entailment checks proposition support.", "principle_tag": "Taxonomy", "receipt": "README.md:1"},
            {"id": "fc-5", "card_type": "misconception", "front": "Trap: Lawyers verify optional links.", "back": "<25% click optional citation links; UI must push inline.", "principle_tag": "UX", "receipt": "README.md:1"},
        ],
        "podcast": {
            "title": "Verification Debate",
            "turns": [
                {"speaker": "Skeptic", "text": "Why not just link citations to Postgres and skip extra LLM checks?", "takeaway_card": "Link resolution alone misses ~45% misgrounding/misquotes."},
                {"speaker": "Architect", "text": "Because real judgments get misquoted or cited for reversed holdings.", "takeaway_card": "Always run exact quote match + cross-family entailment."},
                {"speaker": "Skeptic", "text": "Then why not replace code checks with one frontier judge?", "takeaway_card": "LLM verifiers cap near 69% F1 on citations."},
                {"speaker": "Architect", "text": "Code gives certainty on IDs and quotes; LLMs only flag subtle semantics.", "takeaway_card": "Block deterministically, flag probabilistically, require human sign-off."},
            ],
        },
    }


class TestPrimerSkill(unittest.TestCase):
    def test_valid_fixture_passes_all_12_gates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Sample\nLine 2\n", encoding="utf-8")
            ir = make_valid_ir(str(root))
            passed, gates = validate_ir(ir, root)
            self.assertTrue(passed, f"Expected all gates to pass, got: {gates}")
            self.assertEqual(len(gates), 12)

    def test_all_12_negative_gates_fail_as_expected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Sample\n", encoding="utf-8")
            base = make_valid_ir(str(root))

            mutations = {
                "G01_ADVANCE_ORGANIZER": lambda d: d["advance_organizer"].update({"critical_divergences": []}),
                "G02_SKELETON_BREVITY": lambda d: d["pass1_skeleton"]["adler_skeleton"].update({"unitary_thesis": "x" * 300}),
                "G03_PRETEST_BEFORE_TELL": lambda d: [q.update({"structural_scope": "LOCAL_MECHANISM"}) for q in d["pretests"]],
                "G04_DISTRACTOR_DIAGNOSIS": lambda d: d["pretests"][0]["options"][0].update({"diagnosed_misconception_id": None}),
                "G05_CONFIDENCE_AND_REFUTATION": lambda d: d["pretests"][0].update({"confidence_gate_required": False}),
                "G06_ANTI_REDUCTIVE_CFT": lambda d: d["cft_landscape"]["mini_cases"][0].update({"tagged_theme_ids": ["t-grounding"]}),
                "G07_SUBGOAL_AND_FADING": lambda d: d["subgoal_ladder"]["stages"][1]["steps"][1].update({"subgoal_id": "MISSING"}),
                "G08_NOVICE_PROMPT_GUARD": lambda d: d["subgoal_ladder"]["stages"][1]["steps"][1].update({"anticipative_prompt": "Explain this in your own words"}),
                "G09_DISCLOSURE_DEPTH": lambda d: d["pass1_skeleton"]["adler_skeleton"]["part_tree"][0]["children"][0].update({"children": [{"subpart": "TooDeep", "role_in_part": "x"}]}),
                "G10_SCENT_LABELS": lambda d: d["pass1_skeleton"]["adler_skeleton"]["part_tree"][0].update({"part": "Deep Dive"}),
                "G11_SPATIAL_CONTIGUITY": lambda d: d["advance_organizer"].update({"expository_backbone": "See diagram above for details about closed-corpus verification pipeline."}),
                "G12_COHERENCE_AND_RECEIPTS": lambda d: d["flashcards"][0].update({"receipt": "nonexistent_file.md:999"}),
            }

            for gate_id, mut in mutations.items():
                broken = copy.deepcopy(base)
                mut(broken)
                passed, gates = validate_ir(broken, root)
                self.assertFalse(passed, f"{gate_id} should fail overall validation")
                gate_map = {g["gate"]: g for g in gates}
                self.assertFalse(gate_map[gate_id]["passed"], f"{gate_id} failed to trigger negative control")

    def test_scan_and_render_outputs_and_browser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "src"
            src.mkdir()
            (src / "README.md").write_text("# Demo\n\n## Core\n### Takeaway\nKey invariant here.\n### Gaps\nMissing eval.\n", encoding="utf-8")
            (src / "app.py").write_text("def run_pipeline(x: int) -> int:\n    return x + 1\n", encoding="utf-8")

            scan = build_scan_report(src)
            self.assertEqual(scan["domain_mode"], "codebase")
            self.assertEqual(scan["stats"]["file_count"], 2)

            ir = make_valid_ir(str(src))
            out_dir = tmp_path / "out"
            html_file = render_html(ir, out_dir / "primer.html")
            html_text = html_file.read_text(encoding="utf-8")
            self.assertIn("<inline-flashcard", html_text)
            self.assertNotIn('src="http', html_text.lower())
            self.assertIn("<svg", html_text)

            brief = compile_brief_md(ir)
            self.assertIn("## 1. Advance Organizer", brief)
            cards = compile_hashcards_md(ir)
            self.assertIn("Q: What error class", cards)
            self.assertIn("C: Deterministic gates", cards)

            script_path, manifest_path = compile_podcast_artifacts(ir, out_dir)
            self.assertTrue(script_path.exists() and manifest_path.exists())
            self.assertIn("leads to", normalize_for_tts("A -> B"))
            self.assertIn("P G vector", normalize_for_tts("use pgvector"))

            # Verify headless Chromium execution via verify_browser.mjs
            proc = subprocess.run(
                ["node", str(SCRIPTS_DIR / "verify_browser.mjs"), str(html_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"Browser verify failed:\n{proc.stdout}\n{proc.stderr}")

    def test_receipt_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "doc.md").write_text("line1\nline2\nline3\n", encoding="utf-8")
            self.assertTrue(verify_receipt("doc.md:1-3", root)[0])
            self.assertFalse(verify_receipt("doc.md:1-9", root)[0])
            self.assertTrue(verify_receipt("INFERENCE: derived", root)[0])

    def test_install_global_in_temp_home(self) -> None:
        import json
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            (fake_home / ".claude" / "skills").mkdir(parents=True)
            (fake_home / ".cursor").mkdir(parents=True)
            cfg_dir = fake_home / ".gemini" / "config"
            cfg_dir.mkdir(parents=True)
            (cfg_dir / "skills.json").write_text(
                json.dumps({"entries": [{"path": str(SKILL_DIR.parent), "include_only": ["unlazy"]}]}),
                encoding="utf-8",
            )
            res = install_global(fake_home, skill_dir=SKILL_DIR, dry_run=False)
            self.assertTrue((fake_home / ".claude" / "skills" / "primer").is_symlink())
            self.assertTrue((fake_home / ".cursor" / "skills" / "primer").is_symlink())
            self.assertTrue((fake_home / ".local" / "bin" / "primer").exists())
            updated = json.loads((cfg_dir / "skills.json").read_text(encoding="utf-8"))
            self.assertIn("primer", updated["entries"][0]["include_only"])
            self.assertEqual(res["agy_manifest"], ["updated"])

    def test_schema_structural_checks(self) -> None:
        bad = make_valid_ir()
        bad["meta"]["id"] = "Invalid Uppercase ID!"
        passed, gates = validate_ir(bad)
        self.assertFalse(passed)
        self.assertFalse(gates[0]["passed"])

    def test_default_hidden_dot_primer_dir_and_scan_skip(self) -> None:
        from primer import _default_out_dir
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            proj.mkdir()
            (proj / "README.md").write_text("# App\n", encoding="utf-8")
            hidden = proj / ".primer"
            hidden.mkdir()
            (hidden / "PRIMER.md").write_text("# Noise", encoding="utf-8")
            ir_inside = hidden / "primer.ir.json"
            ir_outside = proj / "primer.ir.json"
            self.assertEqual(_default_out_dir(ir_inside, None), hidden)
            self.assertEqual(_default_out_dir(ir_outside, None), hidden)
            scan = build_scan_report(proj)
            paths = [f["path"] for f in scan["files"]]
            self.assertEqual(paths, ["README.md"])


if __name__ == "__main__":
    unittest.main()
