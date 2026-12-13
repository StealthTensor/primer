#!/usr/bin/env python3
"""Unified CLI dispatcher for the primer skill."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import read_json
from render_brief import compile_brief_md, compile_hashcards_md, export_anki_apkg
from render_html import render_html
from render_podcast import compile_podcast_artifacts, synthesize_audio
from scan_corpus import build_scan_report
from validate_primer import validate_ir


def cmd_scan(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if not target.exists():
        print(f"error: target does not exist: {target}", file=sys.stderr)
        return 2
    report = build_scan_report(target)
    if args.out:
        from primer_lib import write_json
        write_json(Path(args.out), report)
        print(f"Scanned {report['stats']['file_count']} files ({report['stats']['total_lines']} lines, mode={report['domain_mode']}) -> {args.out}")
    else:
        import json
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    ir_path = Path(args.ir_file)
    if not ir_path.exists():
        print(f"error: IR not found: {ir_path}", file=sys.stderr)
        return 2
    ir = read_json(ir_path)
    src = Path(args.source_root).resolve() if args.source_root else None
    passed, gates = validate_ir(ir, src)
    if args.json:
        import json
        print(json.dumps({"passed": passed, "gates": gates}, indent=2))
    else:
        for g in gates:
            print(f"[{'PASS' if g['passed'] else 'FAIL'}] {g['gate']}")
            for fail in g["failures"]:
                print(f"   - {fail}")
        print(f"\nSummary: {sum(1 for g in gates if g['passed'])}/{len(gates)} gates passed.")
    return 0 if passed else 1


def _default_out_dir(ir_path: Path, explicit: str | None) -> Path:
    """Resolve output directory, defaulting to hidden .primer/ folder."""
    if explicit:
        return Path(explicit)
    if ir_path.parent.name == ".primer":
        return ir_path.parent
    return ir_path.parent / ".primer"


def cmd_build(args: argparse.Namespace) -> int:
    ir_path = Path(args.ir_file)
    if not ir_path.exists():
        print(f"error: IR not found: {ir_path}", file=sys.stderr)
        return 2
    ir = read_json(ir_path)
    src = Path(args.source_root).resolve() if args.source_root else None

    if not args.skip_validate:
        passed, gates = validate_ir(ir, src)
        if not passed:
            print("Build blocked by failed cognitive/grounding gates:", file=sys.stderr)
            for g in gates:
                if not g["passed"]:
                    print(f" - {g['gate']}: {'; '.join(g['failures'])}", file=sys.stderr)
            return 1

    out_dir = _default_out_dir(ir_path, args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    script_path, manifest_path = compile_podcast_artifacts(ir, out_dir)
    if args.audio:
        if synthesize_audio(manifest_path, out_dir / "podcast.mp3", args.backend):
            print(f"Synthesized: {out_dir / 'podcast.mp3'}")
        else:
            print("Note: offline MP3 skipped (install kokoro-onnx/piper/edge-tts + ffmpeg for MP3).", file=sys.stderr)
    html_path = render_html(ir, out_dir / "primer.html")
    (out_dir / "PRIMER.md").write_text(compile_brief_md(ir), encoding="utf-8")
    (out_dir / "flashcards.md").write_text(compile_hashcards_md(ir), encoding="utf-8")
    print(f"Built: {html_path}, {out_dir / 'PRIMER.md'}, {out_dir / 'flashcards.md'}, {script_path}, {manifest_path}")
    return 0


def cmd_podcast(args: argparse.Namespace) -> int:
    ir_path = Path(args.ir_file)
    ir = read_json(ir_path)
    out_dir = _default_out_dir(ir_path, args.out_dir)
    script_path, manifest_path = compile_podcast_artifacts(ir, out_dir)
    print(f"Wrote {script_path} and {manifest_path}")
    if args.audio:
        if synthesize_audio(manifest_path, out_dir / "podcast.mp3", args.backend):
            print(f"Synthesized {out_dir / 'podcast.mp3'}")
        else:
            print("Note: offline MP3 skipped (install kokoro-onnx/piper/edge-tts + ffmpeg).", file=sys.stderr)
            return 1
    return 0


def cmd_anki(args: argparse.Namespace) -> int:
    ir = read_json(Path(args.ir_file))
    out_apkg = Path(args.out)
    export_anki_apkg(ir, out_apkg)
    print(f"Exported {out_apkg}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    node_bin = shutil.which("node") or "/home/stealthtensor/.nvm/versions/node/v25.6.1/bin/node"
    verifier = SCRIPT_DIR / "verify_browser.mjs"
    cmd = [node_bin, str(verifier), args.html_file]
    if args.screenshot:
        cmd.extend(["--screenshot", args.screenshot])
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


def cmd_install_global(args: argparse.Namespace) -> int:
    from install_global import install_global
    res = install_global(Path(args.home), dry_run=args.dry_run)
    print(f"Linked: {len(res['linked'])} | Already linked: {len(res['already_linked'])} | Skipped: {len(res['skipped'])}")
    print(f"agy skills.json: {res['agy_manifest'][0]} | CLI wrapper: {res['cli_wrapper'][0]}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="primer", description="Rapid-learning multi-modal primer toolkit.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Deterministic Pass-1 scan of folder or file")
    p_scan.add_argument("target")
    p_scan.add_argument("--out")
    p_scan.set_defaults(func=cmd_scan)

    p_val = sub.add_parser("validate", help="Run 12 cognitive & receipt gates on primer.ir.json")
    p_val.add_argument("ir_file")
    p_val.add_argument("--source-root")
    p_val.add_argument("--json", action="store_true")
    p_val.set_defaults(func=cmd_validate)

    p_build = sub.add_parser("build", help="Validate and build HTML + PRIMER.md + flashcards.md + podcast script")
    p_build.add_argument("ir_file")
    p_build.add_argument("--out-dir", help="Output folder (default: hidden .primer/ folder)")
    p_build.add_argument("--source-root")
    p_build.add_argument("--skip-validate", action="store_true")
    p_build.add_argument("--audio", action="store_true")
    p_build.add_argument("--backend", choices=["kokoro_onnx", "piper", "piper-bin", "edge-tts", "uvx-edge-tts"])
    p_build.set_defaults(func=cmd_build)

    p_pod = sub.add_parser("podcast", help="Compile podcast script and optional MP3")
    p_pod.add_argument("ir_file")
    p_pod.add_argument("--out-dir", help="Output folder (default: hidden .primer/ folder)")
    p_pod.add_argument("--audio", action="store_true")
    p_pod.add_argument("--backend", choices=["kokoro_onnx", "piper", "piper-bin", "edge-tts", "uvx-edge-tts"])
    p_pod.set_defaults(func=cmd_podcast)

    p_anki = sub.add_parser("anki", help="Export flashcards to Anki .apkg")
    p_anki.add_argument("ir_file")
    p_anki.add_argument("--out", required=True)
    p_anki.set_defaults(func=cmd_anki)

    p_ver = sub.add_parser("verify", help="Run headless Chromium checks on primer.html")
    p_ver.add_argument("html_file")
    p_ver.add_argument("--screenshot", help="Optional output folder for preview screenshots")
    p_ver.set_defaults(func=cmd_verify)

    p_inst = sub.add_parser("install-global", help="Symlink primer globally across all agent skill directories")
    p_inst.add_argument("--home", default=str(Path.home()))
    p_inst.add_argument("--dry-run", action="store_true")
    p_inst.set_defaults(func=cmd_install_global)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
