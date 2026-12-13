#!/usr/bin/env python3
"""Render normalized adversarial debate script and optional multi-speaker TTS audio."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from primer_lib import read_json, write_json

SYMBOL_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"```[\s\S]*?```"), " code block "),
    (re.compile(r"`([^`]+)`"), r"\1"),
    (re.compile(r"\[([^\]]+)\]\([^)]+\)"), r"\1"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"\1"),
    (re.compile(r"\*([^*]+)\*"), r"\1"),
    (re.compile(r"->|→"), " leads to "),
    (re.compile(r"<->|↔"), " maps both ways with "),
    (re.compile(r">="), " greater than or equal to "),
    (re.compile(r"<="), " less than or equal to "),
    (re.compile(r"~="), " approximately "),
    (re.compile(r"\bSQL\b"), "sequel"),
    (re.compile(r"\bJSON\b"), "Jason"),
    (re.compile(r"\bAPI\b"), "A P I"),
    (re.compile(r"\bCLI\b"), "C L I"),
    (re.compile(r"\bRAG\b"), "rag"),
    (re.compile(r"\bLLM\b"), "L L M"),
    (re.compile(r"\bFSRS\b"), "F S R S"),
    (re.compile(r"\bpgvector\b", re.IGNORECASE), "P G vector"),
    (re.compile(r"\b(\d+)\.(\d+)\b"), r"\1 point \2"),
    (re.compile(r"\bs\.(\d+)\b"), r"Section \1"),
    (re.compile(r"(\w+)\.py\b"), r"\1 dot P Y"),
    (re.compile(r"(\w+)\.md\b"), r"\1 dot M D"),
    (re.compile(r"\s+"), " "),
]


def normalize_for_tts(text: str) -> str:
    """Normalize technical notation and markdown into clean speakable prose."""
    out = text or ""
    for pat, repl in SYMBOL_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out.strip()


def compile_podcast_artifacts(ir: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    """Write podcast-script.md and podcast-manifest.json."""
    pod = ir["podcast"]
    out_dir.mkdir(parents=True, exist_ok=True)
    md_lines = [
        f"# Adversarial Debate — {pod['title']}",
        "",
        "_Paired with permanent Takeaway Cards per Leahy & Sweller anti-transience guard._",
        "",
    ]
    manifest_turns: list[dict[str, Any]] = []
    for idx, t in enumerate(pod["turns"], 1):
        spoken = t.get("spoken_text") or normalize_for_tts(t["text"])
        md_lines.append(f"### Turn {idx}: {t['speaker']}")
        md_lines.append(t["text"])
        md_lines.append(f"> **Takeaway Card:** {t['takeaway_card']}")
        md_lines.append("")
        manifest_turns.append(
            {
                "index": idx,
                "speaker": t["speaker"],
                "text": t["text"],
                "spoken_text": spoken,
                "takeaway_card": t["takeaway_card"],
                "linked_section_id": t.get("linked_section_id", ""),
            }
        )

    script_path = out_dir / "podcast-script.md"
    manifest_path = out_dir / "podcast-manifest.json"
    script_path.write_text("\n".join(md_lines).strip() + "\n", encoding="utf-8")
    write_json(manifest_path, {"title": pod["title"], "turns": manifest_turns})
    return script_path, manifest_path


def detect_tts_backend() -> str | None:
    """Detect available Linux TTS engine ordered by offline quality."""
    for mod in ("kokoro_onnx", "piper"):
        rc = subprocess.run(
            [sys.executable, "-c", f"import {mod}"],
            capture_output=True,
            check=False,
        ).returncode
        if rc == 0:
            return mod
    if shutil.which("piper"):
        return "piper-bin"
    if shutil.which("edge-tts"):
        return "edge-tts"
    if shutil.which("uvx"):
        return "uvx-edge-tts"
    return None


def synthesize_audio(manifest_path: Path, out_audio: Path, backend: str | None = None) -> bool:
    """Synthesize multi-speaker audio when a TTS backend + ffmpeg are present."""
    chosen = backend or detect_tts_backend()
    ffmpeg = shutil.which("ffmpeg")
    if not chosen or not ffmpeg:
        return False

    manifest = read_json(manifest_path)
    turns = manifest.get("turns") or []
    if not turns:
        return False

    with tempfile.TemporaryDirectory(prefix="primer-tts-") as tmp:
        tmp_dir = Path(tmp)
        part_files: list[Path] = []
        for idx, t in enumerate(turns, 1):
            spoken = t["spoken_text"]
            speaker = t["speaker"]
            if chosen in {"edge-tts", "uvx-edge-tts"}:
                voice = "en-US-AndrewMultilingualNeural" if speaker == "Architect" else "en-US-AvaMultilingualNeural"
                part = tmp_dir / f"part_{idx:03d}.mp3"
                cmd = ["edge-tts"] if chosen == "edge-tts" else ["uvx", "edge-tts"]
                proc = subprocess.run(
                    cmd + ["--voice", voice, "--text", spoken, "--write-media", str(part)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode != 0 or not part.exists():
                    return False
                part_files.append(part)
                time.sleep(0.3)
            elif chosen in {"piper", "piper-bin"}:
                # Requires local voice model path via PRIMER_PIPER_VOICE_A / B env
                import os
                model_a = os.environ.get("PRIMER_PIPER_VOICE_A", "")
                model_b = os.environ.get("PRIMER_PIPER_VOICE_B", model_a)
                model = model_a if speaker == "Architect" else model_b
                if not model or not Path(model).exists():
                    return False
                part = tmp_dir / f"part_{idx:03d}.wav"
                cmd = ["piper", "--model", model, "--output_file", str(part)] if chosen == "piper-bin" else [
                    sys.executable, "-m", "piper", "-m", model, "-f", str(part)
                ]
                proc = subprocess.run(cmd, input=spoken, text=True, capture_output=True, check=False)
                if proc.returncode != 0 or not part.exists():
                    return False
                part_files.append(part)
            else:
                # kokoro-onnx requires local onnx + voices-v1.0.bin paths
                import os
                onnx_path = os.environ.get("PRIMER_KOKORO_ONNX", "")
                voices_path = os.environ.get("PRIMER_KOKORO_VOICES", "")
                if not (onnx_path and voices_path and Path(onnx_path).exists() and Path(voices_path).exists()):
                    return False
                part = tmp_dir / f"part_{idx:03d}.wav"
                voice = "am_michael" if speaker == "Architect" else "af_heart"
                py = (
                    "import soundfile as sf, sys; from kokoro_onnx import Kokoro; "
                    f"k=Kokoro({json.dumps(onnx_path)},{json.dumps(voices_path)}); "
                    f"samples,sr=k.create(sys.stdin.read(), voice={json.dumps(voice)}, speed=1.05); "
                    f"sf.write({json.dumps(str(part))}, samples, sr)"
                )
                proc = subprocess.run([sys.executable, "-c", py], input=spoken, text=True, capture_output=True, check=False)
                if proc.returncode != 0 or not part.exists():
                    return False
                part_files.append(part)

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in part_files) + "\n", encoding="utf-8")
        out_audio.parent.mkdir(parents=True, exist_ok=True)
        ff = subprocess.run(
            [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c:a", "libmp3lame", "-q:a", "4", str(out_audio)],
            capture_output=True,
            text=True,
            check=False,
        )
        return ff.returncode == 0 and out_audio.exists()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile adversarial podcast script and optional TTS MP3.")
    parser.add_argument("ir_file", help="Path to primer.ir.json")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--audio", action="store_true", help="Attempt TTS synthesis to podcast.mp3")
    parser.add_argument("--backend", choices=["kokoro_onnx", "piper", "piper-bin", "edge-tts", "uvx-edge-tts"], help="Override TTS backend")
    args = parser.parse_args(argv)

    ir = read_json(Path(args.ir_file))
    out_dir = Path(args.out_dir)
    script_path, manifest_path = compile_podcast_artifacts(ir, out_dir)
    print(f"Wrote {script_path} and {manifest_path}")

    if args.audio:
        mp3 = out_dir / "podcast.mp3"
        if synthesize_audio(manifest_path, mp3, args.backend):
            print(f"Synthesized {mp3}")
        else:
            print(
                "Note: offline MP3 skipped (browser Web Speech player still works in primer.html). "
                "For offline MP3, install kokoro-onnx + espeak-ng or `uv tool install edge-tts`.",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
