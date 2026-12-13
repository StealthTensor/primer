# Schema & 12-Gate Cognitive Validator

`primer.ir.json` is the Single Source of Truth driving `primer.html`, `PRIMER.md`, `flashcards.md`, and `podcast-script.md`. Validate against `schemas/primer.schema.json` + all 12 hard cognitive/grounding gates below using `primer validate <ir.json> [--source-root <dir>]`.

## The 12 Deterministic Gates (Fail-Closed)

| Gate | Enforces | Failure Trigger |
|---|---|---|
| `G01_ADVANCE_ORGANIZER` | Higher-abstraction scaffold precedes details | Missing `expository_backbone` (<20 chars), or `COMPARATIVE` mode missing `familiar_anchor` / `critical_divergences` |
| `G02_SKELETON_BREVITY` | Keshav 5 Cs + Adler functional subordination | `unitary_thesis` > 280 chars; `part_tree` has <2 parts or echoes raw filenames |
| `G03_PRETEST_BEFORE_TELL` | Richland/Kornell pretesting + Schwartz/Bransford contrast + anti-narrowing | <2 `contrasting_cases`, <3 `pretests`, or zero `GLOBAL_INVARIANT` pretest |
| `G04_DISTRACTOR_DIAGNOSIS` | FCI diagnostic distractor mapping | Any wrong option missing `diagnosed_misconception_id` or `naive_intuition_logic`; use of `"All/None of the above"` |
| `G05_CONFIDENCE_AND_REFUTATION` | Metcalfe hypercorrection + Tippett 3-part triad | `confidence_gate_required != true`; incomplete triad (`explicit_misconception`, `refutation_cue`, `scientific_mechanism`); missing `where_target_appears_next` |
| `G06_ANTI_REDUCTIVE_CFT` | Spiro Cognitive Flexibility Theory | <2 `orthogonal_lenses` or blank `where_lens_breaks`; any `mini_case` with <2 themes; any `theme` in <2 `mini_cases`; non-cyclic loop (<2 nodes) |
| `G07_SUBGOAL_AND_FADING` | Catrambone/Margulieux subgoals + Renkl backward fading | Unmapped `subgoal_id`; <2 stages; non-EXPERT ladder missing faded steps (`faded: true`) |
| `G08_NOVICE_PROMPT_GUARD` | Berthold/Renkl structured prompt guard | `target_expertise == NOVICE` with open `"explain in your own words"` or faded step lacking `structured_choices` & `anchored_invariant` |
| `G09_DISCLOSURE_DEPTH` | Nielsen <=2 levels + flat comparative matrices | `adler_skeleton.part_tree` nested >2 deep or missing `children` role strings; hidden tradeoff diffs |
| `G10_SCENT_LABELS` | Pirolli & Card proximal information scent | Vague headings/triggers (`"Deep Dive"`, `"Details"`, `"Learn More"`, `"Overview"`, `"Misc"`, `"Part 1"`) |
| `G11_SPATIAL_CONTIGUITY` | Sweller/Mayer zero split-attention | `"see diagram above/below"` or `"as shown in figure"` prose; diagram missing `node_annotations` |
| `G12_COHERENCE_AND_RECEIPTS` | Grounding + anti-bloat + anti-transience | Vignette >250 words; missing `receipts`; broken `--source-root` file path or out-of-range line number; `podcast` missing paired `takeaway_card` |

## Citation Receipt Formats

Accepted inside `receipt` / `receipts[]`:
- `relative/path/to/file.ext:42` or `relative/path/to/file.ext:40-55` (verified on disk + line bounds when `--source-root` provided)
- `relative/path/to/file.ext#Section Heading` (verified file exists + heading/token match when `--source-root` provided)
- `INFERENCE` or `GAP: <reason>` ONLY when explicitly tagging synthesis/missing evidence (cannot replace source receipts on factual claims).
