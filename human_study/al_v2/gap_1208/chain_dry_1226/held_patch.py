import sys
p = sys.argv[1]; s = open(p).read()
A = "sig, feat = {}, {}\nfor f in sorted(glob.glob(R + '*/p*/case.json')):\n    if not valid(f) or 'degr' in f: continue        # degr* rescale E_soft on purpose\n"
B = ("# Run sets held out of the record (2026-12-26): the folders of round 2 of the design evolution. Whether their designs enter this record is PI pending\n"
     "# item 98 (not decided). Without this line a round-2 replicate of an archive design entered on the archive design's evidence (p158 = p122,\n"
     "# p159 = p086 = p100 = p142: two new rows and four changed 'duplicates' fields in a chain run of 2026-12-26 in a copied tree). The round-2 mirror\n"
     "# (ops/r2_chain_mirror.py) must set HELD_PREFIX to () in its copy; the mirror built 2026-12-25 holds the program as it was.\n"
     "# By the first part of the set name (not by 'r2' anywhere in it: physio_rot_r2 is an archive set).\n"
     "HELD_PREFIX = ('r2_', 'pilot_mu03_r2')\n"
     "HELD_SETS = lambda f: f[len(R):].split('/')[0].startswith(HELD_PREFIX)\n"
     "sig, feat = {}, {}\nfor f in sorted(glob.glob(R + '*/p*/case.json')):\n    if HELD_SETS(f) or not valid(f) or 'degr' in f: continue        # degr* rescale E_soft on purpose\n")
C = "    q = pid(f)\n    if not q or q in feat or not valid(f): continue\n"
Dn = "    q = pid(f)\n    if not q or q in feat or HELD_SETS(f) or not valid(f): continue\n"
assert s.count(A) == 1 and s.count(C) == 1, (s.count(A), s.count(C))
open(p, 'w').write(s.replace(A, B).replace(C, Dn)); print('patched', p)
