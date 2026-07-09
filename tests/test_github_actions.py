from pathlib import Path
import unittest


class GitHubActionsTest(unittest.TestCase):
    def test_ci_workflow_runs_tests_and_windows_build(self):
        workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")

        self.assertIn("python -m unittest discover -s tests -v", workflow)
        self.assertIn("windows-latest", workflow)
        self.assertIn("packaging\\build_windows.bat", workflow)
        self.assertIn("actions/upload-artifact", workflow)


if __name__ == "__main__":
    unittest.main()
