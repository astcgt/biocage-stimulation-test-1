#!/bin/bash
# one commit: the 21 set links leave the index, the paths tracked before the archive commits come back
P=/raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026; S=<scratch>
cd $P || exit 1
date '+START %F %T'
git diff --cached --quiet || { echo "REFUSED: the index holds staged changes of someone else"; git diff --cached --name-only | head; echo COMMIT_SWAP_END refused; exit 0; }
git rm --cached -q -- $(cat $S/sets.txt) || { echo "rm --cached failed"; git reset -q; echo COMMIT_SWAP_END failed; exit 0; }
git add --pathspec-from-file=$S/restore_paths.txt || { echo "add failed"; git reset -q; echo COMMIT_SWAP_END failed; exit 0; }
n=$(git diff --cached --name-only | wc -l); out=$(git diff --cached --name-only | grep -vcE '^human_study/al_v2/(physio_fric3|physio_fric3p|physio_fric4|physio_fric5|physio_fric5r|physio_relG|physio_relG_pl|physio_relGr|physio_rot|physio_rot_dyn|physio_rot_r2|physio_rot_split2|physio_rot_split3|physio_rot_split4|pilot_mu03|pilot_mu03G|pilot_mu03Gr|pilot_mu03Grdt|pilot_mu03GrN|pilot_mu03r|pilot_mu03rN)(/|$)')
echo "staged $n paths, outside the 21 sets: $out"; git diff --cached --stat | tail -1
if [ "$n" != 12399 ] || [ "$out" != 0 ]; then echo "REFUSED: the staged set is not the expected one"; git reset -q; echo COMMIT_SWAP_END refused; exit 0; fi
git commit -q -m "Main line: 21 archived sets are real folders on /raid again (small files; plot, restart and most model files stay links to their NAS copy; exchange done by the storage session 2026-12-30 07:53:52); the run records that were tracked before the archive commits are tracked again (12378 paths; 12372 with the content of that time, 6 preflight records of pilot_mu03G with their content of 2026-11-22); the 21 set links leave the tree"
rc=$?; echo "commit rc $rc"; git log --oneline -1 | cut -c1-80; git diff --cached --name-only | wc -l
date '+END %F %T'; echo "COMMIT_SWAP_END rc $rc"
