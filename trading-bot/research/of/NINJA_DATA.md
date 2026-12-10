# NinjaTrader tick/replay history on Rotem's PC (read-only check, 2026-12-10)

Location: `C:\Users\User\Documents\NinjaTrader 8\db\`. Nothing was moved, copied or deleted.
Dates are taken from the file names (NinjaTrader names files by day or hour).

## Short answer
Very little NQ tick history: **4 days of NQ 12-26 market replay** (Dec 1-4 2026) and **3 days of MNQ 12-26 tick** (Oct 5-7 2026).

## db\tick (historical tick, *.Last.ncd = trades only, no bid/ask files)
| Contract | First | Last | Files | Size |
|---|---|---|---|---|
| MNQ 12-26 | 2026-10-05 02:00 | 2026-10-07 18:00 | 63 hourly files | 19.5 MB |

No NQ folder in db\tick.

## db\replay (Market Replay, *.nrd = full L1/L2 tape incl. bid/ask)
| Contract | First | Last | Files | Size |
|---|---|---|---|---|
| NQ 12-26 | 2026-12-01 | 2026-12-04 | 4 daily files (11.1, 10.4, 13.7, 56.8 MB) | 92.0 MB |

Note: 20261204.nrd is 5x the others (56.8 MB); possibly includes depth or a busy day. Not inspected.

## Context: other NQ data in db (not tick)
- db\minute: NQ 12-26 2026-11-25..2026-12-04 (9 files); MNQ 12-26 2026-10-02..2026-12-03; MNQ 03-26 2025-12-11..2026-03-20; MNQ 12-25 2025-11-27..2025-12-14. Folders `NQ`, `MNQ`, `MNQ ##-##` hold no files.
- db\day: daily bars for NQ contracts 12-16 through 12-26 and MNQ 06-19 through 12-26 (folders only listed).
