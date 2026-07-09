from pathlib import Path
import unittest


class PackagingTest(unittest.TestCase):
    def test_windows_build_script_contains_required_steps(self):
        script = Path("packaging/build_windows.bat").read_text(encoding="utf-8")

        self.assertIn("python -m venv .venv", script)
        self.assertIn("pip install -r requirements.txt", script)
        self.assertIn("pyinstaller", script)
        self.assertIn("--onedir", script)
        self.assertIn("--windowed", script)
        self.assertIn("--add-data \"config;config\"", script)
        self.assertIn("main.py", script)

    def test_packaging_readme_mentions_windows_output_folder(self):
        readme = Path("packaging/README.md").read_text(encoding="utf-8")

        self.assertIn("Windows", readme)
        self.assertIn("packaging\\build_windows.bat", readme)
        self.assertIn("dist", readme)


if __name__ == "__main__":
    unittest.main()
