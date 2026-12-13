---
id: sample-rag-system
mode: mixed | structure: ILL_STRUCTURED | level: NOVICE
source: examples/closed-corpus-rag/source
---

# Sample Closed-Corpus RAG Verification

**Thesis (Adler <=280c):** Constrain generation to retrieved IDs, block quote/entity errors deterministically, and push inline verification before export.
**Category:** prototype_system (practical) | **Clarity:** 4/5

## 1. Advance Organizer & Critical Divergences
Closed-corpus verification treats retrieval and drafting separately from deterministic verification: models cite only by retrieved ID, deterministic parsers resolve IDs and quotes, and semantic verifiers only flag rather than auto-pass.

**Anchor:** Standard enterprise RAG (embed -> retrieve -> generate with citations)
| Familiar | Target |
|---|---|
| Hybrid BM25 + dense | RRF over numbered paragraph chunks |
| Metadata filter | Court hierarchy + bench strength filter |

| False Assumption (Danger) | Actual Reality |
|---|---|
| Resolved source link proves answer accuracy | Real links still misground holdings (~28% court sanction errors) |

## 2. Architecture Skeleton & Reading Order
- **Closed-Corpus Retrieval Engine** — Supplies paragraph-ID evidence packs
  - *Hybrid Postgres Index*: Fuses BM25 and dense vectors
- **Layered Verification Pipeline** — Filters ungrounded claims prior to sign-off
  - *Deterministic Gates*: Exact citation and substring checks
- **Order:** README.md -> pipeline.py

## 3. Contrasting Cases (Structural Diffs)
| Dimension | Case A | Case B | Causal Rule |
|---|---|---|---|
| Verification Granularity | Existence-Only Checker: Passes real case cited for opposite holding | Deterministic + Entailment Stack: Flags misgrounded proposition before sign-off | Existence verifies document identity, not proposition entailment. |
| Context Coherence & Cost | Multi-Agent Section Writers: 15x token cost + cross-section contradictions | Parallel Readers + Single Drafter: Consistent outline-as-contract at lower cost | Read tasks parallelize cleanly; coherent writing shares global constraints. |

## 4. Top Misconceptions (Trap -> Mechanism)
- **Misgrounding vs Fabrication** — *Traps:* M1_LINK_EQUIVALENCE: None — closed-corpus IDs eliminate legal hallucination; M2_SYNTAX_ONLY: Only missing punctuation in reporter strings. **Truth:** Misgrounded holdings and obiter presented as ratio
- **Deterministic vs Probabilistic Gates** — *Traps:* M3_ACCURATE_JUDGE: LLM judges are only slower, not less accurate; M4_REGEX_SEMANTICS: Deterministic regex already verifies semantic ratio vs obiter. **Truth:** Deterministic checks hit ~100% precision on IDs/quotes while LLM checkers miss 18-40% of pincite errors
- **Lawyer Review UI** — *Traps:* M5_BROWSER_BLOCK: Browsers block outbound localhost URLs in markdown; M6_RAW_PDF: Lawyers prefer raw PDFs over highlighted spans. **Truth:** Link hover/click rates stay under 25% so unpushed verification is skipped

## 5. CFT Lenses & Failure Boundaries
- **Deterministic Verification Lens:** Existence, exact quotes, metadata, and entity ledger alignment. *(Breaks when: Cannot tell whether a true quote comes from counsel submission vs binding ratio.)*
- **Cognitive UX & Accountability Lens:** Why inline push UI + mandatory gate prevent rubber-stamping. *(Breaks when: Cannot fix upstream missing corpus coverage or absent overruled tags.)*
- **Loop (reinforcing):** Sparse DB coverage -> Retriever misses -> Model falls back to memory -> Fabricated cite enters draft *(Static flaw: Treating retrieval quality statically hides fallback failure under sparse topics.)*

## 6. Evidence Audit & Term Boundaries
| Term | Canonical | Confusable With | Boundary |
|---|---|---|---|
| Misgrounded | Real cite failing claim support | Fabricated | ID resolves in DB yet passage refutes/omits claim |
| Ratio | Binding legal principle of decision | Obiter | Necessary to outcome rather than passing remark |
| Case Card | Document-level structured summary | Paragraph chunk | Holds facts/issue/held once per judgment |

- **Audit [supported] Bench-1:** Verifier reaches 69% F1 — Independent test set across error classes (`README.md:1`)

## 7. Rebuild Invariants, Break Tests & Open Gaps
- **Invariant:** Draft cites by ID only; export stays disabled until red flags clear
- **If `DB holds case` breaks:** Valid obscure order triggers false fake flag unless labeled UNVERIFIED-UNCOVERED
- **OPEN GAP:** Open Indian negative-treatment citator graph

## 8. Syntopical Conflicts
- **[REAL_CONFLICT] Does link resolution prevent hallucination?** — Link resolution checks document existence, not proposition support.
