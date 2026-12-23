MFFU balances shown 525.56 816.12 1152.42 1370.20 1637.98 | sum of the days 525.56, 816.12, 1152.42, 1370.20, 1637.98 -> all five are the same account
No cents at all (gross shown, or no fee): 246.00 124.50 394.00 640.00 (150K), 224.50 and 271.50 (2.12). They say nothing about fees.
fees mod 50 cents: {'24.11': 44, '25.11': 44, '30.11': 20, '01.12': 22, '02.12': 22}
Same contracts every day at one fee -> the same remainder every day. There are 3 different ones, so the total contracts were NOT the same on all five days (MNQ only, one fee).

round-trip fees from $0.20 to $3.00 that can give all five days: 224 of 281; ruled out e.g. $0.50, $1.00, $1.90
contracts repeat every 25 (total of the day's trades), so the cents alone give N only mod 25:
   $1.34 (published for MNQ at Topstep): 24.11 N = [16, 41, 66] | 25.11 N = [16, 41, 66] | 30.11 N = [5, 30, 55] | 01.12 N = [8, 33, 58] | 02.12 N = [8, 33, 58]
   $1.88 (NinjaTrader's MES example): 24.11 N = [13, 38, 63] | 25.11 N = [13, 38, 63] | 30.11 N = [15, 40, 65] | 01.12 N = [19, 44, 69] | 02.12 N = [19, 44, 69]
   $0.78 (2 x $0.39 commission only): 24.11 N = [23, 48, 73] | 25.11 N = [23, 48, 73] | 30.11 N = [15, 40, 65] | 01.12 N = [24, 49, 74] | 02.12 N = [24, 49, 74]
   $1.52 (2 x (0.39 + 0.37)): 24.11 N = [22, 47, 72] | 25.11 N = [22, 47, 72] | 30.11 N = [10, 35, 60] | 01.12 N = [11, 36, 61] | 02.12 N = [11, 36, 61]
   $1.56 (2 x (0.39 + 0.37 + 0.02)): 24.11 N = [24, 49, 74] | 25.11 N = [24, 49, 74] | 30.11 N = [20, 45, 70] | 01.12 N = [12, 37, 62] | 02.12 N = [12, 37, 62]

one fee + one target for all days: best worst-day miss 4.7% (fee $2.46, target 3.0); random cents reach 2.6% (best 1.6%) -> no information: random cents fit as well

## NQ + MNQ mix: fee = a x r_NQ + b x r_MNQ (a, b = the day's contract totals); 16.12 (-3,515.18) adds a fee of 18 mod 50
a constant mix also leaves a constant remainder, so the mix (or the size) still changed between days
   NQ $4.28 + MNQ $1.34 (Topstep): solutions a day (of 548 mixes) 24.11 21, 25.11 21, 30.11 21, 01.12 21, 02.12 21, 16.12 24
   NQ $3.50 + MNQ $1.00 (Lucid, commission only): solutions a day (of 548 mixes) 24.11 0, 25.11 0, 30.11 0, 01.12 0, 02.12 0, 16.12 0
   NQ $5.00 + MNQ $0.50 (TPT): solutions a day (of 548 mixes) 24.11 0, 25.11 0, 30.11 0, 01.12 0, 02.12 0, 16.12 0
