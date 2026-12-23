# Prop life cycle: the frozen picks on the tick year

Chosen on 2023-10-23 - 2025-12-15, bars. Judged on 2025-12-16 - 2026-12-11, real MNQ ticks. Dollars after the split and all evaluation fees, one account at a time.
Same levers = the control trades with exactly the bot's pick. Own best = the control got its own search.

## MFFU Rapid 50K

```
{"target":40,"stop":40,"timeExitMin":null,"evalMicros":24,"evalDayStop":"first green","evalTrades":2,"evalFit":false,"fundMicros":18,"fundDayStop":"none","fundTrades":2,"payout":"keep half the max loss extra","cut":"none"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":16,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":12,"fundDayStop":"none","fundTrades":99,"payout":"keep half the max loss extra","cut":"none"}
```

Selection years: net $2,890 a month. Combinations within 10 % of the best: 16 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$1,683 to $994 a month, above zero in 28%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 25% | 2 | 2% | $15 | $0 | -$85 | 8.8 | 76 | $16,093 | not recovered |
| random, same levers | 26% | 2 | 3% | $168 | $0 | -$541 (-$2,314 to $190) | 9.6 | 123 | $27,162 | 3.3 |
| clock, same levers | 27% | 2 | 3% | $132 | $0 | -$478 (-$2,192 to $2,155) | 9.9 | 140 | $29,469 | 2.8 |
| random, own best | 0% | - | 0% | $0 | $0 | -$24 | 0.1 | 0 | $209 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$24 | 0.1 | 0 | $209 | not recovered |
| his +3/+4, stop 60 | 72% | 14 | 53% | $7,365 | $10,199 | $1,037 | 0.3 | 3 | $836 | 3.6 |
| bot, entry 1 point worse | 22% | 2 | 1% | $6 | $0 | -$400 | 9.8 | 78 | $17,829 | not recovered |
| bot, floor locks only after a payout | 25% | 2 | 0% | $0 | $0 | -$179 | 9.3 | 80 | $16,929 | not recovered |
| bot, promotion price $125 | 25% | 2 | 2% | $15 | $0 | $655 | 8.8 | 76 | $9,625 | 4.7 |
| random, same levers, promotion price $125 | 26% | 2 | 3% | $168 | $0 | $263 (-$1,365 to $1,008) | 9.6 | 123 | $15,375 | 2.6 |

## MFFU Rapid 100K

```
{"target":20,"stop":60,"timeExitMin":null,"evalMicros":24,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":24,"fundDayStop":"none","fundTrades":99,"payout":"keep half the max loss extra","cut":"none"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":24,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":18,"fundDayStop":"none","fundTrades":99,"payout":"keep half the max loss extra","cut":"none"}
```

Selection years: net $2,737 a month. Combinations within 10 % of the best: 54 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$1,430 to $3,658 a month, above zero in 60%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 26% | 4 | 6% | $274 | $0 | $823 | 4.3 | 24 | $8,900 | 2.2 |
| random, same levers | 20% | 4 | 5% | $249 | $0 | -$1,217 (-$1,917 to $638) | 6.1 | 69 | $26,049 | not recovered |
| clock, same levers | 24% | 3 | 5% | $220 | $0 | -$1,592 (-$2,362 to -$313) | 7.5 | 58 | $28,464 | 3.4 |
| random, own best | 0% | - | 0% | $0 | $0 | -$41 | 0.1 | 0 | $356 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$41 (-$48 to -$41) | 0.1 | 1 | $712 | not recovered |
| his +3/+4, stop 60 | 67% | 26 | 49% | $9,923 | $0 | $1,397 | 0.3 | 3 | $1,424 | 4.0 |
| bot, entry 1 point worse | 22% | 4 | 6% | $222 | $0 | -$337 | 5.2 | 28 | $17,958 | not recovered |
| bot, floor locks only after a payout | 26% | 4 | 6% | $274 | $0 | $167 | 4.8 | 25 | $13,418 | 5.8 |

## MFFU Rapid 150K

```
{"target":20,"stop":60,"timeExitMin":null,"evalMicros":36,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":36,"fundDayStop":"none","fundTrades":99,"payout":"keep half the max loss extra","cut":"none"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":36,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":27,"fundDayStop":"none","fundTrades":99,"payout":"keep half the max loss extra","cut":"none"}
```

Selection years: net $4,456 a month. Combinations within 10 % of the best: 37 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$1,701 to $5,763 a month, above zero in 69%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 26% | 4 | 6% | $414 | $0 | $1,556 | 4.3 | 24 | $11,575 | 2.2 |
| random, same levers | 20% | 4 | 5% | $375 | $0 | -$1,381 (-$2,421 to $1,371) | 6.1 | 69 | $32,994 | not recovered |
| clock, same levers | 24% | 3 | 5% | $339 | $0 | -$1,846 (-$3,014 to $5) | 7.5 | 58 | $35,886 | 3.0 |
| random, own best | 0% | - | 0% | $0 | $0 | -$53 | 0.1 | 0 | $463 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$54 (-$63 to -$53) | 0.1 | 1 | $926 | not recovered |
| his +3/+4, stop 60 | 67% | 26 | 49% | $14,906 | $0 | $2,121 | 0.3 | 3 | $1,852 | 3.8 |
| bot, entry 1 point worse | 22% | 4 | 6% | $336 | $0 | -$125 | 5.2 | 28 | $22,233 | 6.0 |
| bot, floor locks only after a payout | 26% | 4 | 6% | $414 | $0 | $602 | 4.8 | 25 | $15,848 | 5.5 |

