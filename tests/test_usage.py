import subprocess
import tempfile
import unittest
from pathlib import Path


class UsageTests(unittest.TestCase):
    def run_usage(self, *args):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(["envdoctor", *args], cwd=folder,
                                    capture_output=True, text=True)
            self.assertEqual(list(Path(folder).iterdir()), [])
            return result

    def test_unknown_flag_reports_usage_error(self):
        result = self.run_usage("check", "--not-an-option")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage:", result.stderr)
        self.assertIn("unrecognized arguments: --not-an-option", result.stderr)

    def test_missing_subcommand_reports_usage_error(self):
        result = self.run_usage()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage:", result.stderr)
        self.assertIn("arguments are required", result.stderr)

    def test_check_help_succeeds_without_files(self):
        result = self.run_usage("check", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.startswith("usage:"))
        self.assertIn("--example", result.stdout)
        self.assertEqual(result.stderr, "")
