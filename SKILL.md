---
name: primer
description: >-
  Transforms dense codebases, research folders, papers, or technical specs into
  validated multi-modal rapid-learning primers: interactive offline HTML
  (pretest-before-tell with confidence locks and hypercorrection, contrasting
  cases, Cognitive Flexibility Theory theme-by-case matrix, 3-pass Keshav/Adler
  tabs, subgoal-labeled backward-faded traces, inline diagrams, FSRS flashcards,
  and synced adversarial debate audio), plus ultra-dense Atlas Markdown briefs
  and hashcards/Anki decks. Use when the user wants to absorb or understand a
  repo, research folder, architecture, or large document set fast, asks for a
  primer, crash course, interactive study guide, onboarding package, or uses
  /primer or $primer.
---

# Primer

Turn sprawling codebases, research dumps, or multi-doc corpora into high-bandwidth
human mental models without passive walls of text. Execute the 6-stage
pipeline below; validate every artifact fail-closed before delivery.

Throughout this file, `<skill-dir>` is `/home/stealthtensor/.agents/skills/primer`
(or the invoking agent's resolved `primer` symlink directory), and all generated
project outputs live inside a hidden `.primer/` folder (`<project_root>/.primer/`)
so user repositories stay clean and easy to `.gitignore`.

## Workflow Overview

```
1. Scan      -> primer scan <target> --out <project>/.primer/primer.scan.json
2. Calibrate -> 30s Stage-0 scope & familiarity (skip in capture/batch mode)
3. Author IR -> write <project>/.primer/primer.ir.json (strictly grounded)
4. Validate  -> primer validate <project>/.primer/primer.ir.json --source-root <target>
5. Build     -> primer build <project>/.primer/primer.ir.json (defaults to .primer/)
6. Verify UI -> primer verify <project>/.primer/primer.html
```

Read only the references needed for the active step:
- Schema & 12 lint gates: [schema-and-gates.md](references/schema-and-gates.md)
- Cognitive mechanics & boundaries: [pedagogy-playbook.md](references/pedagogy-playbook.md)
- Source-type extraction profiles: [domain-profiles.md](references/domain-profiles.md)
- Audio debate & TTS normalization: [tts-and-audio.md](references/tts-and-audio.md)

## Stage 1 — Deterministic Scan First

Never read thousands of raw lines linearly before mapping structure. Always
store generated primer files inside a hidden `.primer/` directory under the
project root (`<project_root>/.primer/`), never an unhidden `primer/` directory.

Run:

```bash
primer scan <target_path> --out <project_root>/.primer/primer.scan.json
```

Inspect `primer.scan.json` for:
- `domain_mode`: `research`, `codebase`, or `mixed`
- `reading_queue`: hub/summary files and highest-connectivity modules first
- `extracted_takeaways`: pre-sliced `Takeaway` / `Gaps` / AST entry points
- `existing_tools`: whether `graphify-out/` or `archify` artifacts already exist

For large targets (>1,500 lines), spawn parallel subagents keyed to slices of
`reading_queue` so each extracts verified facts, receipts (`path:line`),
contrasting mechanisms, failure modes, and open gaps.

## Stage 2 — Rapid Calibration (or Capture Mode)

If interactive and user did not ask for immediate offline output ("capture mode"),
ask at most two quick questions before drafting `primer.ir.json`:
1. **Goal depth:** `Triage (5m skeleton)` | `Working Model (30m)` | `Rebuild & Critique`
2. **Prior familiarity:** `Unfamiliar` (expository organizer + isolated steps),
   `Analogous` (comparative organizer mapping known->new + divergences), or
   `Expert` (collapse novice scaffolds; start at failure modes, diffs & critique).

Default when skipped: `Working Model` + `Analogous` (or infer best anchor from
user's background). Always bake Stage-0 First-Step Diagnostic into `primer.ir.json`
so the learner can recalibrate inside `primer.html`.

## Stage 3 — Author `primer.ir.json` (Single Source of Truth)

Construct `<project_root>/.primer/primer.ir.json` conforming to [primer.schema.json](schemas/primer.schema.json).
Follow [domain-profiles.md](references/domain-profiles.md) and [pedagogy-playbook.md](references/pedagogy-playbook.md):

1. **Advance Organizer first:** Higher-abstraction mental model before details;
   if comparative, list both `valid_mappings` and `critical_divergences`.
2. **Pass-1 Skeleton (`unitary_thesis` <= 280 chars):** Keshav 5 Cs + Adler
   functional `part_tree` (never mimic raw file order) + explicit triage stop rule.
3. **Contrasting Cases + Pretest BEFORE Explanation:** Place minimal-pair diff
   cases and Prediction-Before-Reveal ConcepTests *ahead* of mechanisms. Every
   wrong option MUST map 1-to-1 to a real `diagnosed_misconception_id` and
   `naive_intuition_logic`, plus a Tippett 3-part Refutation Triad. Include at
   least one `GLOBAL_INVARIANT` pretest per primer to prevent factual narrowing.
4. **CFT Theme × Mini-Case Matrix (Ill-Structured Domains):** Tag every
   mini-case with `>= 2` themes; cover every theme in `>= 2` cases; include
   `>= 2` orthogonal lenses each with an explicit `where_lens_breaks` clause;
   express feedback systems as closed loops, never one-way bullets.
5. **Subgoal-Labeled Backward-Faded Ladder:** Group procedural/code traces under
   functional `subgoal_labels` (purpose, not syntax). Progress `Full ->
   Backward-Faded (-1/-2) -> Transfer Variant`. Keep self-explanation prompts
   structured for novices; auto-bypass Stages 1-2 for `EXPERT`.
6. **Split-Attention & Coherence Discipline:** Max 2 disclosure levels (`Level 1`
   essential patch <= 350 words; `Level 2` high-scent deferrals). Keep tradeoff
   matrices uncollapsed. Annotate diagrams directly on nodes/edges. Zero filler,
   zero vague labels (`"Deep Dive"`, `"Details"`, `"More"`).
7. **Receipts & Grounding:** Attach exact `path:line` (or `file#heading`)
   receipts to mini-cases, figure audits, argument chains, and cards. Tag
   uncertain extrapolations `INFERENCE` and missing evidence `GAP`.
8. **Audio Debate Sync (Overview/Objection Hook Only):** Write `podcast.turns` as
   `Skeptic` vs `Architect` dialogue paired with scannable takeaway cards
   (never rely on transient speech alone for dense specs).

## Stage 4 — Fail-Closed 12-Gate Validation

Run the validator BEFORE rendering outputs:

```bash
primer validate <project_root>/.primer/primer.ir.json --source-root <target_path>
```

If exit code is non-zero, read the failing gate diagnostics (`G01`–`G12` +
receipt check) and patch `<project_root>/.primer/primer.ir.json` until all gates pass.

## Stage 5 — Build Multi-Modal Outputs

Compile all artifacts from the validated IR (when `--out-dir` is omitted,
`primer build` writes directly into the enclosing `.primer/` folder):

```bash
primer build <project_root>/.primer/primer.ir.json --source-root <target_path>
```

Produces inside `<project_root>/.primer/`:
- `primer.html` — self-contained offline interactive workspace (zero external CDNs,
  works over `file://`, persists FSRS + calibration + visited nodes in `localStorage`)
- `PRIMER.md` — dense Atlas/Caveman markdown brief (<= 220 lines) with receipts
- `flashcards.md` — `hashcards`-compatible `Q:`/`A:` + cloze deck
- `podcast-script.md` & `podcast-manifest.json` — TTS-normalized debate script

Optional add-ons (run only when helpful or requested):
- **Audio MP3/WAV:** `primer podcast <project_root>/.primer/primer.ir.json --audio`
  (auto-uses local `kokoro-onnx` / `piper` / `edge-tts` + `ffmpeg`, or cleanly
  reports missing TTS binaries without failing `build`).
- **Anki Deck (.apkg):** `primer anki <project_root>/.primer/primer.ir.json --out <project_root>/.primer/deck.apkg`
- **Large Corpus Graph / Deep Topology:** Invoke `/graphify <target_path> --wiki --html`
  for >8 interconnected files, or `/archify` for dedicated interactive architecture SVGs.

## Stage 6 — Browser Verification

Verify rendered `primer.html` in headless Chromium before handing to user:

```bash
primer verify <project_root>/.primer/primer.html
```

Confirm exit 0 (0 console/page errors, desktop + mobile no horizontal overflow,
confidence lock blocks unchosen reveal, Pass tabs + CFT matrix + FSRS flip work,
SVGs render non-zero). Then give the user direct clickable links and a short
readout of where to start (Pass 1 / Pretest / Audio / Flashcards).
