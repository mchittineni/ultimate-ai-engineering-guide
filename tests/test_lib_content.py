"""Unit tests for the shared frontmatter parser and index helpers."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from lib_content import all_questions, load_topics, normalize_markdown, parse_frontmatter, replace_block
from validate_content import slugify

QUESTION = """---
title: "What is RAG?"
id: 12
# a comment
tags:
  - one
  - two
---

# What is RAG?
"""


class ParseFrontmatterTests(unittest.TestCase):
    def test_scalars_lists_and_body(self):
        meta, body = parse_frontmatter(QUESTION)
        self.assertEqual(meta, {"title": "What is RAG?", "id": "12", "tags": ["one", "two"]})
        self.assertEqual(body.strip(), "# What is RAG?")

    def test_missing_frontmatter_returns_text_unchanged(self):
        self.assertEqual(parse_frontmatter("# Title\n"), ({}, "# Title\n"))


class ReplaceBlockTests(unittest.TestCase):
    TEXT = "before\n<!-- X:START -->\nold\n<!-- X:END -->\nafter"

    def test_replaces_only_marker_content(self):
        expected = "before\n<!-- X:START -->\n\nnew\n\n<!-- X:END -->\nafter"
        self.assertEqual(replace_block(self.TEXT, "X", "new"), expected)

    def test_backslashes_are_kept_literally(self):
        self.assertIn(r"a\1b\n", replace_block(self.TEXT, "X", r"a\1b\n"))

    def test_missing_marker_fails(self):
        with self.assertRaises(SystemExit):
            replace_block("no markers", "X", "new")


class NormalizeMarkdownTests(unittest.TestCase):
    def test_table_padding_is_ignored(self):
        compact = "| a | b |\n| --- | --- |\n| 1 | 2 |"
        padded = "| a   | b   |\n| ----- | ----- |\n| 1   | 2   |\n"
        self.assertEqual(normalize_markdown(compact), normalize_markdown(padded))


class RepositoryTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("CI & CD: what's new?"), "ci-and-cd-whats-new")

    def test_question_ids_are_unique_and_contiguous(self):
        ids = sorted(q.id for q in all_questions(load_topics()))
        self.assertEqual(ids, list(range(1, len(ids) + 1)))


if __name__ == "__main__":
    unittest.main()
