# Dual-Host Debate Audio & TTS Normalization

Audio in `primer` follows the **Leahy & Sweller Modality Reversal guard**:
- Audio is an **orientation & objection-resolution layer** (`Skeptic` challenging weak assumptions vs `Architect` defending mechanisms + trade-offs), NEVER a replacement for permanent scannable tables/diagrams.
- Every `podcast.turns[]` item MUST pair `spoken_text` with a concise permanent `takeaway_card` rendered alongside the player.

## Dialogue Authoring Rules (Host 25% / Architect 75%)
1. **No morning-radio banter:** Zero `"Welcome back to Deep Dive!"`, zero filler praise. Open immediately on the highest-stakes tension or common misconception.
2. **Adversarial structure:** `Skeptic` voices the exact `diagnosed_misconception_id` traps from `pretests`; `Architect` refutes using concrete numbers and `where_lens_breaks` tradeoffs.
3. **Turn length:** 35–85 words per turn so listeners track nested logic cleanly.

## Speech Normalization (`spoken_text` vs `text`)
`render_podcast.py` automatically derives/cleans `spoken_text`, and authors should follow these rules for technical clarity:
- Expand slash/dot/code symbols:
  - `IPC->BNS` -> `"I P C to B N S"`
  - `s.528 BNSS` -> `"Section 528 B N S S"`
  - `pgvector` -> `"P G vector"`
  - `v2.5` -> `"version 2 point 5"`
  - `file.py:42` -> `"file dot P Y, line 42"`
  - `~/...` or URLs -> omit raw paths in speech; say module/file name only.
- Spell dense short acronyms with spaces (`"S C C"`, `"R A G"`, `"F S R S"`) only where TTS mispronounces them (`API` -> `"A P I"`, `CLI` -> `"C L I"`, `SQL` -> `"sequel"`, `JSON` -> `"Jason"`).
- Replace Markdown (`**`, `` ` ``, `[link](url)`) before synthesis.

## Local TTS Execution Order (`primer podcast`)
1. **Browser Zero-Dep Player (always available inside `primer.html`):** Uses `window.speechSynthesis` with distinct voice/pitch assignment (`Skeptic` vs `Architect`) + synchronized transcript scrolling + Space/Left/Right controls + clickable jump-to-section links.
2. **Offline High-Quality Audio Export (`primer podcast` CLI):**
   - Priority 1: `kokoro-onnx` (`kokoro-v1.0.onnx` + `voices-v1.0.bin`) — best offline Linux CPU quality, no PyTorch.
   - Priority 2: `piper` (`piper-tts` GPL) — fast offline CPU WAV synthesis.
   - Priority 3: `edge-tts` (`uvx edge-tts`) — zero API key, requires internet, automatically chunked with rate-limit delay.
   - Combines speaker segments via `ffmpeg` into `<out_dir>/podcast.mp3` (auto-detected by `primer.html` if placed beside it) or `.wav`. If no TTS backend is installed, writes clean `podcast-script.md` + `podcast-manifest.json` + exact install one-liner without crashing.
