"""Exercise link and question checks on a small temporary guide."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import validate_content as validator
from lib_content import Question, Topic

ANSWER = """# What is a pod?

**Short answer:** A scheduling unit.

## Detail
Text

## Example
Text

## Interview tips
Text

---
[Back to Topic](./README.md) · [All topics](../README.md)
"""


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(validator, "REPO_ROOT", self.root))
        self.page = self.root / "topic" / "what-is-a-pod.md"
        self.page.parent.mkdir()

    def test_missing_targets(self):
        (self.page.parent / "README.md").write_text("# Existing heading\n")
        for link in ("[a](missing.md)", "![a](missing.png)", '[a](./missing.md "title")',
                     "[a](./README.md#nope)", "[a](#absent)"):
            with self.subTest(link=link):
                self.page.write_text(link)
                errors = []
                validator.check_links(errors)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(self.page.name, errors[0])

    def test_valid_links_and_examples(self):
        self.page.write_text(
            '# A `heading`!\n[ok](#a-heading)\n[also](what-is-a-pod.md#a-heading "Title")\n'
            '[web](https://example.org) [mail](mailto:a@example.org)\n'
            '`[example](missing.md)`\n```md\n[example](missing.md)\n```\n'
        )
        errors = []
        validator.check_links(errors)
        self.assertEqual(errors, [])

    def test_question_requirements(self):
        tags = [*validator.REQUIRED_TAGS, "topic"]
        q = Question(self.page, self.page.stem, "What is a pod?", 1, "Topic", "Beginner", tags, ANSWER)
        topic = Topic("topic", "Topic", 1, questions=[q])
        errors = []
        validator.check_questions([topic], errors)
        self.assertEqual(errors, [])
        for missing in ("**Short answer:**", "## Detail", "## Example", "## Interview tips",
                        "[Back to Topic](./README.md)", "[All topics](../README.md)", "topic tag"):
            with self.subTest(missing=missing):
                q.body = ANSWER.replace(missing, "")
                q.tags = tags[:-1] if missing == "topic tag" else tags
                errors = []
                validator.check_questions([topic], errors)
                self.assertTrue(any(self.page.name in error for error in errors), errors)
