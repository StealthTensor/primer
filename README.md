# Primer — Cognitive Compiler for AI Coding & Research Agents

> **Turn thousands of lines of sprawling repos, research dumps, and papers into a validated, interactive rapid-learning package — not another wall-of-text summary.**

[![License: GPL-3.0](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B%20stdlib-blue)
![Offline HTML](https://img.shields.io/badge/HTML-Single%20File%20%7C%20Zero%20CDN-teal)
[![Primer CI](https://github.com/StealthTensor/primer/actions/workflows/ci.yml/badge.svg)](https://github.com/StealthTensor/primer/actions/workflows/ci.yml)

AI agents are great at producing 5,000-line research corpora — and humans are terrible at absorbing 5,000 lines linearly. Most summaries fail too: passive prose decays fast, RSVP speed-reading breaks re-fixations on dense jargon, and raw audio alone violates working-memory transience limits.

**Primer** solves this as a **cross-agent skill + deterministic compiler**. It scans any codebase or research directory, compiles one grounded JSON representation (`primer.ir.json`), **fails closed on 12 empirical cognitive & citation gates**, and emits four synchronized artifacts ready for offline study.

---

## Previews (Real Chromium Captures)

| Pretest & Tippett Hypercorrection (Light) | Architecture Stepper & Diagrams (Dark) |
|---|---|
| ![Primer Pretest & Refutation Triad](assets/screenshots/preview-light.png) | ![Primer Architecture Diagram Stepper](assets/screenshots/preview-dark.png) |

---

## Why Primer Beats Linear Summaries & Siloed Skills

| Failure in Normal AI Summaries | How Primer Fixes It (Research-Backed) |
|---|---|
| Passive reading causes ~90% decay | **Prediction-Before-Reveal + Confidence Lock (1–4)** + **Tippett 3-Part Refutation Triad** (*Richland/Kornell; Metcalfe Hypercorrection*) |
| Single analogies hide edge failures | **Spiro Cognitive Flexibility Matrix (`Theme × Mini-Case`)** + mandatory **`Where Analogy Breaks`** guards |
| Jumping straight into 2,000 lines | **Keshav 3-Pass Stepper** (`5m Scan -> 30m Grasp -> Rebuild`) + **Adler `<=280` char Thesis** + **Contrasting Cases** (*Schwartz & Bransford*) |
| Syntax-level code tutorials don't transfer | **Subgoal-Labeled Backward-Faded Ladder** + Self-Repair hints + **Kalyuga First-Step Expertise Calibration** |
| Read once and forget | Embedded **`<inline-flashcard>` Web Component** with **pure-JS FSRS scheduling** in `localStorage` + `hashcards` / Anki `.apkg` export |
| Audio monologues vanish mid-clause | **Skeptic vs Architect Debate Player** paired 1-to-1 with permanent **Takeaway Cards** (*Leahy & Sweller Anti-Transience Guard*) |

---

## Architecture Pipeline

```mermaid
flowchart LR
  Target[Repo / Research Folder] -->|primer scan| Scan[primer.scan.json<br/>Hub Queue + AST/Takeaways]
  Scan -->|Agent Synthesis| IR[primer.ir.json<br/>Single Source of Truth]
  IR -->|primer validate| Gates{12 Cognitive +<br/>Receipt Gates}
  Gates -->|FAIL| Fix[Patch Failing Gate]
  Gates -->|PASS| Build[primer build]
  Build --> HTML[primer.html<br/>Offline Single-File App]
  Build --> Brief[PRIMER.md<br/>Atlas Dense Brief]
  Build --> Cards[flashcards.md / .apkg<br/>FSRS / hashcards Deck]
  Build --> Pod[podcast-script.md / .mp3<br/>Normalized TTS Debate]
  HTML -->|primer verify| PW[Playwright Chromium Invariants]
```

---

## The 12 Fail-Closed Cognitive & Grounding Gates

`primer validate` blocks compilation (`exit 1`) if any structural, pedagogical, or citation invariant fails:

| Gate | Mechanism Enforced |
|---|---|
| `G01_ADVANCE_ORGANIZER` | Higher-abstraction backbone + comparative divergences before dense content (*Ausubel*) |
| `G02_SKELETON_BREVITY` | Keshav 5 Cs + Adler unitary thesis `<= 280` chars + functional subordination tree |
| `G03_PRETEST_BEFORE_TELL` | Contrasting cases & pretests precede explanation; includes `GLOBAL_INVARIANT` anti-narrowing check |
| `G04_DISTRACTOR_DIAGNOSIS` | 100% of wrong options map to concrete `diagnosed_misconception_id` (zero throwaways) |
| `G05_CONFIDENCE_AND_REFUTATION` | Mandatory 1–4 confidence lock + Tippett 3-part Refutation Triad + discoverability pointer |
| `G06_ANTI_REDUCTIVE_CFT` | `>= 2` orthogonal lenses with breakdown points; bipartite `Theme × Mini-Case` (`>= 2` tags each) |
| `G07_SUBGOAL_AND_FADING` | Functional subgoal labels + backward-faded prediction steps (collapsed automatically for Experts) |
| `G08_NOVICE_PROMPT_GUARD` | Blocks open `"explain in your own words"` traps for Novices; mandates structured choices |
| `G09_DISCLOSURE_DEPTH` | Strict 2-level progressive disclosure ceiling (*Nielsen*); comparative tables stay uncollapsed |
| `G10_SCENT_LABELS` | Rejects vague headings/triggers (`"Deep Dive"`, `"Details"`, `"More"`, `"Misc"`) (*Pirolli & Card*) |
| `G11_SPATIAL_CONTIGUITY` | Blocks split-attention (`"see diagram above"`); mandates direct node annotations (*Sweller/Mayer*) |
| `G12_COHERENCE_AND_RECEIPTS` | Enforces patch word budgets, verifies `file:line` receipts on disk, and pairs audio with cards |

---

## Quick Start (10 Seconds)

### 1. Install Globally Across Every AI Agent

```bash
git clone https://github.com/StealthTensor/primer.git ~/.agents/skills/primer
python3 ~/.agents/skills/primer/scripts/install_global.py
```

Auto-links `primer` into **Claude Code, Codex CLI, Gemini CLI, Antigravity (`agy` + `skills.json`), Cursor, OpenCode, Copilot, Windsurf, Hermes, Qwen, Goose, Crush, Roo, Kiro**, and installs the `primer` CLI at `~/.local/bin/primer`.

### 2. Invoke From Any Agent

Ask Claude Code, Codex, Antigravity, Gemini CLI, or Cursor:
- `/primer EX/pro/legal-ai/research`
- *"Use `$primer` to turn this repo into an interactive crash course + flashcards."*

### 3. Or Run the CLI Directly

Outputs live inside a hidden `.primer/` folder so your repo stays clean (`.primer/` is automatically skipped on re-scans):

```bash
primer scan path/to/repo-or-research --out ./.primer/primer.scan.json
primer validate ./.primer/primer.ir.json --source-root path/to/repo-or-research
primer build ./.primer/primer.ir.json --source-root path/to/repo-or-research
primer verify ./.primer/primer.html
```

Optional exports:

```bash
# Multi-speaker MP3 (uses kokoro-onnx, piper, edge-tts, or uvx edge-tts + ffmpeg)
primer podcast ./.primer/primer.ir.json --audio

# Standalone Anki deck (.apkg via genanki or uv)
primer anki ./.primer/primer.ir.json --out ./.primer/deck.apkg
```

---

## Real Dogfood Benchmark

Tested on a live 14-document legal-AI technical & market research corpus (**6,539 lines / 107,717 words**, ~490 minutes raw reading):
- **`primer scan`** mapped all 14 files and ranked the hub reading queue in `< 1s`.
- **`primer validate`** verified **12/12 cognitive gates** and exact `file:line` source receipts against disk.
- **`primer build`** emitted inside `.primer/`:
  - `PRIMER.md`: **91 lines** (71× line compression with zero lost invariants, divergences, or gaps)
  - `primer.html`: standalone **zero-CDN offline app** passing headless Chromium checks across `1440×900` desktop and `390×844` mobile
  - `flashcards.md`: atomic `hashcards`-compatible Q/A & cloze deck
  - `podcast-script.md`: TTS-normalized `Skeptic` vs `Architect` adversarial debate paired with takeaway cards

---

## Repository Layout

```
primer/
├── SKILL.md                  # Concise agent workflow (< 200 lines)
├── agents/openai.yaml        # Codex skill metadata
├── schemas/primer.schema.json
├── references/               # Pedagogy, gates, domain profiles, TTS normalization
├── assets/primer-template.html
├── scripts/
│   ├── primer.py             # Unified CLI dispatcher
│   ├── scan_corpus.py        # Code AST + Markdown reconnaissance
│   ├── validate_primer.py    # 12-gate fail-closed cognitive & receipt validator
│   ├── render_html.py        # Offline single-file HTML + Graphviz SVG compiler
│   ├── render_brief.py       # Atlas PRIMER.md + hashcards.md + .apkg exporter
│   ├── render_podcast.py     # TTS normalizer + Kokoro/Piper/Edge-TTS synthesizer
│   ├── verify_browser.mjs    # Headless Chromium invariant verifier
│   └── install_global.py     # Cross-agent global installer
├── examples/closed-corpus-rag/
└── tests/test_primer.py
```

---

## Development & Tests

```bash
python3 -m pytest -v tests/test_primer.py
```

Core dependencies: **Python 3.10+ standard library**. Optional enhancements: `graphviz` (`dot` for SVGs), `node` + `playwright-core` (headless browser verification), `ffmpeg` + `kokoro-onnx` / `piper-tts` / `edge-tts` (MP3 synthesis), `uv` / `genanki` (`.apkg` export).

---

## License

[GNU General Public License v3.0](LICENSE)
