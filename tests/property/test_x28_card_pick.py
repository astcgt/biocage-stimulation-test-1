"""Card choice of the relay lanes: a card query that fails never makes a card free, and GPU 3 is out of the order.

Rule behind these properties (../biocage-evo/results/method/e10/CYC24_PREREGISTRATION.md, amendment 5 point 4, 2026-12-31; CYC24R_PREREGISTRATION.md,
start condition 5)
  The lane programs took the empty answer of `nvidia-smi --query-compute-apps` as "no process on the card". A card whose query fails gives the
  same empty answer, so a faulty card was the first "idle" card of the order, and the last start of a leg would have gone to it.
  Now: a card counts only when both queries end without an error and the card's own two numbers can be read.

How the production code is reached
  The functions between `ask()` and `seen()` are cut out of the lane program as text and run in bash, with a stand-in `nvidia-smi` as the first
  program of PATH. The real nvidia-smi is never called (PATH holds the stand-in folder first, and every call is written to a list).
Not covered: a query process that cannot be ended (state D); then the lane waits for it.
"""
import os, re, stat, subprocess
import pytest
from _harness import E, git_source, assert_catches

LANES = [f for f in ('cyc24_lane.sh', 'cyc24r_lane.sh') if os.path.exists(os.path.join(E, 'ops', f))]
STUB = r'''#!/bin/bash
# stand-in: answers from <dir>/card_<n>: line 1 = the compute processes, line 2 = "utilisation, memory", line 3 = exit code of the queries
echo "$*" >> DIR/calls; c=""; while [ $# -gt 0 ]; do [ "$1" = -i ] && c=$2; case "$1" in --query-compute-apps*) w=1;; --query-gpu*) w=2;; esac; shift; done
[ -f DIR/card_$c ] || exit 6
sed -n "${w}p" DIR/card_$c | grep . ; exit $(sed -n 3p DIR/card_$c)
'''


def pick(src, tmp, cards, before=None, other_card=None):
    """the choice of the lane text `src` with the cards {number: (processes, 'util, memory', exit code)}; before = the card of the segment before, other_card = the card the other lane holds"""
    d = str(tmp); g = os.path.join(d, 'g'); b = os.path.join(d, 'bin'); os.makedirs(g, exist_ok=True); os.makedirs(b, exist_ok=True)
    f = os.path.join(b, 'nvidia-smi'); open(f, 'w').write(STUB.replace('DIR', d)); os.chmod(f, os.stat(f).st_mode | stat.S_IXUSR)
    for c, (a, n, rc) in cards.items(): open(os.path.join(d, 'card_%d' % c), 'w').write('%s\n%s\n%d\n' % (a, n, rc))
    body = src[re.search(r'^(ask|idle)\(\)', src, flags=re.M).start():re.search(r'^seen\(\)', src, flags=re.M).start()]
    own, p, other = ('cyc24r_gpu_p110', 'p110', 'p094') if 'cyc24r_gpu_$p' in src else ('cyc24_gpu_p094', 'p094', 'p110')
    if before: open(os.path.join(g, own), 'w').write(str(before))
    if other_card: open(os.path.join(g, 'cyc24_gpu_' + other), 'w').write(str(other_card))
    r = subprocess.run(['bash', '-c', 'DRY=""; G="%s"; p=%s; other=%s\n%s\npick write' % (g, p, other, body)], capture_output=True, text=True, env=dict(os.environ, PATH=b + ':' + os.environ['PATH']))
    assert os.path.exists(os.path.join(d, 'calls')), 'the stand-in was not asked'
    return r.stdout.strip()


FREE = ('', '0, 4', 0); BUSY = ('4711', '90, 30000', 0); SHARED = ('4711', '10, 9000', 0); FAILED = ('', '', 9); ERR_TEXT = ('', '[Unknown Error], [Unknown Error]', 0); LISTFAIL = ('', '0, 4', 15)
CASES = {
    'every query fails: nothing is chosen': ({c: FAILED for c in range(7)}, None, ''),
    'no card is there': ({0: BUSY}, None, ''),
    'GPU 3 alone is free: nothing is chosen': ({3: FREE, **{c: BUSY for c in (0, 1, 2, 4, 5, 6)}}, None, ''),
    'GPU 3 in the card file: it is not kept': ({3: FREE, 5: FREE}, 3, '5 idle'),
    'the first card fails, the next answers': ({5: FAILED, 4: FREE}, None, '4 idle'),
    'the card answers with an error text and exit 0': ({5: ERR_TEXT, 4: ERR_TEXT, 1: FREE}, None, '1 idle'),
    'the process list fails, the numbers are fine': ({5: LISTFAIL, 6: FREE}, None, '6 idle'),
    'the card of the segment before comes first': ({5: FREE, 6: FREE}, 6, '6 idle'),
    'the card of the segment before is gone (numbers moved)': ({5: FREE}, 6, '5 idle'),
    'no free card, one under the limits': ({5: BUSY, 4: SHARED}, None, '4 light'),
    '0 and 2 are never chosen': ({0: FREE, 2: FREE, 5: BUSY}, None, ''),
}


def prop(src, tmp, name):
    cards, before, want = CASES[name]
    assert pick(src, tmp, cards, before) == want, name


@pytest.mark.parametrize('lane', LANES)
@pytest.mark.parametrize('name', CASES)
def test_card_choice(lane, name, tmp_path):
    prop(open(os.path.join(E, 'ops', lane)).read(), tmp_path, name)


@pytest.mark.parametrize('lane', LANES)
def test_the_card_of_the_other_lane_is_left_alone(lane, tmp_path):
    src = open(os.path.join(E, 'ops', lane)).read(); assert pick(src, tmp_path, {5: FREE, 4: FREE}, None, 5) == '4 idle'


@pytest.mark.parametrize('name', ['every query fails: nothing is chosen', 'the first card fails, the next answers', 'GPU 3 in the card file: it is not kept'])
def test_the_property_catches_the_lane_before_the_change(name, tmp_path):
    old = git_source(E, '842b7b3', 'ops/cyc24_lane.sh')
    if old is None: pytest.skip('the earlier program is not in the history')
    assert_catches(prop, old, tmp_path, name)


@pytest.mark.parametrize('lane', LANES)
def test_every_card_query_of_the_lane_goes_through_the_guarded_call(lane):
    code = '\n'.join(l for l in open(os.path.join(E, 'ops', lane)).read().splitlines() if not l.lstrip().startswith('#'))
    assert len(re.findall(r'\bnvidia-smi\b', code)) == 1 and 'timeout -k 5 60 nvidia-smi' in code
