#!/usr/bin/env python3
"""Install/symlink primer skill and CLI globally across all detected AI agents."""

from __future__ import annotations

import argparse
import json
import os
import stat
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent

RELATIVE_OR_GLOBAL_TARGETS = [
    ".claude/skills",
    ".codex/skills",
    ".gemini/skills",
    ".gemini/config/skills",
    ".gemini/antigravity/skills",
    ".gemini/antigravity-cli/skills",
    ".gemini/antigravity-ide/skills",
    ".cursor/skills",
    ".config/opencode/skills",
    ".copilot/skills",
    ".hermes/skills",
    ".jcode/skills",
    ".qwen/skills",
    ".omnirush/agent/skills",
    ".config/goose/skills",
    ".config/crush/skills",
    ".codeium/windsurf/skills",
    ".roo/skills",
    ".kiro/skills",
    ".continue/skills",
    ".augment/skills",
    ".openhands/skills",
    ".trae/skills",
    ".trae-cn/skills",
    ".junie/skills",
    ".adal/skills",
    ".aider-desk/skills",
    ".autohand/skills",
    ".bob/skills",
    ".codeartsdoer/skills",
    ".codebuddy/skills",
    ".codemaker/skills",
    ".codestudio/skills",
    ".commandcode/skills",
    ".forge/skills",
    ".fx/skills",
    ".grok/skills",
    ".iflow/skills",
    ".inferencesh/skills",
    ".jazz/skills",
    ".kode/skills",
    ".lingma/skills",
    ".mcpjam/skills",
    ".minimax/skills",
    ".moxby/skills",
    ".mux/skills",
    ".neovate/skills",
    ".ona/skills",
    ".openclaw/skills",
    ".pochi/skills",
    ".qoder/skills",
    ".qoder-cn/skills",
    ".reasonix/skills",
    ".rovodev/skills",
    ".terramind/skills",
    ".tinycloud/skills",
    ".vibe/skills",
    ".zcode/skills",
    ".zencoder/skills",
    ".config/devin/skills",
    ".config/kimchi/harness/skills",
    ".pi/agent/skills",
    ".astrbot/data/skills",
    ".posit/assistant/skills",
    ".snowflake/cortex/skills",
    ".tabnine/agent/skills",
]


def _ensure_symlink(source: Path, dest: Path, dry_run: bool) -> str:
    if dest.is_symlink():
        try:
            if dest.resolve() == source.resolve():
                return "already_linked"
        except OSError:
            pass
        if not dry_run:
            dest.unlink()
    elif dest.exists():
        return "skipped_existing_dir"

    if not dry_run:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(source)
    return "linked"


def _update_agy_skills_json(home: Path, skill_root: Path, dry_run: bool) -> str:
    cfg = home / ".gemini" / "config" / "skills.json"
    if not cfg.exists():
        return "not_present"
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "invalid_json"

    changed = False
    for entry in data.get("entries", []):
        p = Path(entry.get("path", "")).expanduser()
        if p == skill_root.parent or str(p) == str(skill_root.parent):
            inc = entry.get("include_only")
            if isinstance(inc, list) and "primer" not in inc:
                inc.append("primer")
                inc.sort()
                changed = True
    if changed and not dry_run:
        cfg.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return "updated" if changed else "unchanged"


def install_global(home: Path, skill_dir: Path = SKILL_DIR, dry_run: bool = False, extra_dirs: Iterable[str] = ()) -> dict:
    """Symlink primer skill across existing agent skill directories and install CLI wrapper."""
    results: dict[str, list[str]] = {"linked": [], "already_linked": [], "skipped": []}
    targets = list(RELATIVE_OR_GLOBAL_TARGETS) + list(extra_dirs)

    for rel in targets:
        parent_skills = home / rel
        # Only create links inside agent ecosystems whose base skills/config directory exists
        if not parent_skills.exists() and not parent_skills.parent.exists():
            results["skipped"].append(str(parent_skills))
            continue
        if not parent_skills.exists():
            # Create <agent>/skills if <agent> base config exists (e.g. ~/.cursor, ~/.copilot)
            if not parent_skills.parent.exists():
                results["skipped"].append(str(parent_skills))
                continue
        dest = parent_skills / "primer"
        if dest.resolve() == skill_dir.resolve() and not dest.is_symlink():
            continue
        status = _ensure_symlink(skill_dir, dest, dry_run)
        if status in ("linked", "already_linked"):
            results[status].append(str(dest))
        else:
            results["skipped"].append(f"{dest} ({status})")

    # CLI wrappers in ~/.local/bin/primer and ~/.gemini/antigravity-cli/bin/primer
    local_bin = home / ".local" / "bin" / "primer"
    wrapper_body = (
        "#!/usr/bin/env bash\n"
        "# primer CLI wrapper\n"
        "set -e\n"
        f'SKILL_DIR="{skill_dir}"\n'
        'PY_BIN="$(command -v python3 || echo "/usr/bin/python3")"\n'
        'exec "$PY_BIN" "$SKILL_DIR/scripts/primer.py" "$@"\n'
    )
    if not dry_run:
        local_bin.parent.mkdir(parents=True, exist_ok=True)
        local_bin.write_text(wrapper_body, encoding="utf-8")
        local_bin.chmod(local_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        agy_bin_dir = home / ".gemini" / "antigravity-cli" / "bin"
        if agy_bin_dir.exists():
            _ensure_symlink(local_bin, agy_bin_dir / "primer", dry_run=False)

    agy_manifest_status = _update_agy_skills_json(home, skill_dir, dry_run)
    results["cli_wrapper"] = [str(local_bin)]
    results["agy_manifest"] = [agy_manifest_status]
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install primer skill globally across all agent directories.")
    parser.add_argument("--home", default=str(Path.home()), help="Target home directory")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without modifying files")
    args = parser.parse_args(argv)

    res = install_global(Path(args.home), dry_run=args.dry_run)
    print(f"Linked: {len(res['linked'])} | Already linked: {len(res['already_linked'])} | Skipped (absent agent): {len(res['skipped'])}")
    print(f"agy skills.json: {res['agy_manifest'][0]} | CLI wrapper: {res['cli_wrapper'][0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
