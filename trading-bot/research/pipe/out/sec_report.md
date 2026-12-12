SUB-MINUTE LAB | 257 days 2025-12-16 -> 2026-12-11 | choose H1 2025-12-15..2026-06-18 judge H2 2026-06-19..2026-12-11 | target: daily Sharpe >= 7

## burst: 192 variants | stage-1 bar t > -6.80
  W=30 q=5.0 m=2.0 mode=follow stop_k=1.0 R=2 hold=120 entry=limit off=4
     h1   n  6390 net $  -14,194 avg $ -2.22 t -11.88 win  31%
     h2   n  6384 net $  -15,218 avg $ -2.38 t -10.26 win  31%
     full n 12774 net $  -29,412 avg $ -2.30 t -15.44 win  31%
     daily Sharpe: full -14.08 | H2 -13.47 | trades a day 49.7 | -> S1 fail
  W=30 q=5.0 m=2.0 mode=fade stop_k=1.0 R=2 hold=120 entry=limit off=4
     h1   n  6239 net $  -14,054 avg $ -2.25 t -11.93 win  31%
     h2   n  6304 net $  -11,034 avg $ -1.75 t -7.39 win  33%
     full n 12543 net $  -25,088 avg $ -2.00 t -13.19 win  32%
     daily Sharpe: full -11.24 | H2 -9.62 | trades a day 48.8 | -> S1 fail
  W=30 q=5.0 m=2.0 mode=fade stop_k=1.0 R=2 hold=120 entry=limit off=1
     h1   n  6695 net $  -15,044 avg $ -2.25 t -12.42 win  31%
     h2   n  6656 net $  -11,944 avg $ -1.79 t -7.83 win  33%
     full n 13351 net $  -26,988 avg $ -2.02 t -13.85 win  32%
     daily Sharpe: full -11.72 | H2 -10.12 | trades a day 51.9 | -> S1 fail
  W=30 q=5.0 m=2.0 mode=follow stop_k=1.0 R=2 hold=120 entry=limit off=1
     h1   n  6795 net $  -16,116 avg $ -2.37 t -13.25 win  31%
     h2   n  6723 net $  -16,065 avg $ -2.39 t -10.60 win  31%
     full n 13518 net $  -32,181 avg $ -2.38 t -16.57 win  31%
     daily Sharpe: full -15.15 | H2 -13.42 | trades a day 52.6 | -> S1 fail
  W=10 q=5.0 m=2.0 mode=fade stop_k=1.0 R=2 hold=120 entry=limit off=4
     h1   n  8567 net $  -18,659 avg $ -2.18 t -13.28 win  31%
     h2   n  8411 net $  -20,027 avg $ -2.38 t -11.53 win  32%
     full n 16978 net $  -38,686 avg $ -2.28 t -17.32 win  32%
     daily Sharpe: full -13.82 | H2 -13.11 | trades a day 66.1 | -> S1 fail

## imbal: 128 variants | stage-1 bar t > 0.83
  W=30 thr=0.65 m=1.0 mode=fade stop_k=1.0 R=2 hold=120 entry=limit off=1
     h1   n    17 net $       60 avg $  3.55 t +1.16 win  53%
     h2   n    12 net $      -60 avg $ -5.03 t -1.58 win  25%
     full n    29 net $        0 avg $  0.00 t +0.00 win  41%
     daily Sharpe: full +0.00 | H2 -1.45 | trades a day 0.1 | -> S1 fail
  W=30 thr=0.65 m=1.0 mode=fade stop_k=1.0 R=2 hold=30 entry=limit off=1
     h1   n    18 net $       45 avg $  2.48 t +1.03 win  50%
     h2   n    13 net $      -53 avg $ -4.09 t -1.52 win  38%
     full n    31 net $       -8 avg $ -0.27 t -0.15 win  45%
     daily Sharpe: full -0.13 | H2 -1.56 | trades a day 0.1 | -> S1 fail
  W=30 thr=0.65 m=1.0 mode=fade stop_k=1.0 R=1 hold=30 entry=limit off=1
     h1   n    18 net $       16 avg $  0.90 t +0.54 win  56%
     h2   n    13 net $      -26 avg $ -2.01 t -0.78 win  46%
     full n    31 net $      -10 avg $ -0.32 t -0.22 win  52%
     daily Sharpe: full -0.22 | H2 -1.22 | trades a day 0.1 | -> S1 fail
  W=30 thr=0.65 m=1.0 mode=fade stop_k=1.0 R=1 hold=120 entry=limit off=1
     h1   n    17 net $        0 avg $  0.02 t +0.01 win  53%
     h2   n    12 net $      -41 avg $ -3.45 t -1.23 win  33%
     full n    29 net $      -41 avg $ -1.41 t -0.87 win  45%
     daily Sharpe: full -0.78 | H2 -1.36 | trades a day 0.1 | -> S1 fail
  W=30 thr=0.65 m=1.0 mode=fade stop_k=1.0 R=2 hold=120 entry=market off=1
     h1   n    21 net $       -3 avg $ -0.14 t -0.06 win  48%
     h2   n    14 net $      -28 avg $ -2.03 t -0.60 win  36%
     full n    35 net $      -31 avg $ -0.90 t -0.47 win  43%
     daily Sharpe: full -0.45 | H2 -0.71 | trades a day 0.1 | -> S1 fail

