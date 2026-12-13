SP MODEL GOLD (new years: choose 2022-mid 2024, judge mid 2024-2025) | 1278 sessions 2021-12-02 -> 2026-11-13 | 1080 variants | candidates/day 23.4
stage-1 bar t > 2.52 | passed: S1 0 -> S2 0

  logic=scenario kind=BOX score=1 window=AM target=2R stop=0.05
     choose  n    70 net $      657 t +1.69 win  49% | judge n    31 net $     -300 t -0.62 win  32% | Chrysos yr n    27 net $      761 t +1.00 win  48%
     -> S1 fail

  logic=natural kind=BOX score=1 window=AM target=2R stop=0.05
     choose  n    72 net $      615 t +1.57 win  47% | judge n    31 net $     -300 t -0.62 win  32% | Chrysos yr n    27 net $      761 t +1.00 win  48%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=ALL target=LIQ stop=0.05
     choose  n   299 net $    1,092 t +1.56 win  46% | judge n   185 net $      280 t +0.23 win  44% | Chrysos yr n   123 net $     -689 t -0.36 win  47%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=ALL target=POC stop=0.05
     choose  n    26 net $      351 t +1.52 win  58% | judge n    22 net $     -162 t -0.44 win  36% | Chrysos yr n    16 net $      198 t +0.43 win  50%
     -> S1 fail

  logic=natural kind=BOX score=1 window=ALL target=LIQ stop=0.05
     choose  n   303 net $    1,019 t +1.45 win  45% | judge n   186 net $      310 t +0.25 win  45% | Chrysos yr n   123 net $     -689 t -0.36 win  47%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=AM target=2R stop=0.1
     choose  n    70 net $      577 t +1.44 win  47% | judge n    31 net $      -60 t -0.12 win  39% | Chrysos yr n    27 net $      533 t +0.65 win  44%
     -> S1 fail

  logic=natural kind=BOX score=3 window=ALL target=POC stop=0.05
     choose  n    27 net $      325 t +1.39 win  56% | judge n    22 net $     -162 t -0.44 win  36% | Chrysos yr n    16 net $      198 t +0.43 win  50%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=ALL target=POC stop=0.1
     choose  n    26 net $      332 t +1.39 win  58% | judge n    22 net $     -220 t -0.58 win  36% | Chrysos yr n    16 net $       65 t +0.13 win  44%
     -> S1 fail

  logic=scenario kind=BOX score=3 window=ALL target=2R stop=0.05
     choose  n    26 net $      340 t +1.38 win  50% | judge n    22 net $      -91 t -0.24 win  36% | Chrysos yr n    16 net $      111 t +0.24 win  44%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=ALL target=POC stop=0.1
     choose  n   299 net $    1,101 t +1.34 win  44% | judge n   185 net $   -2,013 t -1.57 win  34% | Chrysos yr n   123 net $      207 t +0.09 win  41%
     -> S1 fail

  logic=natural kind=BOX score=1 window=AM target=2R stop=0.1
     choose  n    72 net $      525 t +1.30 win  46% | judge n    31 net $      -60 t -0.12 win  39% | Chrysos yr n    27 net $      533 t +0.65 win  44%
     -> S1 fail

  logic=scenario kind=BOX score=1 window=ALL target=LIQ stop=0.1
     choose  n   299 net $      913 t +1.27 win  47% | judge n   185 net $     -106 t -0.09 win  44% | Chrysos yr n   123 net $     -824 t -0.42 win  49%
     -> S1 fail

## by family (best variant per kind x logic on 2018-23, its 2024-25 and Chrysos-year t)
  VA   natural   best 2018-23 t +0.35 (n 34) -> 2024-25 t -0.61 -> Chrysos yr t +0.50
  VA   scenario  best 2018-23 t +0.35 (n 34) -> 2024-25 t -0.61 -> Chrysos yr t +0.50
  VA   contra    best 2018-23 t -0.28 (n 34) -> 2024-25 t +0.52 -> Chrysos yr t -1.64
  FIB  natural   best 2018-23 t -2.21 (n 314) -> 2024-25 t -2.19 -> Chrysos yr t -0.37
  FIB  scenario  best 2018-23 t -2.00 (n 605) -> 2024-25 t -1.45 -> Chrysos yr t -0.10
  FIB  contra    best 2018-23 t -0.17 (n 127) -> 2024-25 t -0.66 -> Chrysos yr t -2.70
  LIQ  natural   best 2018-23 t -1.27 (n 188) -> 2024-25 t -2.18 -> Chrysos yr t -0.22
  LIQ  scenario  best 2018-23 t -1.27 (n 188) -> 2024-25 t -2.18 -> Chrysos yr t -0.22
  LIQ  contra    best 2018-23 t -0.18 (n 137) -> 2024-25 t -1.16 -> Chrysos yr t -3.26
  BOX  natural   best 2018-23 t +1.57 (n 72) -> 2024-25 t -0.62 -> Chrysos yr t +1.00
  BOX  scenario  best 2018-23 t +1.69 (n 70) -> 2024-25 t -0.62 -> Chrysos yr t +1.00
  BOX  contra    best 2018-23 t -1.04 (n 72) -> 2024-25 t -0.40 -> Chrysos yr t -1.11
  ANY  natural   best 2018-23 t -1.68 (n 35) -> 2024-25 t -2.56 -> Chrysos yr t +0.30
  ANY  scenario  best 2018-23 t -1.61 (n 37) -> 2024-25 t +0.62 -> Chrysos yr t +0.46
  ANY  contra    best 2018-23 t -0.30 (n 35) -> 2024-25 t +0.83 -> Chrysos yr t +0.25
