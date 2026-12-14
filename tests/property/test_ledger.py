"""The ledger of fixed errors and the test files must agree (human_study/qa/FIXED_ERRORS.json, tests/property/ledger.py).

Without this check the ledger can rot silently: a row says 'tested' while its test was renamed or deleted, or a test carries
the id of a row that does not exist. Both would make the count of covered errors in a report wrong.
"""
import os, sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger


@pytest.mark.data
def test_ledger_and_test_files_agree():
    bad = ledger.problems()
    assert not bad, bad[:20]


@pytest.mark.data
def test_every_row_has_a_final_word():
    rows = ledger.load()['rows']
    assert rows and all(r.get('status') in ledger.STATUS for r in rows)
    assert all(r.get('invariant') and r.get('source') for r in rows), 'a row lost its rule or its source'
