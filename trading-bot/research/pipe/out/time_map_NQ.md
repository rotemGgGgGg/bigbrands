TIME MAP NQ | 2017-12-04 -> 2026-11-27 | 15-minute slots, New York time | bp = basis points of price

## unconditional: slot | find: mean bp, t, up% | judge | chrysos   (shown: |t| >= 2 on find)
  19:00  |  +0.57 t  +2.1 up  51% |  +0.15 t  +0.3 up  53% |  +0.67 t  +1.0 up  49%
  00:45  |  +0.41 t  +2.0 up  50% |  -0.07 t  -0.3 up  50% |  -0.38 t  -0.9 up  47%
  01:45  |  +0.52 t  +2.4 up  51% |  -0.06 t  -0.2 up  52% |  +0.22 t  +0.4 up  48%
  02:15  |  +0.54 t  +2.1 up  51% |  +0.16 t  +0.4 up  54% |  +0.06 t  +0.1 up  50%
  06:00  |  -0.67 t  -2.4 up  47% |  +0.24 t  +0.5 up  51% |  -0.60 t  -1.0 up  48%
  07:30  |  -1.05 t  -3.6 up  47% |  -0.01 t  -0.0 up  51% |  +0.05 t  +0.1 up  50%
  09:45  |  +1.79 t  +2.2 up  53% |  +0.94 t  +0.8 up  50% |  +1.46 t  +0.7 up  55%
  14:45  |  +1.20 t  +2.3 up  53% |  -0.84 t  -1.2 up  50% |  -1.78 t  -1.9 up  48%

## conditional on the day since 18:00: -2 down big, -1 down, +1 up, +2 up big (big = > 0.5 x yesterday's range)  (shown: |t| >= 3 on find)
  00:30 day -1 |  +1.67 t  +3.5 n  652 |  -0.28 t  -0.7 n  204 |  -0.08 t  -0.1 n   80
  07:00 day -1 |  +1.68 t  +3.2 n  524 |  +0.85 t  +1.0 n  174 |  +3.37 t  +0.7 n   78
  07:00 day +2 |  -3.70 t  -3.0 n  175 |  -0.32 t  -0.3 n   55 |  -3.20 t  -1.5 n   45
  11:30 day +2 |  +2.77 t  +3.7 n  375 |  +0.57 t  +0.4 n  111 |  -0.08 t  -0.0 n   72
  13:30 day +2 |  +2.40 t  +3.7 n  401 |  +0.43 t  +0.4 n  125 |  +1.87 t  +1.3 n   76
  16:15 day +2 |  +1.15 t  +4.6 n  466 |  -0.47 t  -0.2 n  144 |  -1.19 t  -1.4 n   76
  16:30 day +2 |  +1.75 t  +3.2 n  462 |  +1.34 t  +2.6 n  147 |  +0.05 t  +0.1 n   75

## conditional on the day since 09:30: -2 down big, -1 down, +1 up, +2 up big (big = > 0.5 x yesterday's range)  (shown: |t| >= 3 on find)
  10:30 day -2 |  -7.49 t  -3.1 n  150 |  -5.60 t  -2.0 n   60 |  -2.32 t  -0.5 n   39
  15:00 day +2 |  +2.77 t  +3.4 n  351 |  +1.74 t  +1.2 n  118 |  +1.25 t  +0.7 n   57

Read: a slot that HOLDS keeps its sign on all three periods (|t| >= 2 on find and judge, >= 1 in the Chrysos year).
That is the trader's 'where does the chart go' - next: trade only those slots, with the costs, in run.py.
