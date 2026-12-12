SP MODEL GOLD (choose 2018-2023, judge 2024-2025) | 2306 sessions 2017-12-04 -> 2026-11-13 | 1080 variants | candidates/day 23.9
stage-1 bar t > 1.88 | passed: S1 0 -> S2 0

  logic=natural kind=BOX score=3 window=PM target=LIQ stop=0.1
     choose  n     6 net $       45 t +1.44 win  83% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $      -26 t +0.00 win  50%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=PM target=LIQ stop=0.1
     choose  n     6 net $       45 t +1.44 win  83% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $      -26 t +0.00 win  50%
     -> S1 fail

  logic=natural kind=BOX score=1 window=LDN target=LIQ stop=0.1
     choose  n    11 net $       93 t +1.28 win  55% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=LDN target=LIQ stop=0.1
     choose  n    11 net $       93 t +1.28 win  55% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

  logic=natural kind=BOX score=1 window=LDN target=2R stop=0.1
     choose  n    11 net $       78 t +1.10 win  55% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=LDN target=2R stop=0.1
     choose  n    11 net $       78 t +1.10 win  55% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

  logic=natural kind=BOX score=3 window=PM target=2R stop=0.05
     choose  n     6 net $       70 t +0.94 win  50% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $     -181 t +0.00 win   0%
     -> S1 fail

  logic=natural kind=BOX score=3 window=PM target=POC stop=0.05
     choose  n     6 net $       70 t +0.94 win  50% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $     -181 t +0.00 win   0%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=PM target=2R stop=0.05
     choose  n     6 net $       70 t +0.94 win  50% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $     -181 t +0.00 win   0%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=PM target=POC stop=0.05
     choose  n     6 net $       70 t +0.94 win  50% | judge n     0 net $        0 t +0.00 win   0% | Chrysos yr n     2 net $     -181 t +0.00 win   0%
     -> S1 fail

  logic=natural kind=BOX score=1 window=LDN target=POC stop=0.1
     choose  n    11 net $       84 t +0.85 win  45% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=LDN target=POC stop=0.1
     choose  n    11 net $       84 t +0.85 win  45% | judge n     1 net $      -15 t +0.00 win   0% | Chrysos yr n     0 net $        0 t +0.00 win   0%
     -> S1 fail

## by family (best variant per kind x logic on 2018-23, its 2024-25 and Chrysos-year t)
  VA   natural   best 2018-23 t -0.56 (n 39) -> 2024-25 t -2.63 -> Chrysos yr t +0.22
  VA   scenario  best 2018-23 t -0.56 (n 39) -> 2024-25 t -2.63 -> Chrysos yr t +0.22
  VA   contra    best 2018-23 t +0.34 (n 57) -> 2024-25 t -0.69 -> Chrysos yr t -4.07
  FIB  natural   best 2018-23 t -0.38 (n 40) -> 2024-25 t -3.74 -> Chrysos yr t -0.25
  FIB  scenario  best 2018-23 t -0.38 (n 40) -> 2024-25 t -3.74 -> Chrysos yr t -0.25
  FIB  contra    best 2018-23 t -0.57 (n 52) -> 2024-25 t -0.88 -> Chrysos yr t -1.48
  LIQ  natural   best 2018-23 t -0.74 (n 92) -> 2024-25 t +0.49 -> Chrysos yr t +1.71
  LIQ  scenario  best 2018-23 t -0.65 (n 87) -> 2024-25 t +0.49 -> Chrysos yr t +0.82
  LIQ  contra    best 2018-23 t +0.03 (n 36) -> 2024-25 t +0.85 -> Chrysos yr t +0.64
  BOX  natural   best 2018-23 t +0.75 (n 74) -> 2024-25 t +0.09 -> Chrysos yr t +0.24
  BOX  scenario  best 2018-23 t +0.82 (n 73) -> 2024-25 t +0.09 -> Chrysos yr t +0.24
  BOX  contra    best 2018-23 t -0.44 (n 37) -> 2024-25 t -0.56 -> Chrysos yr t -0.38
  ANY  natural   best 2018-23 t -0.88 (n 57) -> 2024-25 t -3.08 -> Chrysos yr t +0.30
  ANY  scenario  best 2018-23 t -0.88 (n 57) -> 2024-25 t -3.08 -> Chrysos yr t +0.30
  ANY  contra    best 2018-23 t -0.38 (n 57) -> 2024-25 t +0.20 -> Chrysos yr t +0.25
