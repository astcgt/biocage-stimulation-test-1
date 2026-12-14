"""pytest configuration of the property tests. See _harness.py for the method and README.md for how to run them."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hypothesis import HealthCheck, settings

# 'qa' (default, used by h37): derandomised, so the same code always gives the same result and a failure is reproducible.
# 'explore': random seeds and more examples, for hunting new counter-examples by hand (HYPOTHESIS_PROFILE=explore).
settings.register_profile('qa', derandomize=True, max_examples=200, deadline=None, database=None,
                          suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
settings.register_profile('explore', max_examples=2000, deadline=None, database=None,
                          suppress_health_check=[HealthCheck.too_slow, HealthCheck.function_scoped_fixture])
settings.load_profile(os.environ.get('HYPOTHESIS_PROFILE', 'qa'))


def pytest_configure(config):
    config.addinivalue_line('markers', 'data: invariant checked on the existing result files (not on generated inputs)')
    config.addinivalue_line('markers', 'fe(id): ledger id of the fixed error this test comes from (human_study/qa/FIXED_ERRORS.json)')
