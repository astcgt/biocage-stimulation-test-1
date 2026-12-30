# 24-cycle study, design p110, segment 3: error end on 2026-12-30 14:06 (evidence)

Written 2026-12-30 14:40 by the main line. Nothing of the cage translation of p110 was read for this record.

## What happened

- Leg S3 of p110 started 2026-12-29 22:52 on GPU 3 from `handover_S2.dmp`. It ended by itself on 2026-12-30 14:06:43 after 54825 s (15.2 h), at t 39.8256 of 51.5, with "E R R O R   T E R M I N A T I O N".
- Gate record `pilot_cyc24G/p110/gate_S3.json`: ok = false. Not met: "normal end", "checkpoint written at the end of the leg", "computed to the end of the segment". The other eight checks are met.
- The lane printed `CYC24 LANE DONE p110: segment 3 (leg S3) has no gated end ...: later segments not run`. This is the registered rule. No program started the leg again.

## Cause: what the records show

1. `stderr_S3_copy.out`: 12 lines "cuDSS status 2 at .../CuDSSSolver.cpp:86". In `third_party/cuda/include/cudss.h` (lines 139 to 145) the third status of the list is `CUDSS_STATUS_ALLOC_FAILED` (value 2). Line 86 of `febio_cudss/CuDSSSolver.cpp` is the factorization call. Limit: the message carries the path of the repo before its rename; the line number was compared with today's file only.
2. `scheduler_lines.out`: the shared account scheduler gave GPU 3 to the job med_dd_MeMo/e2e2_0 (declared 38000 MiB) at 14:03:56.
3. `gpu3_gpu6_samples.out` (one sample per 60 s): GPU 3 used 21910 MiB at 14:04:37, 24034 MiB at 14:05:38, 40302 MiB at 14:06:38 (the card holds 40960 MiB). The solver ended at 14:06:43.
4. In the samples under 5000 MiB of five legs the card of a solver showed 812 to about 4900 MiB (most samples 900 to 1200 MiB; a small neighbour cannot be told apart in these samples). A 38 GB neighbour leaves about 2.9 GB.
5. The solver log `w_S3/case.log`, read whole (6420 converged steps): the line "Fatal error in factorization of stiffness matrix" stands 12 times. One stands after t 38.576; one retry of the step went through. Eleven stand in a row after t 39.8256, the last converged step (its data records carry the file time 14:06:15): retries 1 to 10 of 10 all failed in the factorization, then the error end at 14:06:43. The other failed steps of the leg are two ordinary retries near t 35.77 and one negative-jacobian message at t 36.22.
6. The failure after t 38.576 has no clock time in the log. The hourly notes of the foreman give t 38.343 at 11:27 and t 38.795 at 12:27, so it lies near 11:58 (a straight line between two notes, not a measurement). GPU 3 showed 34.7 to 37.2 GB from 11:48 to 12:09 (jobs of med_dd_MeMo given to GPU 3 at 11:46:32 and 11:55:20).
7. A neighbour did not always end the solver. Up to 14:02 a job of about 30 GB ran on GPU 3 beside p110 and nothing failed. From 13:00 to 13:04 GPU 3 was at 38872 to 40212 MiB and GPU 6 at 37748 to 38872 MiB, and both solvers went on.

Sentence allowed: "the records agree with an allocation failure of the solver at the moment the card was full". Not measured: how many MiB the solver asked for at that moment. Not allowed: "8 GB of free card memory is enough" (one factorization failed near 11:58 with about 3.7 to 6.3 GB free on the card, if the time estimate holds).

## Why the scheduler put a job there

The lanes start FEBio outside the shared scheduler. Their placeholder (`hold_biocage_cyc24_<p>`) registers threads only, no card memory. The scheduler reads the card from `nvidia-smi`: about 0.9 GB in use and a utilisation of 25 % or less in about three of four samples. So the card looked free.

## What was done on 2026-12-30 (14:23 to 14:40)

- 14:31:30, main line: the release file of ARVAR2 was renamed to `gap_1208/arvar2/release_item101.withheld_20261230`. The ARVAR2 starter waits. To release again: rename the file back.
- 14:32:04, foreman role of the design-evolution line (not the main line): GPU 6 taken out of `gpus` and `gpus_preferred` in the scheduler's settings file (copy: `scheduler_config_after_foreman.json.out`; its own note says "Pending PI confirmation"). It covers jobs of this account only. A program of another account ran on GPU 1 at 14:32.
- 14:33:04 and 14:34:00, main line: two tries to register a no-compute hold of 38500 MiB for GPU 6 (`vram_hold_add.sh`, `vram_hold_try2.out`). The scheduler has no option to name the card. Both times it gave GPU 1; the command saw the wrong card and ended in under 1 s. The second try waited in the queue from 14:34:00 to 14:35:52 (no card of the list had 38500 MiB free); `gpusched kill` did not take it out, because that command only signals running jobs. Nothing is left in the queue now. The scheduler's line of 14:35:14 names 24010 MiB (GPU 2) as the emptiest card of its list, which agrees with GPU 6 being out of the list.
- 14:36: leg S2 of p094 ended with a gated end. 14:37: leg S3 of p094 started on GPU 6.
- 14:47:41, main line: `gpu6_watch.sh` started in tmux biocage_gpu6_watch. While the lane of p094 lives it writes a line to `gpu6_watch.log` (beside it, not tracked: it can hold account names) when a compute process that is not this account's FEBio comes to or leaves GPU 6, and when the card passes 34000 MiB. Evidence only: it stops nothing and tells nobody. Tried once on GPU 1, where a program of another account ran (the line named it), and once with a session name that does not exist (it ended). Points 5 and 6 of the cause were added at 14:47 after the solver log was read whole.

## Open

- A second start of segment 3 of p110: not decided. The registration says that a segment that ended by itself is not started again and that a rerun to get a pass is not allowed. Pending item 112.
- A guard for card memory before ARVAR2 or any other lane starts: pending item 112.
- The scheduler's settings file must get GPU 6 back when the lane of p094 has ended.
