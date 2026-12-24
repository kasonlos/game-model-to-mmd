from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from mmd_pipeline.cli import main
from mmd_pipeline.config import ConfigError, load_project
from mmd_pipeline.reports import summarize_report

ROOT = Path(__file__).resolve().parents[1]


class ConfigTests(unittest.TestCase):
    def test_example_profiles_are_valid(self):
        for rel in ("configs/project.example.json", "configs/hearthlorn.reference.json"):
            profile = load_project(ROOT / rel)
            self.assertTrue(profile.project_id)
            self.assertIn("validate_structure", profile.stages)
            self.assertEqual(profile.source_format, profile.source_format.strip())

    def test_bad_schema_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(json.dumps({"schema_version": "9", "project": {}}), encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_project(p)

    def test_unknown_stage_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(json.dumps({"schema_version": "1.0", "project": {"id": "x", "display_name": "X", "source_format": "fbx"}, "paths": {"tools": {"blender": "b", "mmd": "m", "python": "p"}}, "stages": ["magic"]}), encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_project(p)

    def test_cli_validate_plan(self):
        self.assertEqual(main(["validate-config", str(ROOT / "configs/project.example.json")]), 0)
        self.assertEqual(main(["plan", str(ROOT / "configs/project.example.json")]), 0)


class ReportTests(unittest.TestCase):
    def test_all_true(self):
        s = summarize_report({"checks": {"a": True, "b": True}, "all_checks_passed": True})
        self.assertTrue(s.all_passed)
        self.assertEqual((s.checks_passed, s.checks_total), (2, 2))

    def test_false_fails(self):
        s = summarize_report({"checks": {"a": True, "b": False}})
        self.assertFalse(s.all_passed)
        self.assertEqual(s.failed, ("b",))

    def test_explicit_native_failures(self):
        self.assertFalse(summarize_report({"checks": {"a": True}, "rc": 1, "missing": 2}).all_passed)
        self.assertTrue(summarize_report({"checks": {"a": True}, "rc": 0, "missing": 0}).all_passed)

    def test_empty_checks_not_pass(self):
        with self.assertRaises(ValueError):
            summarize_report({"checks": {}})
        with self.assertRaises(ValueError):
            summarize_report({})

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "report.json"
            p.write_text(json.dumps({"checks": {"a": False}}), encoding="utf-8")
            self.assertEqual(main(["inspect-report", str(p)]), 1)
            p.write_text(json.dumps({"checks": {"a": True}, "all_checks_passed": True}), encoding="utf-8")
            self.assertEqual(main(["inspect-report", str(p), "--json"]), 0)


if __name__ == "__main__":
    unittest.main()
