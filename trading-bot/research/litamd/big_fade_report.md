# LIT AMD big test - FADED - 2026-12-23 20:08

Data 2026-10-19 00:00:00 -> 2026-12-17 18:59:00 (59,399 1m bars). 1 NQ-equivalent, $15 costs per trade.

1m chart: 567 raw signals (1s)
5m chart: 123 raw signals (1s)

## 1. Walk-forward (pick on 12 months, trade the next 3 blind) - THE honest number

not enough history (needs > 15 months)

## 2. Fixed split - choose on 2026-10-19..2026-11-23, judge 2026-11-23..2026-12-17 once

picked (1, 'shorts', '1R')
  in-sample : n=   30 win   60% avg $  159.3 (+0.11R) PF 2.25 total $     4780 maxDD $   1035
  OUT-sample: n=   34 win   53% avg $    3.7 (-0.02R) PF 1.02 total $      125 maxDD $   2160
baseline (1, 'all RTH', '2R') out-sample: n=   58 win   40% avg $   -1.4 (+0.10R) PF 0.99 total $      -80 maxDD $   6245

## 3. By year (baseline 1m / all signals / fixed 2R  |  walk-forward)

2026: base n= 126 $   -1800 PF 0.94  |  WF n=   0 $       0

baseline in UP months  : n=    0 win    0% avg $    0.0 (+0.00R) PF 0.00 total $        0 maxDD $      0
baseline in DOWN months: n=  126 win   37% avg $  -14.3 (+0.01R) PF 0.94 total $    -1800 maxDD $   6245
baseline longs : n=   72 win   31% avg $ -108.1 (-0.16R) PF 0.62 total $    -7785 maxDD $   7785
baseline shorts: n=   54 win   44% avg $  110.8 (+0.24R) PF 1.54 total $     5985 maxDD $   2370

## 4. Placebo (out-of-sample part): random times, same sides + stop sizes, fixed 2R, 300 runs

real $-80 vs random median $-6215, 95th $7360 -> random beats real 24% of the time

Tested 140 combos. Rule: trade it only if the walk-forward total AND the out-of-sample total are clearly > 0 AND the placebo is beaten in >= 95 % of runs.
(1s)
