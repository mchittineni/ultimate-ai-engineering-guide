"""Tests for the Related Concepts generator."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import inject_wikilinks as links
from lib_content import Question, all_questions, load_topics

FRONTMATTER = "---\ntitle: x\n---\n"
FOOTER = "---\n\n[Back](./README.md)\n"


def question(qid: int, topic: str, title: str, body: str = "") -> Question:
    path = REPO_ROOT / topic / f"q{qid}.md"
    return Question(
        path=path, slug=f"q{qid}", title=title, id=qid, category="", difficulty="", body=body
    )


def apply(body: str, block: str) -> str:
    return links.apply_block(FRONTMATTER + body, body, block)


class ApplyBlockTests(unittest.TestCase):
    BLOCK = links.render_block([question(2, "topic-b", "Other")])

    def test_related_link_contains_the_title_once(self):
        self.assertIn("- (`#2`): [Other](../topic-b/", self.BLOCK)
        self.assertEqual(self.BLOCK.count("Other"), 1)

    def test_inserted_above_footer(self):
        out = apply(f"\n# x\n\ntext\n\n{FOOTER}", self.BLOCK)
        self.assertEqual(out, f"{FRONTMATTER}\n# x\n\ntext\n\n{self.BLOCK}\n{FOOTER}")

    def test_rule_inside_code_fence_is_not_the_footer(self):
        yaml = "```yaml\na: 1\n---\nb: 2\n```\n\n"
        self.assertIn(yaml + self.BLOCK, apply(yaml + FOOTER, self.BLOCK))

    def test_missing_footer_appends(self):
        self.assertTrue(apply("\ntext\n", self.BLOCK).endswith(f"text\n\n{self.BLOCK}"))

    def test_idempotent_and_replaces_stale_links(self):
        old = links.render_block([question(2, "topic-b", "Old title")])
        once = apply(f"\ntext\n\n{FOOTER}", old)
        twice = apply(once[len(FRONTMATTER) :], self.BLOCK)
        self.assertNotIn("Old title", twice)
        self.assertEqual(twice, apply(twice[len(FRONTMATTER) :], self.BLOCK))

    def test_unmarked_section_is_replaced_not_duplicated(self):
        out = apply(f"\ntext\n\n## Related Concepts\n\n- [[A]]: [A](../a.md)\n\n{FOOTER}", self.BLOCK)
        self.assertEqual(out.count("## Related Concepts"), 1)
        self.assertNotIn("[[A]]", out)


class RelatedIdsTests(unittest.TestCase):
    QUESTIONS = (
        question(1, "a", "vector index recall", "vector index recall"),
        question(2, "a", "vector index recall tuning", "vector index recall"),
        question(3, "b", "vector index latency", "vector index"),
        question(4, "b", "prompt injection defence", "attack"),
    )

    def test_uncurated_question_gets_computed_cross_topic_links(self):
        related = links.related_ids(list(self.QUESTIONS), {})
        self.assertEqual(related[1], [3, 4])

    def test_curated_entry_wins(self):
        self.assertEqual(links.related_ids(list(self.QUESTIONS), {1: [2]})[1], [2])

    def test_unknown_curated_id_fails(self):
        with self.assertRaises(SystemExit):
            links.related_ids(list(self.QUESTIONS), {1: [99]})


class CommittedBlocksTests(unittest.TestCase):
    def test_every_question_has_exactly_one_block(self):
        for q in all_questions(load_topics(REPO_ROOT)):
            self.assertEqual(q.body.count(links.START), 1, q.path)
            self.assertEqual(q.body.count("## Related Concepts"), 1, q.path)


if __name__ == "__main__":
    unittest.main()
