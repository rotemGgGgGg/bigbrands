# GEX daily levels (Call Wall, Put Wall, Gamma Flip) for NQ

Every morning before the New York open:

    cd C:\Users\User\bigbrands\trading-bot\research
    python gex\gex_daily.py

It prints one line, for example

    D=2026-12-18 CW=26450.00 PW=25900.00 FLIP=26120.00 CW0=26300.00 PW0=26000.00 FLIP0=26150.00

Paste that line into the TradingView indicator `gex_levels.pine` (Settings -> Inputs -> "Paste today's line").
The same run scores every earlier day (did each level hold, against 20 random levels a day) and prints the scoreboard.
Only `--score` re-prints the scoreboard without downloading anything.

Files: `history.csv` (levels per day), `scores.csv` (what price did at them), `levels/<date>.txt` (the paste line).
Cost: cents a day from Databento (printed first; the run stops above $2). Key: DATABENTO_API_KEY in your own environment.
