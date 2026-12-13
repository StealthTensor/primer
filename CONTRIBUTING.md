# Contributing to Primer

Thanks for improving **Primer**. Every pedagogy rule in `primer` is backed by a deterministic validator gate (`G01`–`G12`) and automated test.

## Local Setup

Core scripts require only **Python 3.10+** (standard library). Optional tools enhance verification and media exports:
- **Graphviz (`dot`)**: renders inline SVG architecture diagrams
- **Node.js + Playwright (`playwright-core`)**: headless Chromium UI & overflow verification
- **`uv` / `ffmpeg` / `kokoro-onnx` / `piper` / `edge-tts`**: optional Anki `.apkg` and MP3 synthesis

## Running Tests

```bash
python3 -m pytest -v tests/test_primer.py
primer validate examples/closed-corpus-rag/primer.ir.json --source-root examples/closed-corpus-rag/source
primer build examples/closed-corpus-rag/primer.ir.json --out-dir /tmp/primer-ci --source-root examples/closed-corpus-rag/source
```

## Pull Request Rules

1. Keep `SKILL.md` under 500 lines and reference guides one level deep under `references/`.
2. Every new cognitive gate in `scripts/validate_primer.py` must have both a passing check and a failing negative control test in `tests/test_primer.py`.
3. Changes to `assets/primer-template.html` must pass `scripts/verify_browser.mjs` at both `1440x900` desktop and `390x844` mobile with zero external CDN URLs.
