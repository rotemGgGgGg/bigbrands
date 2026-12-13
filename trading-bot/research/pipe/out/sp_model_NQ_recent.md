SP MODEL NQ (new years: choose 2022-mid 2024, judge mid 2024-2025) | 1286 sessions 2021-12-02 -> 2026-11-27 | 1080 variants | candidates/day 37.7
stage-1 bar t > 2.63 | passed: S1 0 -> S2 0

  logic=contra kind=BOX score=2 window=LDN target=LIQ stop=0.1
     choose  n   331 net $    2,876 t +1.83 win  38% | judge n   217 net $      229 t +0.12 win  35% | Chrysos yr n   133 net $   -1,154 t -0.59 win  28%
     -> S1 fail

  logic=contra kind=BOX score=1 window=PM target=LIQ stop=0.1
     choose  n   204 net $    1,539 t +1.41 win  48% | judge n   113 net $     -677 t -0.87 win  44% | Chrysos yr n    54 net $    1,091 t +1.20 win  56%
     -> S1 fail

  logic=contra kind=FIB score=2 window=PM target=2R stop=0.05
     choose  n   173 net $      661 t +1.23 win  39% | judge n   102 net $     -815 t -1.18 win  22% | Chrysos yr n    32 net $     -557 t -1.78 win  25%
     -> S1 fail

  logic=contra kind=FIB score=2 window=PM target=2R stop=0.1
     choose  n   173 net $    1,230 t +1.20 win  40% | judge n   102 net $   -1,816 t -1.34 win  19% | Chrysos yr n    32 net $     -187 t -0.27 win  38%
     -> S1 fail

  logic=natural kind=FIB score=2 window=LDN target=LIQ stop=0.05
     choose  n   451 net $    1,337 t +1.04 win  22% | judge n   306 net $   -1,065 t -0.93 win  20% | Chrysos yr n   161 net $     -744 t -0.59 win  18%
     -> S1 fail

  logic=scenario kind=FIB score=2 window=LDN target=LIQ stop=0.05
     choose  n   451 net $    1,337 t +1.04 win  22% | judge n   306 net $   -1,065 t -0.93 win  20% | Chrysos yr n   161 net $     -744 t -0.59 win  18%
     -> S1 fail

  logic=contra kind=BOX score=1 window=PM target=2R stop=0.1
     choose  n   204 net $    1,117 t +1.01 win  40% | judge n   113 net $     -322 t -0.27 win  32% | Chrysos yr n    54 net $      271 t +0.31 win  43%
     -> S1 fail

  logic=contra kind=BOX score=2 window=LDN target=LIQ stop=0.05
     choose  n   331 net $    1,164 t +1.01 win  25% | judge n   217 net $    1,843 t +1.15 win  29% | Chrysos yr n   133 net $     -563 t -0.45 win  22%
     -> S1 fail

  logic=contra kind=FIB score=2 window=PM target=POC stop=0.05
     choose  n   173 net $      661 t +0.99 win  33% | judge n   102 net $     -615 t -0.64 win  20% | Chrysos yr n    32 net $     -636 t -1.88 win  19%
     -> S1 fail

  logic=contra kind=VA score=1 window=PM target=LIQ stop=0.1
     choose  n    98 net $      644 t +0.95 win  46% | judge n    61 net $   -2,389 t -2.87 win  23% | Chrysos yr n    16 net $     -394 t -0.91 win  25%
     -> S1 fail

  logic=contra kind=VA score=2 window=PM target=2R stop=0.05
     choose  n    61 net $      300 t +0.95 win  36% | judge n    37 net $     -349 t -0.74 win  24% | Chrysos yr n     7 net $     -311 t -7.92 win   0%
     -> S1 fail

  logic=contra kind=FIB score=2 window=PM target=POC stop=0.1
     choose  n   173 net $    1,022 t +0.95 win  37% | judge n   102 net $   -2,173 t -1.62 win  19% | Chrysos yr n    32 net $     -375 t -0.55 win  34%
     -> S1 fail

## by family (best variant per kind x logic on 2018-23, its 2024-25 and Chrysos-year t)
  VA   natural   best 2018-23 t +0.54 (n 277) -> 2024-25 t +0.31 -> Chrysos yr t -0.96
  VA   scenario  best 2018-23 t +0.54 (n 277) -> 2024-25 t +0.31 -> Chrysos yr t -0.96
  VA   contra    best 2018-23 t +0.95 (n 98) -> 2024-25 t -2.87 -> Chrysos yr t -0.91
  FIB  natural   best 2018-23 t +1.04 (n 451) -> 2024-25 t -0.93 -> Chrysos yr t -0.59
  FIB  scenario  best 2018-23 t +1.04 (n 451) -> 2024-25 t -0.93 -> Chrysos yr t -0.59
  FIB  contra    best 2018-23 t +1.23 (n 173) -> 2024-25 t -1.18 -> Chrysos yr t -1.78
  LIQ  natural   best 2018-23 t +0.20 (n 616) -> 2024-25 t -1.50 -> Chrysos yr t +0.54
  LIQ  scenario  best 2018-23 t +0.20 (n 606) -> 2024-25 t -1.43 -> Chrysos yr t +0.46
  LIQ  contra    best 2018-23 t +0.60 (n 69) -> 2024-25 t +0.61 -> Chrysos yr t +0.90
  BOX  natural   best 2018-23 t +0.42 (n 46) -> 2024-25 t +0.71 -> Chrysos yr t +0.54
  BOX  scenario  best 2018-23 t +0.42 (n 46) -> 2024-25 t +0.71 -> Chrysos yr t +0.54
  BOX  contra    best 2018-23 t +1.83 (n 331) -> 2024-25 t +0.12 -> Chrysos yr t -0.59
  ANY  natural   best 2018-23 t -0.05 (n 609) -> 2024-25 t -0.87 -> Chrysos yr t -1.66
  ANY  scenario  best 2018-23 t -0.33 (n 164) -> 2024-25 t +1.04 -> Chrysos yr t +0.04
  ANY  contra    best 2018-23 t +0.51 (n 305) -> 2024-25 t -1.87 -> Chrysos yr t +0.21
