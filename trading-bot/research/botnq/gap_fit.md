trades 1876, 2023-10-16 -> 2026-12-16 | losers +3/-60: 55 (25 Jul 2025 - 15 Dec 2026: 25), +4/-60: 74 (25 Jul 2025 - 15 Dec 2026: 36), +3/-50: 65 (25 Jul 2025 - 15 Dec 2026: 26)
inside-bar order: whole entry bar counted against us (3, 60) 115, (4, 60) 134 | target always first, in bars of 1 / 2 / 5 / 15 min: +3/-60: 43 / 43 / 43 / 41 | +4/-60: 63 / 63 / 63 / 60
chance of 0 losers in those 814 trades at the rebuilt bot's own rate 2.9%: 3.0e-11

## 1 - news. Left = losers that remain in 38 months (in brackets 25 Jul 2025 - 15 Dec 2026); p = chance that removing as many random trades catches that many losers
   calendar check: 08:30 bar / normal bar, median: release days 12.3, other days 1.9
   day of NFP                             removes   94 trades (  5%) | +3/-60: 4/55 losers, p 0.296, left 51 (25) | +4/-60: 6/74 losers, p 0.162, left 68 (34) | +3/-50: 5/65 losers, p 0.223, left 60 (26)
   day of CPI                             removes   95 trades (  5%) | +3/-60: 9/55 losers, p 0.001, left 46 (21) | +4/-60: 10/74 losers, p 0.003, left 64 (31) | +3/-50: 9/65 losers, p 0.005, left 56 (22)
   day of PPI                             removes   87 trades (  5%) | +3/-60: 0/55 losers, p 1.000, left 55 (25) | +4/-60: 1/74 losers, p 0.972, left 73 (36) | +3/-50: 0/65 losers, p 1.000, left 65 (26)
   day of retail sales                    removes   88 trades (  5%) | +3/-60: 2/55 losers, p 0.741, left 53 (25) | +4/-60: 4/74 losers, p 0.461, left 70 (35) | +3/-50: 2/65 losers, p 0.820, left 63 (26)
   day of ISM (by rule)                   removes  170 trades (  9%) | +3/-60: 4/55 losers, p 0.750, left 51 (22) | +4/-60: 6/74 losers, p 0.676, left 68 (31) | +3/-50: 5/65 losers, p 0.717, left 60 (22)
   day of JOLTS                           removes   81 trades (  4%) | +3/-60: 1/55 losers, p 0.915, left 54 (24) | +4/-60: 3/74 losers, p 0.630, left 71 (34) | +3/-50: 2/65 losers, p 0.782, left 63 (24)
   day of FOMC                            removes   53 trades (  3%) | +3/-60: 1/55 losers, p 0.798, left 54 (24) | +4/-60: 2/74 losers, p 0.628, left 72 (34) | +3/-50: 2/65 losers, p 0.556, left 63 (25)
   day of any 08:30 release               removes  345 trades ( 18%) | +3/-60: 15/55 losers, p 0.065, left 40 (21) | +4/-60: 20/74 losers, p 0.040, left 54 (28) | +3/-50: 16/65 losers, p 0.126, left 49 (22)
   any release day, all seven             removes  592 trades ( 32%) | +3/-60: 20/55 losers, p 0.261, left 35 (16) | +4/-60: 28/74 losers, p 0.145, left 46 (21) | +3/-50: 23/65 losers, p 0.291, left 42 (16)
   entry within 15 min of the release     removes  124 trades (  7%) | +3/-60: 9/55 losers, p 0.009, left 46 (24) | +4/-60: 10/74 losers, p 0.021, left 64 (34) | +3/-50: 10/65 losers, p 0.009, left 55 (25)
   same, or still open at the release     removes  126 trades (  7%) | +3/-60: 11/55 losers, p 0.001, left 44 (23) | +4/-60: 12/74 losers, p 0.003, left 62 (33) | +3/-50: 12/65 losers, p 0.001, left 53 (24)
   every day, entry 08:15-08:45 / 09:45-10:15 removes  616 trades ( 33%) | +3/-60: 23/55 losers, p 0.099, left 32 (16) | +4/-60: 27/74 losers, p 0.286, left 47 (24) | +3/-50: 28/65 losers, p 0.051, left 37 (17)
   his own charted trades on release days: 4 of 25 (2026-11-17, 2026-12-01), within 15 min of the release: 0; plus three on 16 Dec 2026 = retail sales day
   his November calendar on release days: 2 Nov ISM $167.5; 3 Nov JOLTS $184.5; 4 Nov ISM $113; 6 Nov NFP $63; 10 Nov CPI $432.5; 13 Nov PPI $529; 17 Nov retail $124.5

