trades 2023-10-16 -> 2026-12-16: 1874 (1,777 in his v1)

## 1 - exits: want 22 losers and net = 778 average wins (1,777-trade scale)
   target | stop | losers | net in wins | avg loser in wins | losers 12.11-15.12 | losers 16.12 | contracts NQ for $188 a win
   +4 scaled          | stop 300 scaled            |  20 |   791 |  51.0 | 1 | 0 | 2.80
   +4 scaled          | stop 60x target            |  21 |   847 |  45.7 | 1 | 0 | 2.80
   +3% of range       | stop = 2 ranges            |  22 |   889 |  41.6 | 1 | 0 | 2.22
   +3% of range       | stop 60x target            |  24 |   829 |  40.7 | 1 | 0 | 2.21
   +4 scaled          | stop = 2 ranges            |  24 |   831 |  40.6 | 1 | 0 | 2.80
   +4 scaled          | stop 44x target            |  23 |   878 |  40.2 | 1 | 0 | 2.80
   +4 scaled          | stop 50x target            |  21 |   881 |  44.0 | 1 | 0 | 2.80
   +4 scaled          | stop 200 scaled            |  21 |   881 |  44.0 | 1 | 0 | 2.80
   +1.0% of 5d range  | stop 250 scaled            |  22 |   921 |  40.0 | 2 | 0 | 2.27
   +2% of range       | stop = other side of range |  22 |   936 |  39.3 | 1 | 0 | 3.32
   +2% of range       | stop 50x target            |  22 |   939 |  39.1 | 1 | 0 | 3.32
   +4 scaled          | stop 250 scaled            |  20 |   867 |  47.0 | 1 | 0 | 2.80
   +3% of range       | stop 200 scaled            |  23 |   907 |  38.9 | 1 | 0 | 2.22
   +5 scaled          | no stop, out 16:00         |  23 |   915 |  38.5 | 1 | 0 | 2.24
   the pairs you named:
   +5 pts fixed       | stop 44x target            |  29 |  1008 |  27.0 | 1 | 0 | 1.88
   +5 scaled          | stop 44x target            |  27 |   908 |  33.0 | 1 | 0 | 2.24
   +10 pts fixed      | stop 44x target            |  78 |   546 |  15.6 | 3 | 0 | 0.94
   +10 scaled         | stop 44x target            |  59 |   658 |  19.0 | 3 | 0 | 1.12
   +5 scaled          | stop 80x target            |  23 |   977 |  35.7 | 1 | 0 | 2.24
   any of the 560 exits that loses on 16.12: 0; and has no loser 12.11-15.12: 0

## 2 - what drives his day P&L? (calendar, 150K account, 2-20 Nov; 23 Nov left out)
   number of trades                         rank corr +0.26 (p 0.352)   $ per unit: median 156.3, spread x6.4
   range size                               rank corr +0.16 (p 0.567)   $ per unit: median 0.5, spread x6.7
   5-day range                              rank corr +0.65 (p 0.009)   $ per unit: median 0.2, spread x3.8
   1m bar size before                       rank corr +0.04 (p 0.889)   $ per unit: median 5.4, spread x7.2
   run past the level in the entry minute   rank corr +0.14 (p 0.630)   $ per unit: median 10.2, spread x9.2

