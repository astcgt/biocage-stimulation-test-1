# Tied-stage smoke run of smoke_A (written 2026-12-12 13:1x, BEFORE the 13:18 launch)

Platform check, not a design conclusion; no pre-registration (it produces no design verdict). The sets smoke_tiedP / smoke_tiedS are in no list of the verdict chain.

What runs: smoke_A (axial_mix, E_hard 600, E_soft 6, theta 0.3) at 0.8 mm (p901) and 0.5 mm (p902):
1. tied_prerun (moment-control, as physio_v3) built by `h63 build-tied --stage tied_prerun` into smoke_tiedP, run by h18 (4 cores, default FEBio binary).
2. tied_split built by `h63 build-tied --stage tied_split --prerun smoke_tiedP` into smoke_tiedS (amplitudes from step 1), run by h18 -> h31 (six windows).
No retarget pass, no rerun of a stopped stage.

Success = the path works end to end: (a) step 1 ends and leaves C3pot.txt + physio_schedule.json; (b) step 2 builds (R17 + h24 pass) with amplitudes from the prerun; (c) step 2 ends and its windows are read by collect_split run in a scratch copy with smoke_tiedS added to SETS, giving the design a class. Anything else is reported as it is (which stage, which window, why), not rerun until it passes.
Windows that do not reach 1.5 N m are expected for some designs (first round: 12 of 42 needed a second pass); that is not a failure of the path.
