# Domain Extraction Profiles

`primer scan` detects `domain_mode` (`research`, `codebase`, `mixed`). Adapt extraction strategy per profile:

## Profile A: `research` (Papers, Market/Technical Research, Strategy Docs)
- **Reconnaissance:** Inspect `reading_queue` from `primer.scan.json` (surveys/indexes/hubs first). Harvest existing `Takeaway`, `Summary`, `Conclusion`, `Gaps`, tables, and cited metrics.
- **Mandatory Emphasis:**
  - `pass3_rebuild.syntopical_matrix`: Translate conflicting vendor/paper jargon into neutral terms; separate marketing claims (`[M]`), third-party claims (`[3P]`), `FACT`, `INFERENCE`, and `GAP`.
  - `pass2_evidence.figure_claim_audit`: Audit every headline percentage, benchmark, cost figure, and sample size for missing baselines, coverage bias, or self-eval bias.
  - `cft_landscape`: Model competitive/architectural tensions across compact concrete mini-cases (`80–180` words) with exact `file:line` receipts.
  - `subgoal_ladder`: Model the actionable pipeline or decision procedure derived from the research (e.g., retrieval pipeline, validation sequence, deployment steps).

## Profile B: `codebase` (Repositories, Libraries, Services, CLIs)
- **Reconnaissance:** Do NOT read files alphabetically. Start from `primer.scan.json`: package manifests, entry points, top imported modules, schemas/migrations, test suites, recent git hotspots (`git log -n 15 --stat` if git repo).
- **Mandatory Emphasis:**
  - `advance_organizer`: State exact architectural invariant and request/data lifecycle before showing folder trees. If similar to a well-known stack, fill `comparative_bridge` + `critical_divergences` (e.g., *"Looks like Next.js API routes, actually Hono sidecar on port 8787"*).
  - `subgoal_ladder`: Trace one concrete end-to-end execution path (`input -> validation -> state mutation -> side effect`) using real `file:line` receipts and functional subgoal headers, backward-fading the core handler/invariant step.
  - `diagrams`: Provide at least one `dot_source` (or SVG) dataflow/state diagram with direct node annotations (entry point, store, external boundary, failure sink).
  - `pretests`: Target common onboarding/architecture misconceptions (wrong execution order, hidden side effects, port/env drift, state ownership traps).
  - **CodeTour / Graphify synergy:** Optionally pair with `/graphify <repo> --wiki` on >15-file repos.

## Profile C: `mixed` (System Code + Architecture/Research Docs)
- Combine Profiles A and B.
- Explicitly add a **Doc-vs-Code Drift Audit** inside `pass2_evidence.figure_claim_audit` and `pass3_rebuild.syntopical_matrix` (detect where README/research claims diverge from live code entry points, ports, or schemas).
