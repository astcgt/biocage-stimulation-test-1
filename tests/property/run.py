"""Run the property tests and write the summary that the quality check h37 (R24) reads.

usage: python3 tests/property/run.py [pytest arguments, e.g. -k eval_state or a test file]
output: human_study/qa/property_tests.json (only when the whole suite is run, i.e. without extra arguments)

Use this runner, not `python -m pytest`, on this server: with numpy and hypothesis both loaded the Python interpreter does not
finish its shutdown (it waits on a lock after pytest has already printed its result; measured 2026-12-07, numpy 2.2.6,
hypothesis 6.122.3). The runner therefore leaves with os._exit once pytest has reported. Math libraries are limited to one
thread: the tests are small, and the account's CPU quota is shared with the running simulations.
"""
import json, os, sys, time

for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(k, '1')
import pytest

HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(os.path.dirname(HERE))


class Count:
    def __init__(self): self.n = dict(passed=0, failed=0, skipped=0, xfailed=0, xpassed=0, error=0); self.bad = []; self.collected = 0

    def pytest_collection_modifyitems(self, items): self.collected = len(items)

    def pytest_runtest_logreport(self, report):
        if report.when == 'call':
            if hasattr(report, 'wasxfail'): self.n['xfailed' if report.skipped else 'xpassed'] += 1
            elif report.passed: self.n['passed'] += 1
            elif report.failed: self.n['failed'] += 1; self.bad.append(report.nodeid)
            elif report.skipped: self.n['skipped'] += 1          # pytest.skip() called inside the test body (audit 2026-12-08)
        elif report.failed: self.n['error'] += 1; self.bad.append(report.nodeid + ' (' + report.when + ')')
        elif report.skipped and report.when == 'setup':
            self.n['xfailed' if hasattr(report, 'wasxfail') else 'skipped'] += 1

    def pytest_collectreport(self, report):
        if report.failed: self.n['error'] += 1; self.bad.append(str(report.nodeid) + ' (collection)')


# 2026-12-14: the jaxtyping plugin (auto-loaded from the user site-packages) imports torch; with busy GPUs the process then hung at exit
# after all tests had passed (64 threads in futex wait). No test uses jaxtyping, so the plugin is switched off.
def main(argv):
    c = Count(); full = not argv
    rc = int(pytest.main(['-q', '-p', 'no:cacheprovider', '-p', 'no:jaxtyping', '--rootdir', HERE] + (argv or [HERE]), plugins=[c]))
    if full:
        out = dict(time=time.strftime('%Y-%m-%dT%H:%M'), exit_code=rc, collected=c.collected, **c.n, not_passing=c.bad,
                   profile=os.environ.get('HYPOTHESIS_PROFILE', 'qa'))
        json.dump(out, open(os.path.join(P, 'human_study', 'qa', 'property_tests.json'), 'w'), indent=1, ensure_ascii=False)
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(rc)


if __name__ == '__main__':
    main(sys.argv[1:])
