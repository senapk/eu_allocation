from __future__ import annotations

from pathlib import Path
import shutil
import tempfile
import unittest

from eu.config import init_project, load_project
from eu.pipeline import (
    allocate_reviewers,
    allocate_sessions,
    analyze_keywords,
    export_presented,
    import_reviewers,
    import_submissions,
    score_items,
)
from eu.validation import validate_project


ROOT = Path(__file__).resolve().parents[1]


class ReusablePipelineTest(unittest.TestCase):
    def test_init_project_creates_expected_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            created = init_project(tmp)
            project = load_project(tmp)
            self.assertTrue(created)
            self.assertEqual(project.llm.provider, "openai")
            self.assertEqual(project.path("runs_dir"), Path(tmp).resolve() / "runs")

    def test_minimal_project_pipeline_with_dry_run_provider(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp) / "minimal"
            shutil.copytree(ROOT / "examples" / "minimal", project_dir)
            project = load_project(project_dir)

            self.assertEqual(validate_project(project), [])
            self.assertTrue(import_submissions(project).exists())
            processed_reviewers, reviewers_config = import_reviewers(project)
            self.assertTrue(processed_reviewers.exists())
            self.assertTrue(reviewers_config.exists())
            self.assertEqual(analyze_keywords(project, dry_run=True, force=True), 3)
            self.assertEqual(score_items(project, "categories", dry_run=True, force=True), 3)
            self.assertEqual(score_items(project, "reviewers", dry_run=True, force=True), 3)
            self.assertTrue(allocate_reviewers(project).exists())
            self.assertTrue(allocate_sessions(project).exists())
            self.assertTrue(export_presented(project).exists())


if __name__ == "__main__":
    unittest.main()
