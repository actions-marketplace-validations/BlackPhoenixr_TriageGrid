# TriageGrid

[![CI](https://github.com/BlackPhoenixr/TriageGrid/actions/workflows/ci.yml/badge.svg)](https://github.com/BlackPhoenixr/TriageGrid/actions/workflows/ci.yml)
[![License](https://img.shields.io/github/license/BlackPhoenixr/TriageGrid)](LICENSE)

**TriageGrid turns JUnit XML and Robot Framework reports into one cross-version failure matrix in your GitHub Job Summary.**

**Problem:** failures are scattered across versions and test reports, making repeated root causes difficult to spot.  
**Solution:** TriageGrid normalizes and groups failures by test and affected version, then publishes a compact matrix beside your pipeline results.

![TriageGrid sample failure matrix](docs/matrix.png)

## Supported Formats

- JUnit XML (`<testsuite>` and `<testsuites>`)
- Robot Framework (`output.xml`)

## Usage

Run TriageGrid after your test reports have been produced:

```yaml
name: Test

on:
  push:
  pull_request:

permissions:
  contents: read
  pull-requests: write

jobs:
  test-and-report:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Generate failure matrix
        uses: BlackPhoenixr/TriageGrid@v1
        with:
          reports-dir: test-results
          comment-on-pr: true
```

Set `reports-dir` to the directory containing your XML reports; it defaults to `sample_reports`.

## Inputs

| Input | Required | Default | Description |
|---|:---:|---|---|
| `reports-dir` | No | `sample_reports` | Directory containing JUnit XML or Robot Framework `output.xml` reports. |
| `comment-on-pr` | No | `false` | Post or update a pull request comment with the failure matrix. |

Pull request comments require `pull-requests: write`; the matrix is always appended to the GitHub Job Summary.

## Outputs

| Output | Description |
|---|---|
| `matrix_path` | Internal temporary file path for the generated Markdown matrix, exposed to later composite-action steps. It is not declared as a public action output. |

## License

This project is licensed under the MIT License.