## 3 - sub-groups with ~762 trades and no loser
   85 conditions, 3,035 combinations of up to 3 keep the right number of trades

   exit +4 scaled / stop 300 scaled (20 losers): fewest losers with <= 2 conditions 2 (shuffled 3), with 3: 1 (shuffled 2); combos with 0: 0 (shuffled mean 0.0, as many in 2%)
      1 losers, 756 trades: range/price <= q65% + 5d range/price <= q80% + 1m bars/price > q20%
      2 losers, 770 trades: day + mss1h + not Wed
      2 losers, 770 trades: mss1h + first of its bot + range/price > q20%
      2 losers, 775 trades: mss1h + range/5d > q20% + range/price > q20%
      2 losers, 748 trades: day + mss1h + 1m bars/price > q20%
      yours: bot 1: 970 trades, 11 losers | bot 2: 904 trades, 9 losers | first of day: 818 trades, 11 losers | mss1h: 1041 trades, 6 losers | days with <= 2: 1043 trades, 9 losers

   exit +4 scaled / stop 60x target (21 losers): fewest losers with <= 2 conditions 3 (shuffled 3), with 3: 1 (shuffled 2); combos with 0: 0 (shuffled mean 0.0, as many in 0%)
      1 losers, 756 trades: range/price <= q65% + 5d range/price <= q80% + 1m bars/price > q20%
      2 losers, 775 trades: mss1h + range/5d > q20% + range/price > q20%
      2 losers, 779 trades: day + mss1h + 5d range/price <= q80%
      2 losers, 795 trades: yclose + 5d range/price <= q80% + 1m bars/price > q20%
      3 losers, 759 trades: o930 + not Thu + range/price > q20%
      yours: bot 1: 970 trades, 12 losers | bot 2: 904 trades, 9 losers | first of day: 818 trades, 12 losers | mss1h: 1041 trades, 7 losers | days with <= 2: 1043 trades, 9 losers

   exit +3% of range / stop = 2 ranges (22 losers): fewest losers with <= 2 conditions 1 (shuffled 3), with 3: 1 (shuffled 3); combos with 0: 0 (shuffled mean 0.0, as many in 2%)
      1 losers, 756 trades: range/price <= q65% + 5d range/price <= q80% + 1m bars/price > q20%
      1 losers, 731 trades: not Tue + not Fri + range/price <= q65%
      1 losers, 730 trades: mss1h + minute in window <= q65%
      1 losers, 730 trades: mss1h + minute in window <= q65%
      1 losers, 730 trades: mss1h + minute in window <= q65% + minute in window <= q80%
      yours: bot 1: 970 trades, 13 losers | bot 2: 904 trades, 9 losers | first of day: 818 trades, 11 losers | mss1h: 1041 trades, 4 losers | days with <= 2: 1043 trades, 8 losers

   exit +3% of range / stop 60x target (24 losers): fewest losers with <= 2 conditions 1 (shuffled 4), with 3: 1 (shuffled 3); combos with 0: 0 (shuffled mean 0.0, as many in 0%)
      1 losers, 730 trades: mss1h + minute in window <= q65%
      1 losers, 730 trades: mss1h + minute in window <= q65%
      1 losers, 730 trades: mss1h + minute in window <= q65% + minute in window <= q80%
      2 losers, 756 trades: range/price <= q65% + 5d range/price <= q80% + 1m bars/price > q20%
      2 losers, 754 trades: mss1h + first of its bot + 5d range/price <= q80%
      yours: bot 1: 970 trades, 15 losers | bot 2: 904 trades, 9 losers | first of day: 818 trades, 12 losers | mss1h: 1041 trades, 5 losers | days with <= 2: 1043 trades, 8 losers

   losers of the best exit (+4 scaled / stop 300 scaled) since 2 Nov: 26.11 bot 1 06:00 short 26133, best run 2.2
   1H structure agrees, chance of so few losers: +4 scaled / stop 300 scaled: 6 of 20, p 0.0190; +4 scaled / stop 60x target: 7 of 21, p 0.0339; +3% of range / stop = 2 ranges: 4 of 22, p 0.0004; +3% of range / stop 60x target: 5 of 24, p 0.0006; +4 scaled / stop = 2 ranges: 7 of 24, p 0.0082; +4 scaled / stop 44x target: 8 of 23, p 0.0366

## 4 - 16 Dec 2026
   bot 1 07:32 long 26363.25 | best run 283 pts, worst against 301 pts by 16:00; before +5 / +20 / +40: 0 / 0 / 52
   bot 1 09:52 short 26209.50 | best run 148 pts, worst against 437 pts by 16:00; before +5 / +20 / +40: 0 / 0 / 213
   bot 2 11:02 short 26177.50 | best run 116 pts, worst against 469 pts by 16:00; before +5 / +20 / +40: 3 / 12 / 12
   15m H/L: 06:00 26272/26210  06:15 26294/26249  06:30 26322/26275  06:45 26310/26280  07:00 26327/26269  07:15 26332/26270  07:30 26402/26314  07:45 26390/26345  08:00 26398/26334  08:15 26397/26326  08:30 26402/26311  08:45 26395/26328  09:00 26400/26360  09:15 26424/26352  09:30 26418/26293  09:45 26341/26178  10:00 26422/26194  10:15 26406/26290  10:30 26322/26192  10:45 26298/26198  11:00 26248/26062  11:15 26212/26100  11:30 26285/26088  11:45 26325/26242
