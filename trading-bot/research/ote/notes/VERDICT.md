# Golden OTE trader - verdict (ote_lab2.py on real NQ 2011-2026, run by the user 2026-12-09)

His claims, counted:
- "Once one news data extreme is swept, 80% of the time the other is hit": TRUE (80.9%, 1190 days) but MEANINGLESS -
  on quiet days the same thing happens 94.4% (a 1-minute bar is tiny next to the day's range).
- "Last 3 daily candles red -> be bearish", "60%+": FALSE. Same colour next day 51.6% vs a 55.6% base rate of up days.
  After 3 red the next day was red only 41.9% (i.e. green 58%).
- "10 A+ setups never failed in a row": FALSE for every mechanical version - longest losing runs 27 / 21 / 29.
- Win rates 17-25% vs his 37%.

Strategies (each chosen on 2012-19, then the RDM battery):
- S1 news data-sweep OTE (ALL/OB): 615 trades, -0.5 bp, t -0.42 -> DEAD. (NFP/OB +0.35R on 50 trades, t 0.71 = noise.)
- S2 Golden OTE v2 (NYAM/LOW/4R): 215 trades, -8.3 bp, t -3.07 -> DEAD, significantly NEGATIVE. PDA adds nothing in v2
  (-0.162R with and without), the 3-candle bias adds nothing (-0.187R without).
- S3 NY-open draw (F705): 800 trades, -1.9 bp, t -1.44 -> DEAD.
- Combined: 1499 trades, -0.174R, t -1.83.
Together with v1 (ote_lab.py, DEAD) and CONG (DEAD): no mechanical version of his model has an edge on 16 years of NQ.
What could not be tested: GEX levels, discretionary "A+" selection, SMT judgement.
