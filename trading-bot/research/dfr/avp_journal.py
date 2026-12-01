"""Live journal of the user's AVP open-fail trades (discretion, not the mechanical rule - that one has no edge, see
avp_open_fail.py). Write the row BEFORE the entry fills (entry, stop, target); fill 'exit' when it is closed.
Also log setups you SKIP (taken=no, exit = where it would have gone): the skill is the filter - taken vs skipped is the test.
'why' = one line, in your words; later it becomes features.
Cost 2.25 pt per trade (MNQ-style). Verdict only after 30 closed trades: avg R > 0 and t >= 2.

    python dfr\\avp_journal.py
"""
import os, csv, math
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avp_journal.csv")
COST = 2.25
R = []
for r in csv.DictReader(open(F, encoding="utf-8")):
    if not r["exit"].strip() or r.get("taken", "yes").strip().lower() == "no": continue
    d = 1 if r["side"].strip().lower() == "long" else -1
    e, st, x = float(r["entry"]), float(r["stop"]), float(r["exit"])
    R.append(((x - e) * d - COST) / abs(e - st))
n = len(R)
if not n: raise SystemExit("no closed trades yet")
m = sum(R) / n; sd = math.sqrt(sum((x - m) ** 2 for x in R) / (n - 1)) if n > 1 else float("nan")
t = m / sd * math.sqrt(n) if n > 1 and sd > 0 else float("nan")
print(f"{n} closed trades | win {100 * sum(x > 0 for x in R) / n:.0f}% | avg R {m:+.2f} | total {sum(R):+.1f}R | t {t:.2f}")
print("verdict: " + (f"too early ({n}/30)" if n < 30 else ("EDGE (live)" if m > 0 and t >= 2 else "no edge yet")))
