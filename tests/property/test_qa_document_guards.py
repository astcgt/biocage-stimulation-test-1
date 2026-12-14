"""Document-consistency guards of the quality check (scripts/8_audit/h37_qa_check.py: r5_counts, r6_retracted, r12_file_index).

Fixed errors behind these properties (ledger rows of kind 'document'): a claim that had been withdrawn stayed in the capability
labels ('passes the mesh convergence'); design counts in the documents no longer matched the result files (26/17/13/15 stale;
72/14 said, 73/15 in the files); the file index listed paths that did not exist. The fix each time was a guard in h37. A guard is
code, so it gets the same treatment as any other code: these tests feed GENERATED documents to the production guard functions
(taken with extract(); the paths they read are redirected to a temporary directory) and require that the guard fires exactly
when the document is wrong. The 'data' tests then run the same guards on the real documents of today.
"""
import json, os, tempfile
import pytest
from hypothesis import given, settings, strategies as st
from _harness import P, E, extract, assert_catches

H37 = os.path.join(P, 'scripts', '8_audit', 'h37_qa_check.py')
CURRENT_DOCS = ('human_study/platform_capabilities.json', 'human_study/CAPABILITY_SCORECARD.md', 'human_study/PLATFORM_CAPABILITIES.md')
upper = st.text(alphabet='ABCDEFGHJKLMNPQRSTUVWXYZ', min_size=5, max_size=12)          # retracted phrases: upper case only
lower = st.text(alphabet='abcdefghijklmnopqrstuvwxyz \n', min_size=0, max_size=200)     # clean document text: never contains one


def guard(names, p_root, e_root):
    """The production guard functions, reading from p_root / e_root; returns (namespace, list of reported rows)."""
    rows = []
    def rep(cid, ok, msg, warn=False): rows.append((cid, 'PASS' if ok else ('WARN' if warn else 'FAIL'), msg))
    m = extract(H37, names, inject=dict(P=p_root, EV=e_root, QA=os.path.join(p_root, 'human_study', 'qa'), rep=rep))
    return m, rows


def write(root, rel, text):
    path = os.path.join(root, rel); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


# ---- retracted claims --------------------------------------------------------------------------------------------------------------
def retracted_status(check, phrases, docs):
    """Run a retracted-claim checker on generated documents; `check(p_root, e_root) -> 'PASS' | 'FAIL'`."""
    with tempfile.TemporaryDirectory() as tmp:
        p_root, e_root = os.path.join(tmp, 'P'), os.path.join(tmp, 'E')
        write(p_root, 'human_study/qa/RETRACTED.json', json.dumps(dict(items=[dict(id=f'RT-{i}', retracted_on='x', phrases=[ph]) for i, ph in enumerate(phrases)])))
        for rel, text in docs.items(): write(p_root if not rel.startswith('E:') else e_root, rel.replace('E:', ''), text)
        return check(p_root, e_root)


def production_r6(p_root, e_root):
    m, rows = guard(['r6_retracted'], p_root, e_root); m.r6_retracted(); return rows[-1][1]


