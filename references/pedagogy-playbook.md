# Cognitive Pedagogy Playbook (Operational Rules)

Every design choice in `primer` derives from empirical cognitive science and HCI boundary conditions. Apply strictly.

## 1. Stage-0 Calibration & Expertise Reversal (Kalyuga, Pollock-Chandler-Sweller)
- Run Kalyuga **First-Step Diagnostic**: 2–3 tasks asking ONLY the immediate architectural/diagnostic move (never full execution).
- **Novice (`UNFAMILIAR`):** Use `EXPOSITORY` advance organizer, present isolated elements serially before coupled dynamics, keep structured principle choices (`structured_choices`), full backward-faded ladder (`Full -> -1 -> -2 -> Transfer`).
- **Intermediate (`ANALOGOUS`):** Use `COMPARATIVE` organizer (`familiar_anchor` + `valid_mappings` + mandatory `critical_divergences` to prevent negative transfer), backward-faded `-1/-2`.
- **Expert (`EXPERT`):** Collapse novice worked examples by default (prevent **Expertise Reversal**); jump straight to failure modes, assumption-break tests, contrasting diffs, and syntopical conflicts.

## 2. Prediction-Before-Reveal & Hypercorrection (Richland/Kornell, Mazur, Tippett, Metcalfe)
- **Order invariant:** Contrasting Case -> Cold Pretest (+ Confidence 1..4) -> Mechanism Explanation. Never reveal answers before commitment.
- **Anti-narrowing:** Pair local mechanism prequestions with at least one `GLOBAL_INVARIANT` question covering cross-cutting rules.
- **3-Part Refutation Triad (Tippett 2010):** Every option feedback card must co-activate: (1) exact misconception statement, (2) explicit refutation cue (`"However, this fails because..."`), (3) causal scientific mechanism — rendered in a clean, distraction-free card so working memory resolves high-confidence errors (**Metcalfe hypercorrection**).
- **Solo Peer-Instruction Mode:** Attach `peer_rationales` (`supporting_distractor` vs `supporting_correct`) so misses trigger perspective confrontation before final truth reveal.

## 3. Cognitive Flexibility Theory (Spiro et al.) — Ill-Structured Domains
- Guard against the 4 reductive biases: oversimplification, single-analogy bias, static snapshots of feedback loops, compartmentalization.
- Require `>= 2` `orthogonal_lenses` with explicit `where_lens_breaks`.
- Keep `mini_cases` compact (80–180 words each) and cross-tagged (`>= 2` themes per case; `>= 2` cases per theme) so learner builds a criss-cross mental lattice.
- Express feedback/backpressure/market equilibria as closed cycles (`A -> B -> C -> A`).

## 4. Keshav 3-Pass & Adler Inspectional/Analytical/Syntopical
- **Pass 1 (5m Scan):** Answer Keshav 5 Cs + Adler `unitary_thesis` (<=280 chars) + functional `part_tree` + explicit `triage_gate`. If corpus >3 files, scan all Pass-1 first and order reading `Hub/Survey -> Foundational Anchors -> Delta`.
- **Pass 2 (30m Grasp):** `term_ledger` (Adler Rule 5: neutral concept + confusable trap + boundary), `figure_claim_audit` (check axes/baselines/error-bars/controls), `argument_chains` (defer deep proofs to Level-2 expanders), `solved_vs_open`.
- **Pass 3 (Rebuild & Syntopical):** Clean-room assumptions, invariants, rejected alternatives, assumption break-tests. When `>= 2` sources exist, map conflicting jargon to `neutral_vocabulary` first, then classify each conflict as `APPARENT_SEMANTIC`, `APPARENT_SCOPE`, or `REAL_CONFLICT`.

## 5. Subgoal Labeling & Backward Fading (Catrambone, Margulieux, Atkinson/Renkl)
- Group code/workflow traces by **functional subgoal** (e.g., `"Bind claim to verified ledger ID"`), NEVER syntax (`"Loop over items"`).
- Backward fade: leave strategic setup visible and blank final subgoal(s) first so learner practices **anticipative reasoning**.

## 6. Information Scent, 2-Level Disclosure & Anti-Transience (Pirolli, Nielsen, Sweller/Mayer/Leahy)
- **Strict <=2 levels:** Level 1 essential cards (`<= 350` words) + high-scent Level-2 expanders naming exact payoff (`"Formal convergence proof (3 steps)"`).
- **Never collapse comparative matrices** (`contrasting_cases`, `syntopical_matrix`, `term_ledger`).
- **Anti-Transience (Leahy & Sweller):** Dense technical specs MUST live in permanent scannable visual/text cards; audio/debate player is strictly an overview/objection hook paired with permanent takeaway cards.
- **Anti-RSVP:** Never stream technical specs one-word-at-a-time; preserve regressions, spatial diagrams, and direct node annotations.