## MFFU Pro 50K

```
{"target":40,"stop":40,"timeExitMin":null,"evalMicros":24,"evalDayStop":"first green","evalTrades":2,"evalFit":false,"fundMicros":12,"fundDayStop":"none","fundTrades":2,"payout":"as early as possible","cut":"one stop must fit"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":16,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":12,"fundDayStop":"none","fundTrades":99,"payout":"as early as possible","cut":"one stop must fit"}
```

Selection years: net $769 a month. Combinations within 10 % of the best: 44 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$1,782 to -$262 a month, above zero in 3%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 25% | 2 | 0% | $0 | $0 | -$1,526 | 5.8 | 69 | $18,285 | not recovered |
| random, same levers | 26% | 2 | 3% | $129 | $0 | -$1,470 (-$1,850 to -$1,122) | 6.6 | 90 | $23,850 | not recovered |
| clock, same levers | 27% | 2 | 2% | $94 | $0 | -$1,035 (-$2,097 to $420) | 6.8 | 102 | $27,295 | not recovered |
| random, own best | 0% | - | 0% | $0 | $0 | -$30 | 0.1 | 0 | $265 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$30 | 0.1 | 0 | $265 | not recovered |
| his +3/+4, stop 60 | 72% | 14 | 40% | $1,098 | $0 | $324 | 0.5 | 3 | $1,060 | 4.4 |
| bot, entry 1 point worse | 22% | 2 | 0% | $0 | $0 | -$1,857 | 7.0 | 86 | $22,790 | not recovered |
| bot, promotion price $159 | 25% | 2 | 0% | $0 | $0 | -$916 | 5.8 | 69 | $10,971 | not recovered |
| random, same levers, promotion price $159 | 26% | 2 | 3% | $129 | $0 | -$769 (-$1,110 to -$342) | 6.6 | 90 | $14,310 | not recovered |

## MFFU Pro 100K

```
{"target":40,"stop":40,"timeExitMin":null,"evalMicros":18,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":12,"fundDayStop":"none","fundTrades":2,"payout":"wait for half the max loss","cut":"one stop must fit"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":24,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":18,"fundDayStop":"none","fundTrades":99,"payout":"wait for half the max loss","cut":"one stop must fit"}
```

Selection years: net $724 a month. Combinations within 10 % of the best: 26 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$1,673 to $1 a month, above zero in 5%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 20% | 8 | 2% | $39 | $0 | -$990 | 3.5 | 29 | $13,503 | not recovered |
| random, same levers | 21% | 6 | 4% | $162 | $0 | -$1,340 (-$1,838 to -$806) | 3.9 | 55 | $22,456 | not recovered |
| clock, same levers | 16% | 5 | 2% | $107 | $0 | -$1,635 (-$2,402 to $238) | 4.9 | 72 | $29,273 | not recovered |
| random, own best | 0% | - | 0% | $0 | $0 | -$46 | 0.1 | 0 | $401 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$46 (-$55 to -$46) | 0.1 | 1 | $802 | not recovered |
| his +3/+4, stop 60 | 67% | 26 | 40% | $1,543 | $0 | $465 | 0.5 | 3 | $1,604 | 4.6 |
| bot, entry 1 point worse | 16% | 7 | 2% | $28 | $0 | -$1,519 | 4.1 | 34 | $17,123 | not recovered |

## MFFU Pro 150K

```
{"target":40,"stop":40,"timeExitMin":null,"evalMicros":27,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":27,"fundDayStop":"none","fundTrades":2,"payout":"wait for half the max loss","cut":"one stop must fit"}
his: {"target":4,"stop":60,"timeExitMin":null,"evalMicros":36,"evalDayStop":"none","evalTrades":99,"evalFit":false,"fundMicros":27,"fundDayStop":"none","fundTrades":99,"payout":"wait for half the max loss","cut":"one stop must fit"}
```

Selection years: net $2,216 a month. Combinations within 10 % of the best: 23 of 3,674,160. Tick year reshuffled in 10-day blocks: 90 % range -$2,598 to -$414 a month, above zero in 3%.

| version | pass | days to pass | first payout | mean paid per account | median | net a month | accounts a month | worst burn run | cash aside | months to recover |
|---|---|---|---|---|---|---|---|---|---|---|
| bot | 20% | 8 | 0% | $0 | $0 | -$2,189 | 3.9 | 48 | $26,736 | not recovered |
| random, same levers | 21% | 6 | 3% | $272 | $0 | -$2,298 (-$2,677 to -$1,203) | 4.3 | 58 | $32,863 | not recovered |
| clock, same levers | 16% | 5 | 2% | $172 | $0 | -$2,599 (-$3,634 to $543) | 5.3 | 73 | $41,218 | not recovered |
| random, own best | 0% | - | 0% | $0 | $0 | -$63 | 0.1 | 0 | $557 | not recovered |
| clock, own best | 0% | - | 0% | $0 | $0 | -$64 (-$76 to -$63) | 0.1 | 1 | $1,114 | not recovered |
| his +3/+4, stop 60 | 67% | 26 | 42% | $2,449 | $0 | $525 | 0.3 | 2 | $1,671 | 5.9 |
| bot, entry 1 point worse | 16% | 7 | 0% | $0 | $0 | -$2,569 | 4.6 | 55 | $30,635 | not recovered |
