# 24-cycle study, design p094, segment 3: solver frozen since 2026-12-30 14:53 (evidence and the guard)

Written 2026-12-30 15:10 by the main line. No GPU query was made for this record (every query hangs).

## What the records show

- Leg S3 of p094 started 14:37 on GPU 6. Its solver (process 1845088) is in the uninterruptible state D since about 14:53: CPU time 01:13:34 at 15:00, 15:06 and 15:10; last write of `w_S3/case.log` 14:53:20; last converged step t 35.6943 (the leg computed for about 15 minutes). `state_1504.out` holds the lines.
- Every GPU query started after 14:53 is in state D too (one each of the GPU 6 watch, the GPU sampler and the account keepalive, and others). A program of another account that started 14:52:30 is in state D.
- Cause: not known. The kernel log cannot be read from this account. Another session reported that the waiting processes stand in a lock of the GPU driver; the main line did not see that itself.
- `human_study/gpu_samples.csv` has no row after 14:53 (the sampler is stuck in its query).

## The risk that was acted on

The project watchdog (`scripts/5_compute/h23_watchdog.py`, function stop_stalled) sends `kill` to a solver with no progress in 45 minutes and writes an error-termination line into its log. Its clock for this folder stood at 14:53:19, so the cycle after 15:38 would have done it. A process in state D does not take the signal; the signal waits and ends the solver at the moment the freeze ends. By the registered lane rule a leg ended by a signal while the lane lives is never started again; a leg stopped together with the lane (server restart) gets one more start as S3b.

## The guard (own choice of the main line, not confirmed by the PI)

- `stall_guard.py`, started 15:06:20 in tmux biocage_stall_guard, log `stall_guard.out`.
- While process 1845088 is a febio4 of this account in folder `pilot_cyc24G/p094/w_S3` AND in state D, it sets the stall clock of that one folder in `human_study/watchdog_stall.json` to "now", about every 10 minutes, shortly after a watchdog cycle. It changes no program and no other entry. The watchdog was not stopped.
- It ends by itself when the process is gone, when the folder is another one, or when the state is not D on two looks. Then the watchdog's rule applies as written.
- Walked before the start (`walk1.out`, `walk234.out`): stand-in state D (clock set), stand-in state R on two looks (ended), no process (ended), the real process with a copy of the record (clock set in the copy, the real record unchanged), the real process with another folder (ended).
- Seen on the real record: set at 15:06:20; the watchdog cycle of 15:09:40 kept the value.
- Not walked: the end of the freeze with the real solver; a server restart.
- To take the guard away: `tmux kill-session -t biocage_stall_guard`. The watchdog then stops the solver 45 minutes after the last time the clock was set.