## 2 - range width, fifths fixed before looking (ranked inside each bot): losers / trades
   range / price        narrow -> wide: +3/-60 16/15/9/6/9 (p 0.148) | +4/-60 22/20/10/10/12 (p 0.050) | +3/-50 19/18/11/7/10 (p 0.076)
      +3/-60 by half: first 10/8/4/3/2, second 6/7/5/3/7; dropping the first half's worst two fifths leaves 15 of 28 in the second half (random: 17)
   drop narrowest + widest fifth          removes  750 trades ( 40%) | +3/-60: 25/55 losers, p 0.240, left 30 (12) | +4/-60: 34/74 losers, p 0.171, left 40 (19) | +3/-50: 29/65 losers, p 0.257, left 36 (13)
   drop widest two fifths                 removes  751 trades ( 40%) | +3/-60: 15/55 losers, p 0.984, left 40 (16) | +4/-60: 22/74 losers, p 0.977, left 52 (21) | +3/-50: 17/65 losers, p 0.994, left 48 (17)
   range / 5-day range  narrow -> wide: +3/-60 19/11/9/8/8 (p 0.087) | +4/-60 23/18/13/11/9 (p 0.059) | +3/-50 23/14/9/10/9 (p 0.022)
      +3/-60 by half: first 12/5/3/4/3, second 7/6/6/4/5; dropping the first half's worst two fifths leaves 15 of 28 in the second half (random: 17)
   drop narrowest + widest fifth          removes  749 trades ( 40%) | +3/-60: 27/55 losers, p 0.103, left 28 (14) | +4/-60: 32/74 losers, p 0.316, left 42 (24) | +3/-50: 32/65 losers, p 0.077, left 33 (15)
   drop widest two fifths                 removes  752 trades ( 40%) | +3/-60: 16/55 losers, p 0.968, left 39 (17) | +4/-60: 20/74 losers, p 0.994, left 54 (24) | +3/-50: 19/65 losers, p 0.976, left 46 (17)
   5-day range / price  narrow -> wide: +3/-60 11/12/10/11/11 (p 0.999) | +4/-60 13/16/16/13/16 (p 0.953) | +3/-50 11/15/13/15/11 (p 0.871)
      +3/-60 by half: first 6/5/7/7/2, second 5/7/3/4/9; dropping the first half's worst two fifths leaves 21 of 28 in the second half (random: 17)
   drop narrowest + widest fifth          removes  750 trades ( 40%) | +3/-60: 22/55 losers, p 0.551, left 33 (13) | +4/-60: 29/74 losers, p 0.601, left 45 (19) | +3/-50: 22/65 losers, p 0.877, left 43 (14)
   drop widest two fifths                 removes  751 trades ( 40%) | +3/-60: 22/55 losers, p 0.554, left 33 (13) | +4/-60: 29/74 losers, p 0.604, left 45 (19) | +3/-50: 26/65 losers, p 0.550, left 39 (14)

## 3 - 1H structure over all 38 months
   trades against the 1H structure        removes  833 trades ( 44%) | +3/-60: 26/55 losers, p 0.382, left 29 (11) | +4/-60: 37/74 losers, p 0.192, left 37 (16) | +3/-50: 29/65 losers, p 0.535, left 36 (12)
   2023: all 134 trades 8 losers | with 1H 70 trades 5 losers
   2024: all 596 trades 16 losers | with 1H 329 trades 10 losers
   2025: all 584 trades 14 losers | with 1H 320 trades 7 losers
   2026: all 562 trades 17 losers | with 1H 324 trades 7 losers

