# Liel Koppel's method, from his own videos (transcripts pasted by the user, 9 Dec 2026)

Source: two YouTube videos of his (a Deepcharts tutorial on volume profile + big trades; a live Bookmap session on a
Lucid live account). Only what he says is written here; nothing is added. What can be tested from trade prints is
pre-registered as O8 in PLAN.md.

## Video 1: volume profile + big trades (Deepcharts)
- Draw a volume profile over a chosen leg ("range"). Value area = 68 % of the volume.
- Below VAL = discount: look to buy. Above VAH = premium: look to sell. POC and VWAP: not used.
- Context: after a leg up, wait for the pullback to that leg's VAL and buy there (mirror for shorts).
- Only what happens to the RIGHT of the profile counts.
- Confirmation = absorption: a big red (sell) market bubble that trades below VAL, and price then goes the other way.
  His example: 75 minis sold at VAL, price went up. "Big trades" filter: minimum 30 contracts.
- Stop at the absorption (or under the wick); target the top of the leg (about 1:3) or further; low-volume nodes optional.

## Video 2: live session (Bookmap)
- Does not trade the first ~20 minutes of New York; starts looking around 09:50 New York.
- Bubbles: 30 contracts minimum in New York, 20 on quiet days, never under 20.
- Setup: market orders hit a resting block (orange / red liquidity) and price goes the other way (absorption), then
  the absorbing side "loads" new limit blocks; he enters with a limit order on such a block.
- Stop 10 points (40 ticks), moved to breakeven quickly after the reaction; target = the next big liquidity block
  (often a round number, e.g. 29,800). Trades with the side in control (CVD and where liquidity sits as bias).
- Claims: win rate about 35-40 %, average winner 1:5 to 1:7 and more.
- Risk: 1 contract, $600 a day = three 10-point stops. Stops after the session's target is reached. Waits after news.
- The session shown: one stop (-$200), one winner (about 44-53 points, he first said ~$800; the Lucid account showed
  +$650 net for the day), one breakeven. One day says nothing about the claims above.

## What can and cannot be tested
- Testable from trade prints with the aggressor side (NinjaTrader tick export with bid / ask, or Databento trades):
  big market orders, absorption (big prints and price going the other way), value area, the 10-point stop, the
  breakeven move, round-number targets, the 09:50 start. -> O8.
- NOT testable from trade prints: resting "blocks" (heatmap liquidity), "loading", spoofing. That needs order-book
  history (Databento MBP-10 / MBO), which we do not have. The leg he draws the profile over is his choice (discretion).
