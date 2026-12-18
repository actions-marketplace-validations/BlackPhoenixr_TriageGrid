import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import parse_reports


class ParseReportsTests(unittest.TestCase):
    def test_normalize_error_removes_dynamic_values(self):
        message = (
            "TimeoutError: request 500 failed; "
            "timestamp=2026-12-15T13:20:18Z "
            "session_id=4e91ad52-9b11-4eb7-b19a-c62a4dc1fa44"
        )

        normalized = parse_reports.normalize_error(message)

        self.assertIn("TimeoutError", normalized)
        self.assertNotIn("500", normalized)
        self.assertNotIn("2026", normalized)
        self.assertNotIn("4e91ad52", normalized)

    def test_extract_junit_failures(self):
        root = ElementTree.fromstring(
            """
            <testsuite name="sample">
              <testcase name="test_checkout">
                <failure message="checkout failed">ConnectionResetError</failure>
              </testcase>
              <testcase name="test_health"><system-out>ok</system-out></testcase>
            </testsuite>
            """
        )

        failures = list(parse_reports.extract_junit_failures(root, "v1.2"))

        self.assertEqual(
            failures,
            [("test_checkout", "v1.2", "ConnectionResetError")],
        )

    def test_build_matrix_groups_shared_root_cause_across_versions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            report_dir = Path(temp_dir)
            for filename in ("v1.0.xml", "v1.1.xml"):
                suite = ElementTree.Element("testsuite")
                testcase = ElementTree.SubElement(suite, "testcase", name="test_login")
                failure = ElementTree.SubElement(testcase, "failure")
                failure.text = f"Timeout at {filename}"
                ElementTree.ElementTree(suite).write(
                    report_dir / filename,
                    encoding="utf-8",
                    xml_declaration=True,
                )

            groups = parse_reports.build_matrix(report_dir)
            matrix = parse_reports.render_markdown_table(groups)

        self.assertIn("| 2 | test_login |", matrix)
        self.assertIn("v1.0, v1.1", matrix)


if __name__ == "__main__":
    unittest.main()
