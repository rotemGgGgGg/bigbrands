# Blind replay of PLAYBOOK_V1.md

`PLAYBOOK_V1.md` is locked. These tools only implement it. Spec: `PROMPT_REPLAY_TOOL.md`.

## Run (Windows cmd, from the repo)
```
cd C:\Users\User\bigbrands\trading-bot\research
python manual\make_days.py               (once: draws 250 days, writes days.csv, key\, data\)
python manual\score.py --baseline-check  (once: the baseline engine vs CONVEX_RESULTS.md)
python manual\score.py --selftest        (once: must print "OK (~0)")
cd manual
python serve.py                          then open http://localhost:8765/replay.html
```
After 40 trades, and again after 100: `python manual\score.py`

## What is where
- `days.csv`: day ids only. **`key\days_key.csv` holds the real dates and price offsets: do not open it.**
- `data\D###.json`: each day's bars, prices shifted, no dates. The server never sends the page more bars than revealed.
- `journal.csv`: one row per signal day (playbook section 4). `actions.csv`: every click. `shots\`: the screenshot taken
  before each entry.

## Why `serve.py` and not `python -m http.server`
A plain static server cannot write `journal.csv` or the screenshots, and it would hand the page the whole day file.
`serve.py` uses only the Python standard library, binds to 127.0.0.1, refuses to serve `key\`, `data\` and the journal,
and returns bars only up to the reveal point.

## Rules the page enforces
- The direction comes from the 09:45 signal: only that side's button exists.
- Entry at the close of the last revealed bar, between 09:45 and 12:00.
- The stop is checked against 0.10-0.35 ATR: widened to 0.10 if smaller, rejected if larger.
- Confidence 1-3 and a one-line reason. The screenshot is saved before any further bar is shown.
- Exit at 10R or 15:55 (stop first if both happen in the same minute). Cost 1 point. One trade a day.

## Checks done before handing over (fake data, in a scratch copy)
- **Causality:** `/api/bars?upto=K` returns exactly K bars, and the page only ever asks for the revealed count.
- **Scorer self-test:** a journal that takes the baseline trade every day gives a paired difference of exactly 0.
- **Page vs scorer:** the R the page showed equals the scorer's re-resolution from the data (1.504 = 1.504).
- **Baseline vs `research/allo/CONVEX_RESULTS.md`:** needs the real data, so run `--baseline-check` on the PC.
  Expect small differences: that file used Dukascopy 5-minute CFD bars, this uses Databento 1-minute NQ.

## Known limit
Prices are shifted, but the size of the moves still hints at the era (NQ moved ~30 points a day in 2014 and ~300 in
2026). The spec asks only for a shift, so the scale is left as it is.
