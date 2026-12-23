# LIT AMD big test - 2026-12-23 19:45

Data 2026-10-19 00:00:00 -> 2026-12-17 18:59:00 (59,399 1m bars). 1 NQ-equivalent, $15 costs per trade.

1m chart: 567 raw signals (1s)
5m chart: 123 raw signals (1s)

## 1. Walk-forward (pick on 12 months, trade the next 3 blind) - THE honest number

not enough history (needs > 15 months)

## 2. Fixed split - choose on 2026-10-19..2026-11-23, judge 2026-11-23..2026-12-17 once

picked (1, 'shorts', '3R')
  in-sample : n=   51 win   25% avg $  166.6 (-0.13R) PF 2.02 total $     8495 maxDD $   2070
  OUT-sample: n=   32 win   28% avg $  -16.9 (+0.02R) PF 0.93 total $     -540 maxDD $   2740
baseline (1, 'all RTH', '2R') out-sample: n=   61 win   30% avg $   58.4 (-0.23R) PF 1.28 total $     3560 maxDD $   6205

## 3. By year (baseline 1m / all signals / fixed 2R  |  walk-forward)

2026: base n= 136 $    6090 PF 1.22  |  WF n=   0 $       0

baseline in UP months  : n=    0 win    0% avg $    0.0 (+0.00R) PF 0.00 total $        0 maxDD $      0
baseline in DOWN months: n=  136 win   29% avg $   44.8 (-0.26R) PF 1.22 total $     6090 maxDD $   6795
baseline longs : n=   58 win   21% avg $ -107.2 (-0.50R) PF 0.60 total $    -6215 maxDD $   8050
baseline shorts: n=   78 win   35% avg $  157.8 (-0.08R) PF 2.00 total $    12305 maxDD $   2370

## 4. Placebo (out-of-sample part): random times, same sides + stop sizes, fixed 2R, 300 runs

real $3560 vs random median $-7050, 95th $3890 -> random beats real 6% of the time

Tested 140 combos. Rule: trade it only if the walk-forward total AND the out-of-sample total are clearly > 0 AND the placebo is beaten in >= 95 % of runs.
(1s)
