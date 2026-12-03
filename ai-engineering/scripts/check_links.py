#!/usr/bin/env python3
"""Link and navigation integrity checker for handbook/ai-engineering.

Run from anywhere: python3 ai-engineering/scripts/check_links.py

Checks:
  1. Every relative file link (.md, .py, .txt) in every markdown file resolves to a real file.
  2. Every SUMMARY.md entry points at a real file.
  3. Every .md file on disk (except SUMMARY.md / README.md) appears in SUMMARY.md.
  4. Frontmatter YAML sanity (starts with --- and closes with ---).
"""

import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".pytest_cache", "__pycache__", ".venv", "venv", "node_modules"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def md_files():
    for p in sorted(ROOT.rglob("*.md")):
        if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            yield p


def is_internal_file(target: str) -> bool:
    if target.startswith(("http://", "https://", "mailto:", "#")):
        return False
    clean = unquote(target.split("#", 1)[0])
    return clean.endswith((".md", ".py", ".txt"))


def resolve(src: Path, target: str) -> Path:
    clean = unquote(target.split("#", 1)[0])
    base = ROOT if clean.startswith("/") else src.parent
    return (base / clean.lstrip("/")).resolve()


def check_broken_links():
    broken = []
    for f in md_files():
        text = f.read_text(encoding="utf-8", errors="ignore")
        for target in LINK_RE.findall(text):
            if not is_internal_file(target):
                continue
            if not resolve(f, target).is_file():
                broken.append((f.relative_to(ROOT), target))
    return broken


def check_summary():
    summary = ROOT / "SUMMARY.md"
    if not summary.is_file():
        return ["SUMMARY.md missing"], []
    listed, dead = set(), []
    for target in LINK_RE.findall(summary.read_text(encoding="utf-8", errors="ignore")):
        if not is_internal_file(target):
            continue
        p = resolve(summary, target)
        if p.is_file():
            listed.add(p)
        else:
            dead.append(target)

    unlisted = [
        f.relative_to(ROOT)
        for f in md_files()
        if f.resolve() not in listed and f.name not in {"SUMMARY.md", "README.md"}
    ]
    return dead, unlisted


def check_frontmatter():
    bad = []
    for f in md_files():
        if f.name in {"SUMMARY.md"}:
            continue
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        if not lines or lines[0].strip() != "---":
            bad.append((f.relative_to(ROOT), "missing opening ---"))
            continue
        if "---" not in [ln.strip() for ln in lines[1:25]]:
            bad.append((f.relative_to(ROOT), "missing closing ---"))
    return bad


def main():
    broken = check_broken_links()
    dead, unlisted = check_summary()
    bad_fm = check_frontmatter()

    print(f"Broken relative links: {len(broken)}")
    for src, tgt in broken:
        print(f"  {src} -> {tgt}")
    print(f"Dead SUMMARY.md links: {len(dead)}")
    for tgt in dead:
        print(f"  {tgt}")
    print(f"Unlisted .md files: {len(unlisted)}")
    for p in unlisted:
        print(f"  {p}")
    print(f"Frontmatter issues: {len(bad_fm)}")
    for p, msg in bad_fm:
        print(f"  {p}: {msg}")

    total = len(broken) + len(dead) + len(unlisted) + len(bad_fm)
    print(f"\nTOTAL ISSUES: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
