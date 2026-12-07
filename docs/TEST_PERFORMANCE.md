# Test and CI performance

The quality gate runs the whole suite with coverage, and the CI matrix repeats it per Python version. This page records
what the suite costs and how the gate got faster, so a slowdown shows up in review.

## Baseline (serial, measured on the maintainer's Apple Silicon Mac, 10 cores)

| Run | Wall time | Result |
|---|---|---|
| `pytest -q` (serial) | 393 s | 12,272 passed, 3 skipped |
| `pytest --cov --cov-branch --cov-fail-under=100` (serial, the gate) | about 415 s | 100% |

The slowest single tests take 24 to 25 seconds (the evaluation runtime's judge and failure tests) and the cover builder
takes 3 to 7 seconds each. Most of the time is spread across thousands of small tests, which is why parallel workers help.

## What changed

- `pytest-xdist` is in the test extra, and the CI test job runs `pytest --cov --cov-branch --cov-fail-under=100 -n auto`.
- With eight workers, the gate takes about 154 s (100% coverage, 12,272 passed), against about 415 s serially.
- Eleven publishing tests failed only under parallel runs, because pypdf 7 compares the `jbig2dec` path it found when its
  `filters` module was first imported with the default configuration. That module was imported lazily, which could happen
  inside a test that narrows `PATH`. `tests/conftest.py` now imports `pypdf.filters` before any test runs.
- uv's cache is on (`enable-cache: true`, keyed on `uv.lock`) in the Python matrix, the toolchain, integration and
  provenance jobs and the workflow checks; the `toolchain-music` job turns it off.
- The `kubernetes` job builds the image with BuildKit and the GitHub Actions layer cache, except its `runtime` stage,
  which is rebuilt every time so its `apt-get upgrade` picks up the fixes Debian has published since.
- A path filter (the `changes` job) skips the jobs that build, test or package the code when only `docs/`, Markdown files
  or `changelog.d/` change. The Python matrix is not among them: it holds the docs tests, so it still runs on every change.

## Still to do

Sharding by test file or by marker, fixtures that reuse LaTeX and `kubectl` output across tests, and a way for a
docs-only change to run only the docs tests instead of the whole Python matrix. Each is measured before it is adopted.
