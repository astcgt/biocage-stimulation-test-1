# Property tests of the fixed errors

Every error that was found and fixed in this project is kept here as a test, so the same mistake cannot come back unnoticed.

- Ledger (one row per error, with its source, the general rule it broke, and the status of its test): `human_study/qa/FIXED_ERRORS.json`; readable summary `human_study/qa/FIXED_ERRORS.md`.
- Run everything: `python3 tests/property/run.py` (writes `human_study/qa/property_tests.json`). One file: `python3 tests/property/run.py tests/property/test_<name>.py`.
  Do not use `python -m pytest` on this server: the interpreter does not exit when numpy and hypothesis are both loaded.
- The quality check `scripts/8_audit/h37_qa_check.py` runs the suite in full mode as check R24 (every 6 h in the tmux session `biocage_qa`).
- Ledger tools: `python3 tests/property/ledger.py merge <result.json>` / `render` / `check`.

## What a test here is

1. **The real code.** The production function is executed from its source file. Scripts that do work when imported (most pipeline scripts) are never imported: `_harness.extract()` takes single functions out of the source text. No production file is edited for testing.
2. **A rule, not a replay.** The rule the error broke is checked on generated inputs (hypothesis), not only on the one case that went wrong.
3. **Proof that it bites.** Each rule is also run on a "buggy twin" that reproduces the original mistake and must fail there (`_harness.assert_catches`).
4. **Result-file checks** (`@pytest.mark.data`) apply a rule to today's result files (verdicts, classes, registry, documents).

The default settings are derandomised, so a failure is reproducible. `HYPOTHESIS_PROFILE=explore python3 tests/property/run.py` searches with random seeds and ten times the examples.

## When a new error is fixed

1. Add a row to the ledger (id, source, what was wrong, the general rule).
2. Write the rule as a function that takes the implementation as an argument; test the production code and a buggy twin.
3. Mark the test with `@pytest.mark.fe('<id>')`, set the row to `tested`, run `ledger.py render`.

If a property fails on production code, do not weaken it: mark it `xfail(strict=True, reason='NEW FINDING: ...')`, record it in the decision log, and fix the code under the usual impact check (`h33 impact <file>`).

## Rows that do not have a test yet

Rows on the design-verdict path are written first. Rows of peripheral programs (scheduler, watchdog, build helpers, figures) get their test
when their program is next changed: before editing a file, run `python3 tests/property/ledger.py pending <file name>` and write the
tests of the rows it lists in the same change (decision of 2026-12-08, following the PI's rule of 2026-11-22: full rigor on the verdict
path, a bounded effort elsewhere).
