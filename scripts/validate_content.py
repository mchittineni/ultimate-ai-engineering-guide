#!/usr/bin/env python3
"""Validate the question vault: frontmatter, naming, IDs, links, and indexes.

Usage:
    python3 scripts/validate_content.py          # validate everything
    python3 scripts/validate_content.py --quiet  # errors only

Exit codes: 0 = clean, 1 = validation errors found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from lib_content import (
    DIFFICULTIES,
    QUESTION_FILE_RE,
    REPO_ROOT,
    all_questions,
    load_topics,
    normalize_markdown,
    read_text_safe,
    topic_meta,
)

REQUIRED_TAGS = {"ai-engineering", "interview-questions"}
LINK_RE = re.compile(r"""\[[^\]]*\]\(\s*([^\s)]+)(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")
HEADING_RE = re.compile(r"^# (.+)$", re.M)


def strip_code_blocks(text: str, *, keep_inline: bool = False) -> str:
    """Blank out fenced code blocks and inline code snippets so their contents are not linted as prose/links."""
    out, fence = [], None
    for line in text.splitlines():
        marker = line.lstrip()
        if fence is None and marker.startswith("```"):
            fence = "`" * (len(marker) - len(marker.lstrip("`")))
            out.append("")
            continue
        if fence is not None:
            if marker.startswith(fence):
                fence = None
            out.append("")
            continue
        line_clean = line if keep_inline else re.sub(r"`[^`]*`", "", line)
        out.append(line_clean)
    return "\n".join(out)


def slugify(title: str) -> str:
    slug = title.lower()
    slug = slug.replace("&", " and ")
    # Drop apostrophes rather than treating them as separators, so "can't"
    # slugifies to "cant" instead of "can-t".
    slug = re.sub(r"['’]", "", slug)
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def check_questions(topics, errors: list[str]) -> None:
    seen_ids: dict[int, Path] = {}
    for topic in topics:
        for q in topic.questions:
            rel = q.path.relative_to(REPO_ROOT)

            if not q.title:
                errors.append(f"{rel}: missing `title` in frontmatter")
            if q.id < 0:
                errors.append(f"{rel}: missing or non-numeric `id` in frontmatter")
            elif q.id in seen_ids:
                errors.append(
                    f"{rel}: duplicate id {q.id} (also {seen_ids[q.id].relative_to(REPO_ROOT)})"
                )
            else:
                seen_ids[q.id] = q.path

            if q.category != topic.title:
                errors.append(
                    f"{rel}: category '{q.category}' does not match topic '{topic.title}'"
                )
            if q.difficulty not in DIFFICULTIES:
                errors.append(
                    f"{rel}: difficulty '{q.difficulty}' not one of {', '.join(DIFFICULTIES)}"
                )
            missing_tags = (REQUIRED_TAGS | {topic.directory}) - set(q.tags)
            if missing_tags:
                errors.append(f"{rel}: missing required tag(s): {', '.join(sorted(missing_tags))}")

            prose = strip_code_blocks(q.body)
            lines = {line.strip() for line in prose.splitlines()}
            if not any(line.startswith("**Short answer:**") for line in lines):
                errors.append(f"{rel}: missing short answer")
            for section in ("## Detail", "## Example", "## Interview tips"):
                if section not in lines:
                    errors.append(f"{rel}: missing {section}")
            if not any("](./README.md)" in line and "](../README.md)" in line for line in lines):
                errors.append(f"{rel}: missing topic or all-topics footer link")

            expected_slug = slugify(q.title)
            if q.title and q.slug != expected_slug:
                errors.append(
                    f"{rel}: filename slug '{q.slug}' should be '{expected_slug}' for this title"
                )

            heading = HEADING_RE.search(q.body)
            if not heading:
                errors.append(f"{rel}: body must start with a `# <title>` heading")
            elif heading.group(1).strip() != q.title:
                errors.append(f"{rel}: heading text does not match frontmatter title")

            in_fence = False
            for line in q.body.splitlines():
                if line.lstrip().startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                if line.startswith("    ") and not line.strip().startswith(("-", "*", "|")):
                    errors.append(
                        f"{rel}: 4-space indented prose renders as a code block - de-indent it"
                    )
                    break


def heading_ids(path: Path) -> set[str]:
    """Collect GitHub-style fragments, including suffixes on duplicate headings."""
    ids = set()
    text = strip_code_blocks(read_text_safe(path), keep_inline=True)
    for title in re.findall(r"^#{1,6}[ \t]+(.+)$", text, re.M):
        title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
        base = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
        anchor = base
        index = 0
        while anchor in ids:
            index += 1
            anchor = f"{base}-{index}"
        ids.add(anchor)
    return ids


def check_links(errors: list[str]) -> None:
    headings: dict[Path, set[str]] = {}
    root = REPO_ROOT.resolve()
    for md in sorted(REPO_ROOT.rglob("*.md")):
        if ".git" in md.parts or "node_modules" in md.parts:
            continue
        text = strip_code_blocks(read_text_safe(md))
        for target in LINK_RE.findall(text):
            try:
                url = urlsplit(target)
            except ValueError:
                errors.append(f"{md.relative_to(REPO_ROOT)}: invalid link -> {target}")
                continue
            if url.scheme or url.netloc:
                continue
            path = (md.parent / unquote(url.path)).resolve() if url.path else md.resolve()
            if not path.is_relative_to(root) or not path.exists():
                errors.append(f"{md.relative_to(REPO_ROOT)}: broken link -> {target}")
            elif url.fragment and path.suffix.lower() == ".md" and path.is_file():
                if path not in headings:
                    headings[path] = heading_ids(path)
                if unquote(url.fragment) not in headings[path]:
                    errors.append(f"{md.relative_to(REPO_ROOT)}: missing heading -> {target}")


def check_indexes(topics, errors: list[str]) -> None:
    """Fail if generated indexes are stale relative to the question files."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from generate_indexes import render_root_toc, render_stats, render_topic_readme

    for topic in topics:
        readme = topic.path / "README.md"
        if not readme.exists():
            errors.append(f"{topic.directory}/README.md: missing topic index")
            continue
        current = read_text_safe(readme)
        if not current:
            continue
        if normalize_markdown(render_topic_readme(topic, current)) != normalize_markdown(current):
            errors.append(
                f"{topic.directory}/README.md: stale - run `python3 scripts/generate_indexes.py`"
            )

    root_path = REPO_ROOT / "README.md"
    if root_path.exists():
        root = normalize_markdown(read_text_safe(root_path))
        for marker, payload in (("TOC", render_root_toc(topics)), ("STATS", render_stats(topics))):
            if normalize_markdown(payload) not in root:
                errors.append(
                    f"README.md: {marker} block is stale - run `python3 scripts/generate_indexes.py`"
                )


def check_orphan_files(errors: list[str]) -> None:
    """Catch topic directories that exist on disk but are not registered, and bad filenames."""
    registered = set(topic_meta())
    # `docs/` is the published GitHub Pages site (the 3D knowledge graph), not a topic.
    skip = {"scripts", "tests", ".git", ".github", "node_modules", "docs"}
    for entry in sorted(p for p in REPO_ROOT.iterdir() if p.is_dir()):
        if entry.name in skip or entry.name.startswith("."):
            continue
        if entry.name not in registered:
            errors.append(
                f"{entry.name}/: directory is not registered in scripts/topic_meta.json"
            )
            continue
        for md in sorted(entry.glob("*.md")):
            if md.name != "README.md" and not QUESTION_FILE_RE.match(md.name):
                errors.append(
                    f"{md.relative_to(REPO_ROOT)}: filename must match question-slug.md"
                )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", "-q", action="store_true", help="print errors only")
    args = parser.parse_args()

    topics = load_topics()
    questions = all_questions(topics)
    errors: list[str] = []

    check_orphan_files(errors)
    check_questions(topics, errors)
    check_links(errors)
    check_indexes(topics, errors)

    if not args.quiet:
        print(f"Topics:    {len(topics)}")
        print(f"Questions: {len(questions)}")
        ids = sorted(q.id for q in questions if q.id > 0)
        if ids:
            gaps = sorted(set(range(ids[0], ids[-1] + 1)) - set(ids))
            print(f"ID range:  {ids[0]}-{ids[-1]}" + (f" (gaps: {gaps})" if gaps else " (no gaps)"))

    if errors:
        print(f"\n{len(errors)} validation error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if not args.quiet:
        print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