def prop_retracted_phrase_is_flagged(check, phrases, texts, dirty_doc, dirty_phrase):
    docs = dict(zip(CURRENT_DOCS + ('E:docs/PLAN.md',), texts))
    assert retracted_status(check, phrases, docs) == 'PASS', 'clean current documents were flagged'
    if dirty_doc is not None:
        k = list(docs)[dirty_doc]; docs[k] = docs[k][:len(docs[k]) // 2] + phrases[dirty_phrase] + docs[k][len(docs[k]) // 2:]
        assert retracted_status(check, phrases, docs) == 'FAIL', f'a withdrawn claim in {k} was not flagged'


@pytest.mark.fe('GUARD-R6')
@settings(max_examples=60)
@given(phrases=st.lists(upper, min_size=1, max_size=4, unique=True), texts=st.lists(lower, min_size=4, max_size=4), data=st.data())
def test_withdrawn_claim_in_a_current_document_is_always_flagged(phrases, texts, data):
    prop_retracted_phrase_is_flagged(production_r6, phrases, texts, data.draw(st.integers(0, 3)), data.draw(st.integers(0, len(phrases) - 1)))


def test_retracted_property_catches_a_guard_that_reads_only_the_labels():
    def twin_first_doc_only(p_root, e_root):                      # the state before the guard covered every current document
        reg = json.load(open(os.path.join(p_root, 'human_study/qa/RETRACTED.json')))['items']
        txt = open(os.path.join(p_root, CURRENT_DOCS[0])).read()
        return 'FAIL' if any(ph in txt for it in reg for ph in it['phrases']) else 'PASS'
    assert_catches(prop_retracted_phrase_is_flagged, twin_first_doc_only, ['WITHDRAWN'], ['a', 'b', 'c', 'd'], 1, 0)
    assert_catches(prop_retracted_phrase_is_flagged, lambda p, e: 'PASS', ['WITHDRAWN'], ['a', 'b', 'c', 'd'], 0, 0)


@pytest.mark.data
@pytest.mark.fe('GUARD-R6')
def test_no_withdrawn_claim_in_todays_documents():
    m, rows = guard(['r6_retracted'], P, E); m.r6_retracted()
    assert rows[-1][1] == 'PASS', rows[-1][2]


# ---- design counts written in documents --------------------------------------------------------------------------------------------
def counts_status(check, n_shear, n_tied_shear, written):
    """Result files with n_shear designs flagged for interface shear (n_tied_shear of them tied passes); the decision log says `written`."""
    with tempfile.TemporaryDirectory() as tmp:
        p_root, e_root = os.path.join(tmp, 'P'), os.path.join(tmp, 'E')
        designs = [f'p{i:03d}' for i in range(n_shear)]
        write(e_root, 'results/method/split/verdict_classes_merged.json', json.dumps(dict(classes={}, shear_check_exceeded=designs, friction_check_exceeded=[])))
        write(e_root, 'results/method/split/comp_by_design_merged.json', json.dumps({d: dict(gates=dict(tied_screening=dict(verdict='pass' if i < n_tied_shear else 'fail'))) for i, d in enumerate(designs)}))
        write(p_root, 'human_study/DECISIONS.md', ''.join(f'old entry: interface-shear {w}\n' for w in written))
        return check(p_root, e_root)


def production_r5(p_root, e_root):
    m, rows = guard(['r5_counts'], p_root, e_root); m.r5_counts(); return rows[-1][1]


def prop_last_written_count_must_equal_the_result(check, n_shear, n_tied_shear, written):
    expect = 'PASS' if (not written or written[-1] in (n_shear, n_tied_shear)) else 'FAIL'
    assert counts_status(check, n_shear, n_tied_shear, written) == expect, f'counts {written} against result {n_shear} / {n_tied_shear}'


@pytest.mark.fe('GUARD-R5')
@settings(max_examples=60)
@given(n=st.integers(0, 60), data=st.data(), written=st.lists(st.integers(0, 70), max_size=4))
def test_stale_count_in_the_decision_log_is_always_flagged(n, data, written):
    prop_last_written_count_must_equal_the_result(production_r5, n, data.draw(st.integers(0, n)), written)


def test_count_property_catches_a_guard_that_accepts_any_earlier_count():
    def twin_any_occurrence(p_root, e_root):                      # accepts the document when ANY older line still has the right number
        n = len(json.load(open(os.path.join(e_root, 'results/method/split/verdict_classes_merged.json')))['shear_check_exceeded'])
        txt = open(os.path.join(p_root, 'human_study/DECISIONS.md')).read()
        return 'PASS' if f'interface-shear {n}\n' in txt or 'interface-shear' not in txt else 'FAIL'
    assert_catches(prop_last_written_count_must_equal_the_result, twin_any_occurrence, 15, 14, [15, 13])


@pytest.mark.data
@pytest.mark.fe('GUARD-R5')
def test_counts_in_todays_documents_equal_the_result_files():
    m, rows = guard(['r5_counts'], P, E); m.r5_counts()
    assert rows[-1][1] == 'PASS', rows[-1][2]


# ---- file index --------------------------------------------------------------------------------------------------------------------
name = st.text(alphabet='abcdefghijklmnopqrstuvwxyz_', min_size=3, max_size=10)


def index_status(check, present, absent):
    with tempfile.TemporaryDirectory() as tmp:
        p_root = os.path.join(tmp, 'P')
        for n in present: write(p_root, f'human_study/{n}.md', 'x')
        write(p_root, 'human_study/FILE_INDEX.md', ''.join(f'- `human_study/{n}.md` something\n' for n in list(present) + list(absent)))
        return check(p_root, os.path.join(tmp, 'E'))


def production_r12(p_root, e_root):
    m, rows = guard(['r12_file_index'], p_root, e_root); m.r12_file_index(); return rows[-1][1]


def prop_index_fails_exactly_when_a_listed_file_is_missing(check, present, absent):
    assert index_status(check, present, absent) == ('FAIL' if absent else 'PASS')


@pytest.mark.fe('GUARD-R12')
@settings(max_examples=60)
@given(names=st.lists(name, min_size=1, max_size=8, unique=True), data=st.data())
def test_file_index_flags_every_missing_path(names, data):
    k = data.draw(st.integers(0, len(names)))
    prop_index_fails_exactly_when_a_listed_file_is_missing(production_r12, names[:k], [n for n in names[k:] if n != 'FILE_INDEX'])


def test_index_property_catches_an_index_nobody_checks():
    assert_catches(prop_index_fails_exactly_when_a_listed_file_is_missing, lambda p, e: 'PASS', ['kept'], ['moved_away'])


@pytest.mark.data
@pytest.mark.fe('GUARD-R12')
def test_every_path_in_todays_file_index_exists():
    m, rows = guard(['r12_file_index'], P, E); m.r12_file_index()
    assert rows[-1][1] == 'PASS', rows[-1][2]
