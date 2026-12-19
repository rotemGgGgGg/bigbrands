# Lucid (LucidFlex) rules — what is confirmed

Source: Lucid human support, written answers, 19 Dec 2026 (after the Lucid AI agent could not answer).

| # | Topic | Answer |
|---|---|---|
| 1 | DLL | Counts UNREALIZED P&L (open loss inside a trade). Soft breach: blocked until next session. |
| 2 | MLL | End of day; intraday drawdown only on the Daily accounts. Locks at start + $100. |
| 3 | Automation | Automation allowed, but the API is not supported: execution must be manual. |
| 4 | Accounts | Max 10 accounts total, of which max 5 funded. |
| 5 | Same computer / VPS / IP | Allowed. |
| 6 | Rebuy after a breach | Allowed right away. |
| 7 | Eval consistency 40 % | Not a fail: keep trading until the best day is under 40 % of profit. |
| 8 | Funded green days | Need not be consecutive; minimum profit per day depends on account size. |
| 9 | Payouts | Usually sent within 15 minutes. |
| 10 | Flat window | No positions 16:45 - 18:00 ET (no holding through the daily break). |
| 11 | News | Restricted only on the Daily funded account. |
| 12 | Prohibited | Hedging, coordinated trading, multiple emails (one person = one email). |
| 13 | 25K | Target $1,250, MLL $1,000, DLL $600, max 2 minis (20 micros), payout cap $1,000. Price not given. |

From the site / AI agent (not contradicted): 50K / 100K / 150K targets $3k / $6k / $9k, MLL $2k / $3k / $4.5k,
DLL $1.2k / $1.8k / $2.7k; payout min $500, up to 50 % of profit, caps $2k / $2.5k / $3k; 5 payouts then live; split 90 %.

Follow-up answers (Lucid human support, 19 Dec 2026):
- A trade copier across one's OWN accounts is allowed ("as long as it is you").
- Execution must be manual: a strategy running inside the platform (NinjaTrader strategy, auto orders) is NOT allowed.
  On Lucid every entry is clicked by a person; signals may come from our code, and a copier may mirror the click.

What it means for our research:
- prop_factory.py default (PF_INTRA=1, DLL counts the open loss) matches rule 1: the post-fix 50K result stands.
- At most 5 funded at once caps the multi-account plan.
- The Algo legs that hold through 16:45-18:00 (ASIA-VXN starts 18:00 ok; R54 week-long and R58 overnight are not) cannot run at Lucid.
