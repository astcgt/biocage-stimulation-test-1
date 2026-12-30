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
- To take the guard away: see the second form below.

## Second form of the guard, 15:15 (the first form is ended)

- What changed in the facts: the freeze is not complete. Between about 15:08 and 15:13 the solver's CPU time went from 01:13:34 to 01:13:37 and its state was R on one look (15:12:51); some stuck GPU queries went through and new ones got stuck. The log of the leg did not grow (last write 14:53:20). So "state D" alone is not a safe sign: on two looks in a moment of release the first form would have ended, and a waiting or later signal of the watchdog could end the solver in such a moment.
- `stall_guard2.py`, started 15:15:24 in tmux biocage_stall_guard2, log `stall_guard2.out`. The first form was ended at 15:15 after the second was up.
- Rule: while the solver used less than 0.2 cores on average over the last 300 s (a computing solver of this lane uses about 4 to 6), the stall clock of that one folder is set to "now" about every 10 minutes, shortly after a watchdog cycle. The guard ends when the process is gone, when its folder is another one, or when the solver used 1.0 cores or more on average over a full 300 s: it computes again and the watchdog's 45-minute rule applies as written. Between 0.2 and 1.0 the guard only looks.
- What it does NOT cover, on purpose: a solver that uses its cores and makes no progress (retry loops). That is the case the watchdog rule was written for.
- Walked before the start (`walk2_ABC.out`): stand-in CPU time constant (clock set, another entry of the record unchanged), 0.5 cores (guard stays, no end), 10 cores (ended); no process (ended); the real process with a copy of the record (clock set in the copy).
- Not walked: the end of the slowdown with the real solver; a server restart.
- To take the guard away: `tmux kill-session -t biocage_stall_guard2`. The watchdog then stops the solver 45 minutes after the last time the clock was set, if the log shows no progress.

## Threshold changed, 15:45 (same program, tmux biocage_stall_guard3; biocage_stall_guard2 is ended)

- Facts at 15:43: the driver lets processes through again, slowly. The solver used about 0.3 to 0.75 cores (three looks of the main line, one of another session), its log was written at 15:43:20, and the model time went from 35.6943 (14:53) to 35.6946. The watchdog wants 0.005 of model time in 45 minutes; its clock stood at 15:36:25, so it would have sent its signal at about 16:21 to a solver that is alive and now takes signals in its moments of release.
- With low 0.2 and high 1.0 this state lay between the two thresholds: the guard only looked and the clock ran.
- Now: `stall_guard2.py ... --low 2.0 --high 2.0`, started 15:45:19, log `stall_guard3.out`. The clock of that one folder is set while the solver used less than 2.0 cores on average over 300 s; the guard ends when it used 2.0 cores or more over a full 300 s. Reason for 2.0: the lane gives the solver 6 threads and it uses 4 to 6 cores when the machine is sound; at 2 cores or more the slowest phase seen today (0.032 of model time per hour at full speed) still gives more than 0.005 in 45 minutes.
- Still NOT covered: a solver that uses its cores and makes no progress.
- Walked (`walk3_D.out`): stand-in CPU time 0.5 core (clock set, guard stays), 3 cores (ended).
- To take the guard away: `tmux kill-session -t biocage_stall_guard3`.
