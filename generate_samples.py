"""Generate realistic JUnit XML reports for the CI failure matrix demo."""

import xml.etree.ElementTree as ElementTree
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent / "sample_reports"
LOGIN_TIMEOUT_MESSAGE = "TimeoutError: login request timed out"


def failure(testcase, message, text):
    """Add a failure element to a testcase."""
    ElementTree.SubElement(testcase, "failure", message=message, type="AssertionError")
    failure_element = testcase[-1]
    failure_element.text = text


def error(testcase, message, text):
    """Add an error element to a testcase."""
    ElementTree.SubElement(testcase, "error", message=message, type="Error")
    error_element = testcase[-1]
    error_element.text = text


def add_testcase(suite, name, classname="ci.smoke"):
    """Create a testcase and optionally attach an outcome."""
    testcase = ElementTree.SubElement(
        suite,
        "testcase",
        classname=classname,
        name=name,
        time="0.125",
    )
    return testcase


def write_report(filename, failures):
    """Write one JUnit report containing passes and the requested failures."""
    suite = ElementTree.Element("testsuite", name="CI Smoke Suite")
    suite.set("tests", str(3 + len(failures)))
    suite.set("failures", str(sum(1 for _ in failures)))

    for name in ("test_health_check", "test_register_user", "test_search_products"):
        add_testcase(suite, name)

    for failure_spec in failures:
        testcase = add_testcase(suite, failure_spec["name"])
        if failure_spec["kind"] == "failure":
            failure(testcase, failure_spec["message"], failure_spec["text"])
        else:
            error(testcase, failure_spec["message"], failure_spec["text"])

    tree = ElementTree.ElementTree(suite)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    tree.write(REPORT_DIR / filename, encoding="utf-8", xml_declaration=True)


def write_robot_report(filename):
    """Write a Robot Framework output.xml report with passes and failures."""
    robot = ElementTree.Element("robot", generator="Robot 7.1")
    suite = ElementTree.SubElement(robot, "suite", name="CI Robot Suite")

    for name, status, message in (
        ("test_robot_login", "PASS", ""),
        (
            "test_login_timeout",
            "FAIL",
            LOGIN_TIMEOUT_MESSAGE + "; "
            "timestamp=2026-12-15T13:20:18Z "
            "session_id=4e91ad52-9b11-4eb7-b19a-c62a4dc1fa44",
        ),
        (
            "test_robot_element_missing",
            "FAIL",
            "ElementNotFoundError: required checkout button was not present "
            "after 15 seconds",
        ),
    ):
        testcase = ElementTree.SubElement(suite, "test", name=name)
        status_element = ElementTree.SubElement(testcase, "status", status=status)
        if message:
            status_element.text = message

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    tree = ElementTree.ElementTree(robot)
    tree.write(REPORT_DIR / filename, encoding="utf-8", xml_declaration=True)


def main():
    write_report(
        "v1.0_chrome.xml",
        [
            {
                "name": "test_login_timeout",
                "kind": "error",
                "message": LOGIN_TIMEOUT_MESSAGE,
                "text": (
                    LOGIN_TIMEOUT_MESSAGE + "; "
                    "timestamp=2026-12-15T08:14:22Z "
                    "session_id=550e8400-e29b-41d4-a716-446655440001"
                ),
            }
        ],
    )

    write_report(
        "v1.1_chrome.xml",
        [
            {
                "name": "test_login_timeout",
                "kind": "error",
                "message": LOGIN_TIMEOUT_MESSAGE,
                "text": (
                    LOGIN_TIMEOUT_MESSAGE + "; "
                    "timestamp=2026-12-15T09:31:45Z "
                    "session_id=7f21b4ae-31aa-4db1-8ac8-a0d7bf9f8c22"
                ),
            },
            {
                "name": "test_checkout_500",
                "kind": "error",
                "message": "ConnectionResetError: checkout upstream reset",
                "text": (
                    "ConnectionResetError: upstream connection reset "
                    "while checking out; HTTP 500; retry=3 "
                    "addr=0x7fff5fbff6c0"
                ),
            },
        ],
    )

    write_report(
        "v1.1_firefox.xml",
        [
            {
                "name": "test_ui_render",
                "kind": "failure",
                "message": "AssertionError: rendered panel count mismatch",
                "text": (
                    "AssertionError: rendered panel count mismatch; "
                    "expected=6 actual=5 at 2026-12-15T11:05:03Z"
                ),
            }
        ],
    )

    write_report(
        "v1.2_chrome.xml",
        [
            {
                "name": "test_login_timeout",
                "kind": "error",
                "message": LOGIN_TIMEOUT_MESSAGE,
                "text": (
                    LOGIN_TIMEOUT_MESSAGE + "; "
                    "timestamp=2026-12-15T12:48:10Z "
                    "session_id=d3b07384-d9a0-4e0a-86b5-7a74f19d8abc"
                ),
            },
            {
                "name": "test_checkout_500",
                "kind": "error",
                "message": "ConnectionResetError: checkout upstream reset",
                "text": (
                    "ConnectionResetError: upstream connection reset "
                    "while checking out; HTTP 500; retry=3 "
                    "addr=0x7fff8a61b420"
                ),
            },
        ],
    )

    write_robot_report("v1.2_robot.xml")

    print(f"Generated JUnit and Robot Framework reports in {REPORT_DIR}")


if __name__ == "__main__":
    main()
