#!/usr/bin/env python3
"""Unified structure, link, frontmatter, syntax, and prose-hygiene auditor for handbook folders.

Usage:
    python3 scripts/audit_handbook.py ai-engineering
    python3 scripts/audit_handbook.py trading --strict
    python3 scripts/audit_handbook.py --all
    python3 scripts/audit_handbook.py devops --json
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover - optional PyYAML fallback
    yaml = None

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FOLDERS = ["ai-engineering", "devops", "dsa", "ml", "system-design", "trading"]
SKIP_DIRS = {
    ".git",
    ".obsidian",
    ".gitbook",
    ".claude",
    ".agents",
    ".pytest_cache",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "scripts",
}
SKIP_NAV_NAMES = {"SUMMARY.md", "README.md", "readme.md", "AGENTS.md", "CLAUDE.md"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
BARE_MD_RE = re.compile(r"(?<!\[)`([A-Za-z0-9_.-]+\.md)`(?!\]\()")
NOQA_RE = re.compile(r"<!--\s*noqa:\s*filename\s*-->")
ENTITY_RE = re.compile(r"&#x20;|&nbsp;|&amp;#")
SEAM_RE = re.compile(r"(?:Improved Notes|^\s*(?:TODO|FIXME|WIP)\b)", re.I | re.M)
MERMAID_PAREN_RE = re.compile(r'\b[A-Za-z0-9_]+\[[^"\n]*[()/\\{}<>][^"\n]*\]')
CODE_FENCE_RE = re.compile(r"```([^\n]*)\n(.*?)```", re.S)


def iter_md_files(folder: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(folder.rglob("*.md")):
        if any(part in SKIP_DIRS for part in p.relative_to(folder).parts):
            continue
        files.append(p)
    return files


def strip_code(text: str) -> str:
    text = CODE_FENCE_RE.sub("", text)
    return re.sub(r"`[^`\n]+`", "", text)


def is_internal_target(target: str) -> bool:
    t = target.strip()
    if not t or t.startswith(("http://", "https://", "mailto:", "tel:", "#")):
        return False
    clean = unquote(t.split("#", 1)[0].split(" ", 1)[0])
    return clean.endswith((".md", ".py", ".txt", ".yaml", ".yml", ".sh", ".json", ".java"))


def resolve_target(src: Path, folder: Path, target: str) -> Path:
    clean = unquote(target.strip().split("#", 1)[0].split(" ", 1)[0])
    base = folder if clean.startswith("/") else src.parent
    return (base / clean.lstrip("/")).resolve()


def parse_frontmatter(lines: list[str], strict_yaml: bool) -> list[str]:
    issues: list[str] = []
    if not lines:
        return ["empty file"]
    if lines[0].strip() != "---":
        # Detect common GitBook/Obsidian anti-pattern: callout before frontmatter
        for i, ln in enumerate(lines[:30], 1):
            if ln.strip() == "---" and any("module:" in x for x in lines[i : i + 10]):
                return [f"frontmatter delayed to line {i} (must start on line 1)"]
        return ["missing opening --- on line 1"]
    end_idx = None
    for i, ln in enumerate(lines[1:35], 1):
        if ln.strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return ["missing closing --- within first 35 lines"]
    fm_block = "\n".join(lines[1:end_idx])
    if yaml is not None:
        try:
            loaded = yaml.safe_load(fm_block)
            if not isinstance(loaded, dict):
                issues.append("YAML frontmatter did not parse to a mapping")
            elif strict_yaml:
                for req in ("module", "topic"):
                    if req not in loaded:
                        issues.append(f"missing recommended frontmatter key: {req}")
        except Exception as exc:
            issues.append(f"invalid YAML frontmatter: {exc}")
    return issues


def check_empty_headings(text_no_code: str) -> list[str]:
    lines = text_no_code.splitlines()
    empty: list[str] = []
    # Skip frontmatter if present
    start = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, min(len(lines), 40)):
            if lines[i].strip() == "---":
                start = i + 1
                break
    heading_re = re.compile(r"^(#{1,6})\s+(.+)$")
    idx = start
    while idx < len(lines):
        m = heading_re.match(lines[idx].strip())
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            j = idx + 1
            has_body = False
            while j < len(lines):
                nxt = lines[j].strip()
                if not nxt or nxt == "---":
                    j += 1
                    continue
                nm = heading_re.match(nxt)
                if nm:
                    # Parent section intro followed immediately by subsection (e.g. ## Part -> ### Sub) is ok if deeper level
                    if len(nm.group(1)) > level:
                        has_body = True
                    break
                has_body = True
                break
            if not has_body and level >= 2:
                empty.append(f"empty heading line {idx + 1}: {title}")
        idx += 1
    return empty


def audit_folder(folder_name: str, strict: bool = False) -> dict[str, Any]:
    folder = (REPO_ROOT / folder_name).resolve()
    if not folder.is_dir():
        return {"folder": folder_name, "error": f"Directory not found: {folder}"}

    md_files = iter_md_files(folder)
    all_basenames = {p.name for p in md_files}

    broken_links: list[dict[str, str]] = []
    bare_md_refs: list[dict[str, Any]] = []
    frontmatter_issues: list[dict[str, str]] = []
    prose_hygiene: list[dict[str, Any]] = []
    python_ast_errors: list[dict[str, Any]] = []
    style_warnings: list[dict[str, str]] = []

    for f in md_files:
        rel = str(f.relative_to(folder))
        raw = f.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        lines = text.splitlines()
        text_no_fences = CODE_FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
        text_code_marked = CODE_FENCE_RE.sub(lambda m: "[FENCED_BLOCK]" + ("\n" * m.group(0).count("\n")), text)
        lines_no_fences = text_no_fences.splitlines()
        text_no_code = strip_code(text)
        ignored_bare = {"CLAUDE.md", "AGENTS.md", "GEMINI.md", "NOTES.md", "README.md", "SUMMARY.md"}

        # 1. Broken links (skip inside code fences to avoid regex false positives in docs)
        for target in LINK_RE.findall(text_no_fences):
            if not is_internal_target(target):
                continue
            resolved = resolve_target(f, folder, target)
            if not resolved.is_file():
                broken_links.append({"file": rel, "target": target})

        # 2. Bare `foo.md` references
        if "00-meta" not in Path(rel).parts and f.name != "SUMMARY.md":
            for ln_no, ln in enumerate(lines_no_fences, 1):
                if NOQA_RE.search(ln):
                    continue
                for m in BARE_MD_RE.findall(ln):
                    if m not in all_basenames and m not in ignored_bare:
                        bare_md_refs.append({"file": rel, "line": ln_no, "ref": m})

        # 3. Frontmatter
        if f.name not in {"SUMMARY.md", "AGENTS.md", "CLAUDE.md"}:
            for msg in parse_frontmatter(lines, strict_yaml=strict):
                frontmatter_issues.append({"file": rel, "issue": msg})

        # 4. Prose & syntax hygiene
        if b"\r\n" in raw:
            prose_hygiene.append({"file": rel, "issue": "CRLF line endings detected"})
        if ENTITY_RE.search(text):
            prose_hygiene.append({"file": rel, "issue": "HTML entity artifacts (e.g. &#x20; / &nbsp;)"})
        for eh in check_empty_headings(text_code_marked):
            prose_hygiene.append({"file": rel, "issue": eh})
        if SEAM_RE.search(text_no_code) and f.name != "COVERAGE_AUDIT.md":
            prose_hygiene.append({"file": rel, "issue": "legacy stitched seam / TODO / WIP marker"})

        # 5. Mermaid quoted-label hygiene & Python ast.parse
        for m in CODE_FENCE_RE.finditer(text):
            lang = m.group(1).strip().lower()
            body = m.group(2)
            if lang == "mermaid":
                for ln in body.splitlines():
                    ln_clean = re.sub(r'\[\("[^"\n]*"\)\]', '[""]', ln)
                    ln_unquoted = re.sub(r'"[^"\n]*"', '""', ln_clean)
                    if re.search(r'\b[A-Za-z0-9_]+\[[^\n\]]*[()/\\{}<>][^\n\]]*\]', ln_unquoted):
                        prose_hygiene.append(
                            {"file": rel, "issue": f"unquoted Mermaid special-char label: {ln.strip()[:70]}"}
                        )
            elif lang == "python":
                try:
                    ast.parse(body)
                except SyntaxError as exc:
                    python_ast_errors.append(
                        {"file": rel, "line_in_block": exc.lineno, "msg": exc.msg}
                    )

        # 6. Soft 7-section blueprint coverage check for core tutorial lessons
        rel_lower = rel.lower()
        non_tutorial_subtrees = (
            "00-meta",
            "00-start-here",
            "00_start-here",
            "04-practice",
            "05-review",
            "06-behavioral",
            "interview-prep",
            "book-notes",
            "dp-patterns",
            "amazon-sde2-revision",
            "java",
            "solutions",
            "cheatsheet",
            "glossary",
            "flashcard",
            "flowchart",
            # Drills, bibliographies, and coding-round scratch are not 7-section lessons.
            "19-revision-guide",
            "21-practice",
            "18-resources",
            "practical",
            "interview-template",
            # DevOps companion files: reference material, not 7-section lessons
            "interview",
            "scenarios",
            "tips-and-tricks",
            "troubleshooting",
            "notes",
            "kcna",
            "learning_path",
            "interview_prep",
        )
        # Also skip non-README files in numbered devops module folders (companion docs)
        non_lesson_names = {
            "interview.md", "scenarios.md", "cheatsheet.md", "tips-and-tricks.md",
            "troubleshooting.md", "behavioral.md", "roadmap.md", "persistent.md",
            "system-design.md", "career_and_community.md",
            "interview-glossary-4-years.md",
        }
        is_lesson = (
            f.parent != folder
            and f.name not in SKIP_NAV_NAMES
            and f.name.lower() not in non_lesson_names
            and "labs" not in Path(rel).parts
            and "tests" not in Path(rel).parts
            and not any(tok in rel_lower for tok in non_tutorial_subtrees)
            and not f.name.startswith("_")
        )
        if is_lesson:
            secs = [re.search(rf"^##\s+{i}\.", text, re.M) is not None for i in range(1, 8)]
            if not all(secs):
                missing = [i + 1 for i, ok in enumerate(secs) if not ok]
                style_warnings.append(
                    {"file": rel, "warning": f"missing 7-section headings: {missing}"}
                )

    # 7. SUMMARY.md check
    summary = folder / "SUMMARY.md"
    dead_summary: list[str] = []
    unlisted: list[str] = []
    companion_dirs = {"00-meta", ".claude", "dp-patterns", "amazon-sde2-revision", "java", "solutions", "everything-ml"}
    if summary.is_file():
        listed: set[Path] = set()
        for target in LINK_RE.findall(summary.read_text(encoding="utf-8", errors="replace")):
            if not is_internal_target(target):
                continue
            p = resolve_target(summary, folder, target)
            if p.is_file():
                listed.add(p)
            else:
                dead_summary.append(target)
        unlisted = [
            str(f.relative_to(folder))
            for f in md_files
            if f.resolve() not in listed
            and f.name not in SKIP_NAV_NAMES
            and not any(d in f.relative_to(folder).parts for d in companion_dirs)
        ]
    else:
        dead_summary.append("SUMMARY.md missing")

    hard_total = (
        len(broken_links)
        + len(dead_summary)
        + len(unlisted)
        + len(frontmatter_issues)
        + len(python_ast_errors)
    )
    hygiene_total = len(prose_hygiene) + len(bare_md_refs)

    return {
        "folder": folder_name,
        "md_files": len(md_files),
        "broken_links": broken_links,
        "dead_summary_links": dead_summary,
        "unlisted_md_files": unlisted,
        "bare_md_refs": bare_md_refs,
        "frontmatter_issues": frontmatter_issues,
        "prose_hygiene": prose_hygiene,
        "python_ast_errors": python_ast_errors,
        "style_warnings": style_warnings,
        "counts": {
            "broken_links": len(broken_links),
            "dead_summary": len(dead_summary),
            "unlisted_md": len(unlisted),
            "bare_md_refs": len(bare_md_refs),
            "frontmatter_issues": len(frontmatter_issues),
            "prose_hygiene": len(prose_hygiene),
            "python_ast_errors": len(python_ast_errors),
            "style_warnings": len(style_warnings),
            "hard_total": hard_total,
            "hygiene_total": hygiene_total,
        },
    }


def print_report(report: dict[str, Any], top: int, strict: bool) -> None:
    if "error" in report:
        print(f"ERROR [{report['folder']}]: {report['error']}")
        return
    c = report["counts"]
    print(f"=== {report['folder']} ({report['md_files']} markdown files) ===")
    print(f"  Broken relative links : {c['broken_links']}")
    print(f"  Dead SUMMARY.md links : {c['dead_summary']}")
    print(f"  Unlisted .md files    : {c['unlisted_md']}")
    print(f"  Bare stale foo.md refs: {c['bare_md_refs']}")
    print(f"  Frontmatter issues    : {c['frontmatter_issues']}")
    print(f"  Prose/Mermaid hygiene : {c['prose_hygiene']}")
    print(f"  Python AST errors     : {c['python_ast_errors']}")
    print(f"  7-Section style gaps  : {c['style_warnings']}")

    if top > 0:
        for key, label in [
            ("broken_links", "Broken links (sample)"),
            ("dead_summary_links", "Dead SUMMARY entries (sample)"),
            ("unlisted_md_files", "Unlisted .md files (sample)"),
            ("frontmatter_issues", "Frontmatter issues (sample)"),
            ("prose_hygiene", "Prose/Mermaid hygiene (sample)"),
            ("python_ast_errors", "Python AST errors (sample)"),
        ]:
            items = report[key]
            if items:
                print(f"  -- {label}:")
                for item in items[:top]:
                    print(f"     {item}")
    total_reported = c["hard_total"] + (c["hygiene_total"] + c["style_warnings"] if strict else 0)
    print(f"  STATUS: hard_issues={c['hard_total']}, hygiene={c['hygiene_total']}, style_gaps={c['style_warnings']} (fail_count={total_reported})\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit handbook markdown quality and links.")
    parser.add_argument("folders", nargs="*", help="Folders relative to repo root (e.g., devops trading)")
    parser.add_argument("--all", action="store_true", help="Audit all standard handbook sections")
    parser.add_argument("--strict", action="store_true", help="Fail if hygiene or 7-section style gaps exist")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--top", type=int, default=8, help="Sample items to print per category (default 8)")
    args = parser.parse_args()

    targets = DEFAULT_FOLDERS if args.all or not args.folders else args.folders
    reports = [audit_folder(f, strict=args.strict) for f in targets]

    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for rep in reports:
            print_report(rep, top=args.top, strict=args.strict)

    any_fail = False
    for rep in reports:
        if "error" in rep:
            any_fail = True
            continue
        c = rep["counts"]
        if c["hard_total"] > 0:
            any_fail = True
        if args.strict and (c["hygiene_total"] > 0 or c["style_warnings"] > 0):
            any_fail = True
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
