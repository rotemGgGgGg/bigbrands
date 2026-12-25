# HOD/LOD map - what the seller's indicator is (decoded from his screenshots)

Seller: TikTok account "Adx" (posts Sep-Dec 2026). Sells a paid TradingView indicator ("comment zones and I'll send details").
Pitch: "algorithmic HOD/LOD levels", "volatility math", "15,000 Monte Carlo sessions", "OU mean reversion", "Bayesian
sweep and reclaim", "zones fixed at the start of the day, never move", trade examples 12R / 15R fading a zone.
Do not copy his name, look or wording - our version gets its own name and design.

## Screens (screens/NN.png)
| file | what |
|---|---|
| 15 | NQ 15m, session 1 Oct 2026 - all lines labelled (HOD 88/80/64 %, LOD 58/80/88 %, zones ~0.42 / ~0.54 / ~0.14) |
| 20 | NQ, 30 Sep 2026 | 19 | NQ, 29 Sep 2026 | 18 | NQ, 24 Sep 2026 | 21 | NQ, 18 Sep 2026 | 22 | NQ, 14 Sep 2026 (Sep contract) |
| 13, 14 | ES 5m, 3 Dec 2026 - two trades shown as "12rr $2400" and "15rr $3000" (long from the low zone) |
| 01, 05, 16, 23 | GC (gold) 5m/15m - same zones on gold; 23 = "indicator today", 16 Nov 2026 |
| 10 | YM-like index ~51,000 - "spiked into the HOD zone, then dropped to the LOD zone" |
| 03, 17 | NQ - lines without labels (older version?) |
| 02 | zoom on the grey tag at the session line: "n=10" (other screens: "51 \| n=16", "=31") |
| 06 | his formula slide: y axis "normalized deviation from open (sigma)", zones at +-sigma_A, +-sigma_B, lines sigma_high / sigma_low |
| 07, 08, 09, 11, 12 | marketing slides: GBM Monte Carlo (sigma_day 1.4 %), OU density, Bayesian update after sweep+reclaim, histogram "84 % close below +1 sigma", IV surface |
| 04 | gold spot SELL arrow example |

## Decoded (fits every labelled screen to ~2 points)
- Anchor: the CME session open at 18:00 New York (the blue dashed line). The open implied by the lines equals the data's 18:00
  open within 0-3 points on 18 Sep, 24 Sep, 29 Sep, 30 Sep, 1 Oct (NQ) and 3 Dec (ES). 14 Sep is off by one contract roll.
- Every line = open +- k x sigma (one sigma per day, same for up and down):
  - p % lines: k = PhiInv((1+p)/2) - the reflection principle, P(max of a random walk > k sigma) = 2(1 - Phi(k)).
    HOD 64 % = 0.9154, LOD 58 % = 0.8064, 80 % = 1.2816, 88 % = 1.5548 (the % = chance the day does NOT pass it).
  - zone A up 0.745-0.855 sigma (label ~0.40-0.48), zone A down 0.560-0.645 sigma (label ~0.52-0.57), zone B both sides
    1.350-1.555 sigma (label ~0.12-0.15). The "~p" label is about the touch probability of the zone.
- Sigma in points (from the lines): 14 Sep 280.6 | 18 Sep 274.2 | 24 Sep 270.8 | 29 Sep 333.2 | 30 Sep 274.8 | 1 Oct 288.7 |
  ES 3 Dec 65.4 (0.88-1.09 % of price). Lead, not proven: close to a smoothed (EWMA, lambda ~0.97) 5-minute realized
  volatility divided by ~1.2; 29 Sep does not fit, so a regime adjustment ("n=16" = similar days) is likely.
- Grey box: the Asia-session range as it forms (~20:00-01:00 NY) with a stepping running low/high. Not used by the lines.
- Coloured candles (magenta / purple / blue-teal) appear on the NQ posts at the strongest pushes into a zone and at the turn.
  Looks like "vector candles" (relative-volume / volume x spread colouring, PVSRA style). Unverified.
