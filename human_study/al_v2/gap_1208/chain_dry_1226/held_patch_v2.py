import sys
p = sys.argv[1]; s = open(p).read()
A = (" The round-2 mirror\n# (ops/r2_chain_mirror.py) must set HELD_PREFIX to () in its copy; the mirror built 2026-12-25 holds the program as it was.\n"
     "# By the first part of the set name (not by 'r2' anywhere in it: physio_rot_r2 is an archive set).\n"
     "HELD_PREFIX = ('r2_', 'pilot_mu03_r2')\n")
B = ("\n# The hold is in force only while no round-2 set is among SETS. A chain that is told to read round-2 sets (the round-2 mirror adds them to SETS;\n"
     "# a decision of item 98 would do the same here) scans their folders as every other set, with no further line to change. The first form\n"
     "# (2026-12-26 03:37, a fixed hold) would have left such a chain with rows of round-2 designs that are not pooled with their archive twins and\n"
     "# have no design features, without any error (layer-B audit D-20261226-27). The mirror built 2026-12-25 holds the program as it was.\n"
     "# By the first part of the set name (not by 'r2' anywhere in it: physio_rot_r2 is an archive set).\n"
     "R2_PREFIX = ('r2_', 'pilot_mu03_r2')\n"
     "HELD_PREFIX = () if any(s.startswith(R2_PREFIX) for s in SETS) else R2_PREFIX\n")
assert s.count(A) == 1, s.count(A)
open(p, 'w').write(s.replace(A, B)); print('patched', p)