## 4 - everything together (trades kept, losers)
   1H + no release days                      729 trades | +3/-60 21 losers (7 since Jul 2025; random would leave 21) | +4/-60 24 losers (9 since Jul 2025; random would leave 29) | +3/-50 26 losers (7 since Jul 2025; random would leave 25)
   1H + no 08:30 release days                862 trades | +3/-60 23 losers (9 since Jul 2025; random would leave 25) | +4/-60 29 losers (13 since Jul 2025; random would leave 34) | +3/-50 30 losers (10 since Jul 2025; random would leave 30)
   1H + not the two widest fifths            590 trades | +3/-60 22 losers (8 since Jul 2025; random would leave 17) | +4/-60 27 losers (11 since Jul 2025; random would leave 23) | +3/-50 29 losers (9 since Jul 2025; random would leave 20)
   1H + no release days + not widest two     412 trades | +3/-60 15 losers (5 since Jul 2025; random would leave 12) | +4/-60 18 losers (7 since Jul 2025; random would leave 16) | +3/-50 20 losers (5 since Jul 2025; random would leave 14)
   no release days + not widest two          771 trades | +3/-60 24 losers (9 since Jul 2025; random would leave 23) | +4/-60 33 losers (12 since Jul 2025; random would leave 30) | +3/-50 29 losers (9 since Jul 2025; random would leave 27)

## 5 - risk
   +3/-60: break-even win rate 95.2%, with $1.34 a round trip 96.3%; one loser = 26 winners; 31 MNQ x 60 x $2 = $3,720 + fees $42
   +4/-60: break-even win rate 93.8%, with $1.34 a round trip 94.8%; one loser = 18 winners; 31 MNQ x 60 x $2 = $3,720 + fees $42
   loss limit $1,000: at most 8 MNQ survive ONE 60-point stop, 4 survive two; one-stop size earns $37 per +3 winner
   loss limit $1,500: at most 12 MNQ survive ONE 60-point stop, 6 survive two; one-stop size earns $56 per +3 winner
   loss limit $2,000: at most 16 MNQ survive ONE 60-point stop, 8 survive two; one-stop size earns $75 per +3 winner
   loss limit $4,500: at most 37 MNQ survive ONE 60-point stop, 18 survive two; one-stop size earns $172 per +3 winner
   +3/-60 history: 55 losers in 38 months = one in 34 trades; two losers within 10 trades: 15 times, same day 0

## 6 - his own numbers against each other (assumes the same size in both versions)
   new version: $143,000 / 762 = $188 a winner. 16 Dec: one loser and two winners = -$3,515 -> a loser of about $3,891 = 21 winners
   old version, 1,777 trades and $146,000: with that loser size it needs 46 losers, not 22; 22 losers would need $8,334 each
   rebuilt +3/-60 on 1,777 trades: 52 losers, net 683 winners; his $146,000 = 778 winners
   room for a hidden filter in the old version: 1876 rebuilt trades against his 1,777 = 99 to remove, and 33 of the 55 losers would have to be among them
   targets / stops with the same loser-to-winner ratio: +1/-21 87 losers; +1.5/-31 58 losers; +2/-41 47 losers; +2.5/-52 53 losers; +3/-62 50 losers

## 7 - does '762 winners, 0 losers' survive the touch entry and the 60-point stop? 1-minute bars, stop to entry from the bar after +1
   +3/-60: all 1876: 1459 winners, 398 at entry, 19 losers | with 1H 1043: 819 winners, 214 at entry, 10 losers
   +3/-300: all 1876: 1476 winners, 398 at entry, 2 losers | with 1H 1043: 827 winners, 214 at entry, 2 losers
   +4/-60: all 1876: 1288 winners, 569 at entry, 19 losers | with 1H 1043: 720 winners, 313 at entry, 10 losers
   +4/-300: all 1876: 1304 winners, 570 at entry, 2 losers | with 1H 1043: 727 winners, 314 at entry, 2 losers
