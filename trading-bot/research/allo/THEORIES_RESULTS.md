# Theory Board results (theories.py, run on the user's PC, 2026-11-28)

Rules frozen before the run (see Edge Lab > Theory Board). Blue zone = previous 17:00 close +/- 0.15%.
Run 1 had two bugs (fixed 45 pt zone; days opening inside the zone were skipped). Run 2 below is after the fix.

**Result: 0 of 32 testable ideas pass.** None of the 21 blue-touch ideas is positive with significance in either period.
Closest: T10 ladder (next-next level) 2011-19 -0.004R / 2020-26 +0.327R t 2.42 - fails on the in-sample rule.
Tiny-stop ideas (T07 BPR, T23 BPR in blue, T28 1-minute iFVG) lose heavily: 1 pt cost on a 2-3 pt stop.
T15 can never trigger (Noise Band always enters more than 1 deviation from the blue zone) - design error, not a result.
T04 (needs ES) and T16 (option data only May-Nov 2026) not run.

| idea | target | 2011-19 n / avgR / t | 2020-26 n / avgR / t |
|---|---|---|---|
| T01 | 5R | 717 / -0.595 / -7.22 | 518 / -0.385 / -4.27 |
| T02 | 5R | 162 / -0.584 / -3.37 | 118 / -0.026 / -0.12 |
| T03 | 4R | 637 / -0.375 / -4.52 | 450 / -0.238 / -2.60 |
| T05 | blue | 180 / -0.419 / -1.89 | 169 / -0.286 / -1.29 |
| T06 | blue near | 559 / -0.129 / -0.48 | 562 / -0.561 / -3.47 |
| T07 | blue | 609 / -0.780 / -4.63 | 538 / -0.407 / -1.93 |
| T08 | blue | 239 / +0.038 / 0.28 | 234 / -0.020 / -0.14 |
| T09 | 5R | 408 / -0.054 / -0.57 | 262 / -0.053 / -0.47 |
| T10 | lad2 | 815 / -0.004 / -0.04 | 660 / +0.327 / 2.42 |
| T11 | open | 656 / -0.207 / -1.93 | 497 / -0.246 / -1.95 |
| T12 | blue | 185 / -0.107 / -0.38 | 211 / -0.378 / -1.33 |
| T13 | 4h block | 1688 / -0.556 / -4.90 | 1298 / -0.292 / -2.19 |
| T14 | 3 ranges | 628 / -0.059 / -1.05 | 468 / +0.027 / 0.43 |
| T17 | 3R | 275 / -0.411 / -4.38 | 192 / -0.037 / -0.31 |
| T18 | 6R | 615 / -0.308 / -2.94 | 577 / -0.184 / -1.79 |
| T19 | 4R | 652 / -0.286 / -4.52 | 463 / -0.010 / -0.13 |
| T20 | 15:45 | 1532 / -0.154 / -3.16 | 1115 / -0.067 / -1.31 |
| T21 | 5R | 495 / -0.132 / -1.71 | 333 / -0.147 / -1.74 |
| T22 | 5R | 519 / -0.077 / -1.04 | 354 / +0.042 / 0.48 |
| T23 | 3R | 536 / -0.900 / -11.77 | 350 / -0.664 / -7.55 |
| T24 | 5R | 545 / -0.152 / -2.15 | 550 / -0.035 / -0.49 |
| T25 | 3R | 1189 / -0.097 / -2.03 | 905 / -0.072 / -1.29 |
| T26 | 3R | 224 / -0.375 / -3.68 | 215 / -0.006 / -0.05 |
| T27 | 4R | 771 / -0.238 / -3.81 | 476 / -0.034 / -0.42 |
| T28 | 6R | 1451 / -1.089 / -20.21 | 1050 / -0.685 / -10.70 |
| T29 | 15:45 | 433 / -0.048 / -0.39 | 297 / +0.026 / 0.22 |
| T30 | 3R | 886 / -0.116 / -3.05 | 510 / -0.136 / -2.35 |
| T31 | 4R | 612 / -0.513 / -6.27 | 447 / -0.347 / -3.81 |
| T33 | 4R | 1110 / -0.050 / -1.29 | 799 / -0.061 / -1.18 |
| T34 | 5R | 408 / -0.087 / -1.35 | 232 / -0.134 / -1.42 |

Engine check: theories_check.py (planted edge + random trade sample for chart verification).