## brk30: 108 variants | stage-1 bar t > 1.50
  mode=fade tgt_pts=15 stop_pts=20 hold=30 entry=stop first=1
     h1   n   260 net $     -128 avg $ -0.49 t -0.32 win  50%
     h2   n   250 net $     -854 avg $ -3.42 t -2.02 win  49%
     full n   510 net $     -982 avg $ -1.93 t -1.68 win  50%
     daily Sharpe: full -1.55 | H2 -2.63 | trades a day 2.0 | -> S1 fail
  mode=fade tgt_pts=15 stop_pts=20 hold=180 entry=stop first=1
     h1   n   260 net $     -454 avg $ -1.75 t -0.85 win  54%
     h2   n   250 net $     -740 avg $ -2.96 t -1.37 win  55%
     full n   510 net $   -1,195 avg $ -2.34 t -1.58 win  55%
     daily Sharpe: full -1.51 | H2 -1.79 | trades a day 2.0 | -> S1 fail
  mode=fade tgt_pts=15 stop_pts=20 hold=60 entry=stop first=1
     h1   n   260 net $     -415 avg $ -1.60 t -0.90 win  51%
     h2   n   250 net $     -710 avg $ -2.84 t -1.47 win  51%
     full n   510 net $   -1,125 avg $ -2.21 t -1.68 win  51%
     daily Sharpe: full -1.59 | H2 -1.94 | trades a day 2.0 | -> S1 fail
  mode=fade tgt_pts=10 stop_pts=20 hold=30 entry=stop first=1
     h1   n   260 net $     -329 avg $ -1.26 t -0.93 win  55%
     h2   n   250 net $     -972 avg $ -3.89 t -2.56 win  54%
     full n   510 net $   -1,301 avg $ -2.55 t -2.51 win  54%
     daily Sharpe: full -2.37 | H2 -3.35 | trades a day 2.0 | -> S1 fail
  mode=follow tgt_pts=15 stop_pts=10 hold=180 entry=stop first=1
     h1   n   260 net $     -456 avg $ -1.75 t -1.17 win  40%
     h2   n   250 net $     -317 avg $ -1.27 t -0.82 win  40%
     full n   510 net $     -773 avg $ -1.52 t -1.41 win  40%
     daily Sharpe: full -1.37 | H2 -1.08 | trades a day 2.0 | -> S1 fail

## round: 96 variants | stage-1 bar t > 0.52
  step=100 mode=follow stop_k=1.0 R=2 hold=300 entry=market off=1
     h1   n   233 net $      106 avg $  0.46 t +0.40 win  39%
     h2   n   253 net $     -296 avg $ -1.17 t -0.88 win  35%
     full n   486 net $     -190 avg $ -0.39 t -0.44 win  37%
     daily Sharpe: full -0.46 | H2 -1.39 | trades a day 1.9 | -> S1 fail
  step=100 mode=follow stop_k=1.0 R=2 hold=300 entry=limit off=1
     h1   n   224 net $       80 avg $  0.36 t +0.31 win  39%
     h2   n   244 net $     -287 avg $ -1.18 t -0.87 win  35%
     full n   468 net $     -207 avg $ -0.44 t -0.49 win  37%
     daily Sharpe: full -0.54 | H2 -1.36 | trades a day 1.8 | -> S1 fail
  step=100 mode=follow stop_k=1.0 R=2 hold=60 entry=limit off=1
     h1   n   237 net $     -144 avg $ -0.61 t -0.59 win  38%
     h2   n   261 net $     -327 avg $ -1.25 t -0.99 win  37%
     full n   498 net $     -472 avg $ -0.95 t -1.15 win  37%
     daily Sharpe: full -1.26 | H2 -1.50 | trades a day 1.9 | -> S1 fail
  step=100 mode=follow stop_k=1.0 R=2 hold=60 entry=market off=1
     h1   n   246 net $     -168 avg $ -0.68 t -0.67 win  37%
     h2   n   270 net $     -406 avg $ -1.50 t -1.22 win  35%
     full n   516 net $     -573 avg $ -1.11 t -1.37 win  36%
     daily Sharpe: full -1.42 | H2 -1.87 | trades a day 2.0 | -> S1 fail
  step=100 mode=follow stop_k=1.0 R=1 hold=300 entry=market off=1
     h1   n   233 net $     -180 avg $ -0.77 t -0.98 win  52%
     h2   n   253 net $     -462 avg $ -1.83 t -1.94 win  50%
     full n   486 net $     -642 avg $ -1.32 t -2.13 win  51%
     daily Sharpe: full -2.33 | H2 -3.04 | trades a day 1.9 | -> S1 fail
