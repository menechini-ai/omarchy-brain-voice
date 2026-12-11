#!/usr/bin/env python3
"""Lint, security and dead-code gate for the pre-commit hook.

Runs ruff (pyflakes rules), bandit (medium and above), vulture and pyright with
pinned versions through uvx. Bandit and pyright compare against baselines in
tools/quality/, so existing findings do not block a commit but new ones do.

    python3 tools/check_quality.py --staged      # pre-commit: skip if no Python staged
    python3 tools/check_quality.py --all         # whole tree
    python3 tools/check_quality.py --update-baseline
"""
from __future__ import annotations

import argparse
import collections
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUALITY = ROOT / "tools" / "quality"
BANDIT_BASELINE = QUALITY / "bandit-baseline.json"
PYRIGHT_BASELINE = QUALITY / "pyright-baseline.json"
RUFF, BANDIT, VULTURE, PYRIGHT = "ruff==0.17.6", "bandit==1.9.4", "vulture==2.16", "pyright==1.1.414"
# Environment-dependent: optional packages may or may not be installed.
IGNORED_PYRIGHT_RULES = {"reportMissingImports", "reportMissingModuleSource"}


def uvx(tool: str, *args: str, command: str | None = None) -> subprocess.CompletedProcess:
    name = tool.split("==")[0]
    return subprocess.run(["uvx", "--from", tool, command or name, *args], cwd=ROOT,
                          capture_output=True, text=True)


def staged_python() -> list[str]:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.split()
    return [f for f in out if f.endswith(".py") and f.split("/")[0] in {"src", "tests", "tools"}]


def run_ruff(files: list[str]) -> bool:
    result = uvx(RUFF, "check", "--select", "F", "--no-cache", *files)
    if result.returncode:
        print("ruff (lint):\n" + result.stdout + result.stderr)
    return result.returncode == 0


def run_bandit() -> bool:
    args = ["-q", "-r", "src", "-ll"]
    if BANDIT_BASELINE.exists():
        args += ["-b", str(BANDIT_BASELINE.relative_to(ROOT))]
    result = uvx(BANDIT, *args)
    if result.returncode:
        print("bandit (security, medium and above, new findings):\n" + result.stdout + result.stderr)
    return result.returncode == 0


def run_vulture() -> bool:
    result = uvx(VULTURE, "src")  # min_confidence and ignore_names come from pyproject.toml
    if result.returncode:
        print("vulture (dead code, 80%+ confidence):\n" + result.stdout + result.stderr)
    return result.returncode == 0


def pyright_findings() -> collections.Counter:
    result = uvx(PYRIGHT, "--outputjson", "src")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("pyright did not return JSON:\n" + result.stdout + result.stderr)
        raise SystemExit(1)
    found: collections.Counter = collections.Counter()
    for item in data.get("generalDiagnostics", []):
        rule = item.get("rule", "")
        if item.get("severity") != "error" or rule in IGNORED_PYRIGHT_RULES:
            continue
        path = str(Path(item["file"]).relative_to(ROOT))
        found[f"{path}|{rule}|{item['message'].splitlines()[0]}"] += 1
    return found


def run_pyright() -> bool:
    current = pyright_findings()
    known = collections.Counter(json.loads(PYRIGHT_BASELINE.read_text())) if PYRIGHT_BASELINE.exists() else collections.Counter()
    new = current - known
    if new:
        print("pyright (types, new errors; line numbers are not part of the comparison):")
        for key, count in sorted(new.items()):
            path, rule, message = key.split("|", 2)
            print(f"  {path}: {message} ({rule}) x{count}")
    return not new


def update_baseline() -> None:
    QUALITY.mkdir(exist_ok=True)
    result = uvx(BANDIT, "-q", "-r", "src", "-ll", "-f", "json", "-o", str(BANDIT_BASELINE))
    if not BANDIT_BASELINE.exists():
        raise SystemExit("bandit did not write a baseline:\n" + result.stderr)
    PYRIGHT_BASELINE.write_text(json.dumps(dict(sorted(pyright_findings().items())), indent=1) + "\n")
    print(f"baselines written to {QUALITY.relative_to(ROOT)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="check only if Python files are staged (default)")
    mode.add_argument("--all", action="store_true", help="check the whole tree")
    mode.add_argument("--update-baseline", action="store_true", help="accept the current bandit and pyright findings")
    args = parser.parse_args()
    if not shutil.which("uvx"):
        print("uvx not found: install uv (https://docs.astral.sh/uv/) to run the quality checks", file=sys.stderr)
        return 1
    if args.update_baseline:
        update_baseline()
        return 0
    files = [str(p.relative_to(ROOT)) for p in ROOT.glob("**/*.py")
             if p.relative_to(ROOT).parts[0] in {"src", "tests", "tools"}] if args.all else staged_python()
    if not files:
        return 0
    ok = [run_ruff(files), run_bandit(), run_vulture(), run_pyright()]
    if not all(ok):
        print("Quality checks failed. Fix the new findings above, or run "
              "`python3 tools/check_quality.py --update-baseline` only for an accepted false positive.", file=sys.stderr)
        return 1
    print("Quality checks passed (ruff, bandit, vulture, pyright).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
