SP MODEL NQ (choose 2018-2023, judge 2024-2025) | 2315 sessions 2017-12-04 -> 2026-11-27 | 1080 variants | candidates/day 37.4
stage-1 bar t > 2.50 | passed: S1 0 -> S2 0

  logic=contra kind=VA score=2 window=PM target=LIQ stop=0.1
     choose  n   135 net $      764 t +1.10 win  43% | judge n    48 net $   -1,617 t -2.69 win  25% | Chrysos yr n     7 net $     -401 t -2.45 win  14%
     -> S1 fail

  logic=contra kind=FIB score=3 window=LDN target=LIQ stop=0.05
     choose  n   174 net $      803 t +1.06 win  21% | judge n    69 net $      475 t +0.78 win  22% | Chrysos yr n    32 net $     -132 t -0.30 win  19%
     -> S1 fail

  logic=contra kind=BOX score=3 window=PM target=POC stop=0.05
     choose  n    98 net $      639 t +0.94 win  37% | judge n    32 net $      521 t +0.77 win  34% | Chrysos yr n    14 net $     -299 t -0.88 win  36%
     -> S1 fail

  logic=contra kind=VA score=2 window=PM target=POC stop=0.1
     choose  n   135 net $      653 t +0.85 win  35% | judge n    48 net $   -1,526 t -2.32 win  23% | Chrysos yr n     7 net $     -552 t -5.42 win   0%
     -> S1 fail

  logic=contra kind=FIB score=3 window=LDN target=POC stop=0.05
     choose  n   174 net $      469 t +0.80 win  35% | judge n    69 net $      423 t +1.01 win  38% | Chrysos yr n    32 net $     -327 t -1.13 win  25%
     -> S1 fail

  logic=contra kind=BOX score=2 window=PM target=2R stop=0.1
     choose  n   261 net $      783 t +0.79 win  42% | judge n    81 net $    1,357 t +1.28 win  40% | Chrysos yr n    28 net $     -255 t -0.38 win  39%
     -> S1 fail

  logic=contra kind=BOX score=3 window=PM target=2R stop=0.05
     choose  n    98 net $      430 t +0.78 win  39% | judge n    32 net $      625 t +1.10 win  41% | Chrysos yr n    14 net $       37 t +0.08 win  43%
     -> S1 fail

  logic=contra kind=VA score=1 window=PM target=LIQ stop=0.1
     choose  n   224 net $      659 t +0.76 win  43% | judge n    79 net $   -1,974 t -2.18 win  32% | Chrysos yr n    16 net $     -394 t -0.91 win  25%
     -> S1 fail

  logic=contra kind=BOX score=1 window=PM target=POC stop=0.1
     choose  n   519 net $    1,266 t +0.74 win  36% | judge n   159 net $     -451 t -0.38 win  35% | Chrysos yr n    54 net $      284 t +0.25 win  41%
     -> S1 fail

  logic=contra kind=BOX score=1 window=PM target=2R stop=0.1
     choose  n   519 net $      873 t +0.67 win  38% | judge n   159 net $       29 t +0.02 win  36% | Chrysos yr n    54 net $      271 t +0.31 win  43%
     -> S1 fail

  logic=contra kind=VA score=2 window=PM target=2R stop=0.1
     choose  n   135 net $      485 t +0.66 win  36% | judge n    48 net $   -1,577 t -2.37 win  21% | Chrysos yr n     7 net $     -552 t -5.42 win   0%
     -> S1 fail

  logic=contra kind=FIB score=3 window=LDN target=LIQ stop=0.1
     choose  n   174 net $      679 t +0.64 win  28% | judge n    69 net $    1,353 t +1.61 win  36% | Chrysos yr n    32 net $      827 t +1.06 win  44%
     -> S1 fail

## by family (best variant per kind x logic on 2018-23, its 2024-25 and Chrysos-year t)
  VA   natural   best 2018-23 t +0.23 (n 125) -> 2024-25 t -1.11 -> Chrysos yr t -1.63
  VA   scenario  best 2018-23 t +0.23 (n 125) -> 2024-25 t -1.11 -> Chrysos yr t -1.63
  VA   contra    best 2018-23 t +1.10 (n 135) -> 2024-25 t -2.69 -> Chrysos yr t -2.45
  FIB  natural   best 2018-23 t +0.45 (n 2067) -> 2024-25 t -1.49 -> Chrysos yr t -0.76
  FIB  scenario  best 2018-23 t +0.45 (n 2067) -> 2024-25 t -1.49 -> Chrysos yr t -0.76
  FIB  contra    best 2018-23 t +1.06 (n 174) -> 2024-25 t +0.78 -> Chrysos yr t -0.30
  LIQ  natural   best 2018-23 t +0.60 (n 1466) -> 2024-25 t -1.96 -> Chrysos yr t +0.54
  LIQ  scenario  best 2018-23 t +0.56 (n 1435) -> 2024-25 t -1.88 -> Chrysos yr t +0.46
  LIQ  contra    best 2018-23 t +0.30 (n 133) -> 2024-25 t +1.12 -> Chrysos yr t +1.30
  BOX  natural   best 2018-23 t +0.24 (n 98) -> 2024-25 t -1.09 -> Chrysos yr t -1.39
  BOX  scenario  best 2018-23 t +0.07 (n 201) -> 2024-25 t -2.64 -> Chrysos yr t -1.73
  BOX  contra    best 2018-23 t +0.94 (n 98) -> 2024-25 t +0.77 -> Chrysos yr t -0.88
  ANY  natural   best 2018-23 t -0.42 (n 317) -> 2024-25 t -2.30 -> Chrysos yr t -0.89
  ANY  scenario  best 2018-23 t -0.60 (n 1660) -> 2024-25 t -1.76 -> Chrysos yr t -0.59
  ANY  contra    best 2018-23 t -0.08 (n 350) -> 2024-25 t +0.16 -> Chrysos yr t -0.86
