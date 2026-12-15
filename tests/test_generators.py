"""Tests for the index and knowledge-graph generators.

The freshness tests run each generator against the real repository, so stale
committed output fails here as well as in the validate job.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"


def run_script(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class CommittedOutputTests(unittest.TestCase):
    def assert_passes(self, script: str, *args: str) -> None:
        result = run_script(script, *args)
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)

    def test_content_validation(self):
        self.assert_passes("validate_content.py", "--quiet")

    def test_indexes_are_fresh(self):
        self.assert_passes("generate_indexes.py", "--check")

    def test_knowledge_graph_is_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            built = Path(tmp) / "index.html"
            self.assert_passes("build_knowledge_graph.py", "--output", str(built))
            committed = REPO_ROOT / "docs" / "index.html"
            # Not assertEqual: a failure would print two whole HTML pages.
            same = built.read_text(encoding="utf-8") == committed.read_text(encoding="utf-8")
            self.assertTrue(same, "docs/index.html is stale, run scripts/build_knowledge_graph.py")


if __name__ == "__main__":
    unittest.main()
