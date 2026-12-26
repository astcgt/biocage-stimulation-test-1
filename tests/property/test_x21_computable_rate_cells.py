"""Capability registry: the cells that count designs without a verdict (DIV-03, DIV-07, DIV-04) follow the current verdict tables.

Standing rule behind these properties: a cell of the registry states what the result files give today. The scorecard marks a pass or partial
label as out of date when a component or an evidence file is newer; it never marks a fail label (a fail must not look better because it is
old). So a fail label whose criterion has become true stays wrong with no warning.

What went wrong (found 2026-12-26): the verdict chain of 2026-12-23 12:24 gave 142 of 149 designs a verdict (95.3 %, threshold 95 %), the
chain of 12:35 gave 143. The two DIV-03 cells were not recounted after either run and said "141 / 149, not met, one design short" until
2026-12-26.

Properties (data tests on the live files; no sandbox, the counting rule is restated here and is the registered one)
  1. The last count quoted in each DIV-03 cell equals (pass + grey + fail) / all designs of verdict_lists_merged.json.
  2. The state of each DIV-03 cell agrees with the threshold: under 95 % the state is fail; at 95 % or more it is not fail.
  3. The last count quoted in the DIV-07 cell equals (designs with an 8-cycle record whose class is a repeated-motion verdict or PASS) /
     (designs with an 8-cycle record) of comp_by_design_merged.json, and its state agrees with the threshold in the same way.

  4. DIV-04 (designs without a verdict are not concentrated in one class): the newest dated count file of ops/div04_bias.py was made from
     the current list of open designs; the cell is fail when that file names a class over the limit and is not fail otherwise; the last
     segment of the cell's text (segments are divided by the full-width bar) that names that file carries its open count and its limit.
     What went wrong (layer-B audit 2026-12-26b, D-20261226-50): the same two chain runs left 7 and then 6 open designs; the limit (2 x the
     overall share) fell under the share of one class; the cell stayed pass and was reconfirmed three times without a recount.

Not covered (named by the same audit, D-20261226-53): whether pass or partial is the right state above the threshold (open findings and
restrictions decide that; layer B reads it); the goal text, the scorecard and restriction texts that quote a count; the reading of the method
that this file restates (the grey zone counts as a verdict, the denominator of DIV-07 is the designs with an 8-cycle record: both are open in
PI pending item 100, and this test must change with the answer); the 95 % threshold is written here, not read from the registry. For DIV-04
the count file is trusted (its classes are not recomputed here); the per-class counts and the names of the classes over the limit in the
cell's text are not checked; which designs belong to the count (since 2026-12-26 the file leaves out the designs without a point in the
parameter table and names them: PI pending item 102) is taken from the file; a second chain run on the same day writes a count file of the same name, so the file name does not tell the
two apart. The file runs in the full layer-A check, not in the quick check of a commit.
"""
import json
import os
import re

P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(os.path.dirname(P), 'biocage-evo', 'results', 'method', 'split')
THRESHOLD = 0.95
CYCLIC = ('PASS', 'DESIGN/cyclic-ratcheting', 'DESIGN/cyclic-displacement-limit', 'DESIGN/cyclic-displacement-limit-lowerbound')


def cells():
    reg = json.load(open(os.path.join(P, 'human_study', 'platform_capabilities.json')))
    return {c['id']: c for c in reg['checks']}


def last_count(text, pattern):
    m = re.findall(pattern, text)
    assert m, 'the cell quotes no count'
    return int(m[-1][0]), int(m[-1][1])


def state_agrees(state, rate):
    return state == 'fail' if rate < THRESHOLD else state != 'fail'


def test_div03_cells_quote_the_current_count_and_state():
    lists = json.load(open(os.path.join(EV, 'verdict_lists_merged.json')))
    comp = json.load(open(os.path.join(EV, 'comp_by_design_merged.json')))
    total = len([p for p, v in comp.items() if isinstance(v, dict)])
    with_verdict = sum(len(lists.get(k, [])) for k in ('fail', 'grey', 'both'))
    assert with_verdict + len(lists.get('open', [])) == total
    c = cells()['DIV-03']
    for cfg in ('TIED', 'FRIC'):
        st = c['status'][cfg]
        assert last_count(st['value'], r'有判定(?:率)?\s*(\d+)\s*／\s*(\d+)') == (with_verdict, total), \
            f'DIV-03 [{cfg}] quotes an old count; the verdict lists give {with_verdict} / {total}'
        assert state_agrees(st['state'], with_verdict / total), \
            f'DIV-03 [{cfg}] is {st["state"]} at {with_verdict} / {total} = {with_verdict / total:.3f} (threshold {THRESHOLD})'


def test_div07_cell_quotes_the_current_count_and_state():
    comp = json.load(open(os.path.join(EV, 'comp_by_design_merged.json')))
    queued = {p: v for p, v in comp.items() if isinstance(v, dict) and ('cycles_8' in v or 'cycles_8_G' in v)}
    judged = [p for p, v in queued.items() if v.get('class') in CYCLIC]
    st = cells()['DIV-07']['status']['FRIC']
    assert last_count(st['value'], r'→\s*(\d+)\s*／\s*(\d+)\s*=') == (len(judged), len(queued)), \
        f'DIV-07 [FRIC] quotes an old count; the merged table gives {len(judged)} / {len(queued)}'
    assert state_agrees(st['state'], len(judged) / len(queued))


def test_div04_cell_follows_the_newest_count_of_the_current_open_list():
    import glob
    lists = json.load(open(os.path.join(EV, 'verdict_lists_merged.json')))
    files = sorted(glob.glob(os.path.join(EV, 'div04_noncomputable_bias_????????.json')))
    assert files, 'no dated count file of ops/div04_bias.py'
    newest = json.load(open(files[-1]))
    # 2026-12-26 (pending item 102, the implementer's choice until the PI answers): the count file classes the designs that have a point in the
    # parameter table; the open designs without a point (round-2 free-form designs) are named in left_out_open. Both lists together are the open list.
    assert sorted(newest['open'] + newest.get('left_out_open', [])) == sorted(lists['open']), \
        f'{os.path.basename(files[-1])} was made from another open list: run ops/div04_bias.py after the verdict chain and recount the cell'
    assert not set(newest['open']) & set(newest.get('left_out_open', [])) and not set(newest.get('left_out_open', [])) - set(newest.get('left_out', [])), \
        'the count file names a design both as classed and as left out'
    st = cells()['DIV-04']['status']['TIED']
    assert (st['state'] == 'fail') == bool(newest['any_over']), \
        f'DIV-04 [TIED] is {st["state"]} while the newest count names these classes over the limit: {newest["any_over"]}'
    segs = [x for x in st['value'].split('｜') if os.path.basename(files[-1]) in x]
    assert segs, 'the cell does not quote the newest count file'
    assert re.search(rf"open {len(newest['open'])}(?!\d)", segs[-1]) and re.search(rf"(?<![\d.]){newest['limit']:.3f}(?!\d)", segs[-1]), \
        'the last segment that names the newest count file does not carry its open count and its limit'


def test_state_rule_catches_the_miss_of_20261223():
    # the miss itself: a fail label at 142 / 149 and at 143 / 149 must be caught; the earlier 141 / 149 must not
    assert not state_agrees('fail', 142 / 149) and not state_agrees('fail', 143 / 149)
    assert state_agrees('fail', 141 / 149) and state_agrees('pass', 144 / 149) and state_agrees('partial', 144 / 149)
    assert not state_agrees('pass', 141 / 149)
