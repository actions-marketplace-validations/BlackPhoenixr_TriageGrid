"""Parse JUnit XML reports and print a cross-version failure matrix."""

import argparse
import os
import re
import tempfile
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from io import StringIO
from pathlib import Path

MAX_ERROR_LENGTH = 100


def normalize_error(message):
    """Strip dynamic values from an error message so root causes group together."""
    normalized = message or ""

    patterns = (
        r"(?i)\b(?:timestamp|session(?:[_-]?id)?|retry|expected|actual|addr(?:ess)?|port)\s*[=:]\s*[^\s;,]+",
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
        r"\b0x[0-9a-fA-F]+\b",
        r"\bat\s+\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b",
        r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b",
        r"\bHTTP\s+\d+\b",
        r"\b\d+(?:\.\d+)?\b",
    )
    for pattern in patterns:
        normalized = re.sub(pattern, "", normalized)

    normalized = re.sub(r"(?<=[A-Za-z])=+", "=", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    normalized = re.sub(r" ([,.;:)])", r"\1", normalized)
    return normalized.strip(" ,;.")


def local_tag(element):
    """Return an XML tag without a namespace prefix."""
    return element.tag.rsplit("}", 1)[-1]


def extract_robot_failures(root, version):
    """Yield failures from a Robot Framework output.xml document."""
    for test in root.iter():
        if local_tag(test) != "test":
            continue

        for child in test:
            if local_tag(child) != "status":
                continue
            if child.get("status") == "FAIL":
                name = test.get("name", "<unnamed>")
                message = (child.text or "").strip()
                yield name, version, message
            break


def extract_junit_failures(root, version):
    """Yield failures from JUnit testsuite or testsuites XML."""
    for testcase in root.iter():
        if local_tag(testcase) != "testcase":
            continue

        outcome = None
        for child in testcase:
            if local_tag(child) in ("failure", "error"):
                outcome = child
                break
        if outcome is None:
            continue

        text = (outcome.text or "").strip()
        message = text or outcome.get("message") or ""
        yield testcase.get("name", "<unnamed>"), version, message.strip()


def extract_failures(report_path):
    """Yield (test name, version/environment, error message) for one report."""
    version = report_path.stem
    tree = ElementTree.parse(report_path)
    root = tree.getroot()

    if local_tag(root) == "robot":
        yield from extract_robot_failures(root, version)
    else:
        yield from extract_junit_failures(root, version)


def build_matrix(report_dir):
    """Aggregate failures by test name and normalized error."""
    groups = defaultdict(set)

    for report_path in sorted(report_dir.glob("*.xml")):
        for test_name, version, message in extract_failures(report_path):
            normalized_error = normalize_error(message)
            groups[(test_name, normalized_error)].add(version)

    return groups


def truncate(message, limit=MAX_ERROR_LENGTH):
    """Truncate an error message for a compact Markdown table."""
    if len(message) <= limit:
        return message
    return message[: limit - 3].rstrip() + "..."


def escape_markdown(value):
    """Escape Markdown-sensitive table characters."""
    return value.replace("|", "\\|").replace("\n", " ")


def render_markdown_table(groups):
    """Build grouped failures as Markdown, sorted by affected-version count."""
    output = StringIO()
    rows = sorted(
        groups.items(),
        key=lambda item: (-len(item[1]), item[0][0].lower(), item[0][1].lower()),
    )

    output.write(
        "| Count | Test Name | Normalized Error (truncated to 100 chars) | Affected Versions |\n"
    )
    output.write("|---:|---|---|---|\n")

    if not rows:
        output.write("| 0 | _No failures found_ | - | - |\n")
        return output.getvalue()

    for (test_name, normalized_error), versions in rows:
        count = len(versions)
        affected = ", ".join(sorted(versions))
        output.write(
            "| "
            f"{count} | "
            f"{escape_markdown(test_name)} | "
            f"{escape_markdown(truncate(normalized_error))} | "
            f"{escape_markdown(affected)} |\n"
        )
    return output.getvalue()


def print_markdown_table(groups):
    """Print the Markdown table to stdout."""
    table = render_markdown_table(groups)
    print(table, end="")
    return table


def append_to_step_summary(table):
    """Append the matrix and header to the GitHub Actions step summary."""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write("\n## 🚨 Cross-Version Failure Matrix\n\n")
        summary.write(table)
        if not table.endswith("\n"):
            summary.write("\n")


def write_matrix_output(table):
    """Expose the matrix file path to later composite-action steps."""
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return

    runner_temp = os.environ.get("RUNNER_TEMP")
    if not runner_temp:
        raise RuntimeError(
            "RUNNER_TEMP is required when writing a GitHub Actions output."
        )

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=runner_temp,
        prefix="triagegrid-",
        suffix=".md",
        delete=False,
    ) as matrix_file:
        matrix_file.write(table)

    with open(output_path, "a", encoding="utf-8") as output:
        output.write(f"matrix_path={matrix_file.name}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Build a cross-version failure matrix from JUnit XML reports."
    )
    parser.add_argument(
        "reports_dir",
        nargs="?",
        default="sample_reports",
        help="Directory containing JUnit XML reports.",
    )
    args = parser.parse_args()

    report_dir = Path(args.reports_dir)
    if not report_dir.is_dir():
        print(f"Report directory not found: {report_dir}")
        return

    groups = build_matrix(report_dir)
    table = print_markdown_table(groups)
    append_to_step_summary(table)
    write_matrix_output(table)


if __name__ == "__main__":
    main()
