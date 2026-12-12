"""TIME MAP - WHEN in the day does the market go up or down? The zone map asked "at which price"; this asks "at which time".
For every 15-minute slot of the 24-hour session (18:00 -> 17:00 New York) and every market: the average move in that slot
(in basis points), its t, and the share of days it was up - on 2018-2023 (find), 2024-2025 (judge) and the Chrysos year.
Then the CONDITIONAL map, the trader's question: given how the day has gone so far (from the 18:00 open or the 09:30 open
up / down, by more than 0.5 x yesterday's range or not), does the next slot lean one way? Each condition x slot is
judged against itself on the next period - a slot counts only if it keeps its sign and |t| >= 2 on BOTH later periods.
    python pipe\\time_map.py [NQ|GOLD]   -> pipe\\out\\time_map_<market>.md
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm
PER = dict(find=("2018-01-01", "2023-12-31"), judge=("2024-01-01", "2025-12-11"), chrysos=("2025-12-12", "2026-12-31"))
SLOT = 15
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return (x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0), len(x)


def run(market):
    S = load(market, since="2017-12-01"); rows = []
    T0 = hm("09:30")
    for i in range(1, len(S)):
        s, y = S[i], S[i - 1]; c = s["c"]; o = s["o"]
        rg = y["h"][T0:hm("16:00")].max() - y["l"][T0:hm("16:00")].min()
        if rg <= 0: continue
        for a in range(0, 1380 - SLOT + 1, SLOT):
            b = a + SLOT - 1
            ret = (c[b] / (c[a - 1] if a else o[0]) - 1) * 1e4               # bp, close of the slot vs the close before it
            so_far = c[a - 1] - o[0] if a else 0.0                           # since 18:00
            rth = (c[a - 1] - o[T0]) if a > T0 else np.nan                    # since 09:30 (after it)
            rows.append(dict(d=s["d"], slot=a, ret=ret, eth=np.sign(so_far) * (1 + (abs(so_far) > 0.5 * rg)), rth=np.nan if np.isnan(rth) else np.sign(rth) * (1 + (abs(rth) > 0.5 * rg))))
    D = pd.DataFrame(rows)
    def label(a): return f"{(a + 18 * 60) // 60 % 24:02d}:{(a + 18 * 60) % 60:02d}"
    say(f"TIME MAP {market} | {D.d.min().date()} -> {D.d.max().date()} | {SLOT}-minute slots, New York time | bp = basis points of price")
    say("\n## unconditional: slot | find: mean bp, t, up% | judge | chrysos   (shown: |t| >= 2 on find)")
    keep = []
    for a, g in D.groupby("slot"):
        cells, ts = [], []
        for p, (x0, x1) in PER.items():
            x = g[(g.d >= x0) & (g.d <= x1)].ret; t, n = tstat(x); ts.append(t)
            cells.append(f"{x.mean():+6.2f} t {t:+5.1f} up {100 * (x > 0).mean():3.0f}%")
        if abs(ts[0]) >= 2: say(f"  {label(a)}  | " + " | ".join(cells) + ("   <- HOLDS" if np.sign(ts[1]) == np.sign(ts[0]) == np.sign(ts[2]) and abs(ts[1]) >= 2 and abs(ts[2]) >= 1 else ""))
    for cond, nm in (("eth", "since 18:00"), ("rth", "since 09:30")):
        say(f"\n## conditional on the day {nm}: -2 down big, -1 down, +1 up, +2 up big (big = > 0.5 x yesterday's range)  (shown: |t| >= 3 on find)")
        for (a, k), g in D.dropna(subset=[cond]).groupby(["slot", cond]):
            if k == 0: continue
            cells, ts, ns = [], [], []
            for p, (x0, x1) in PER.items():
                x = g[(g.d >= x0) & (g.d <= x1)].ret; t, n = tstat(x); ts.append(t); ns.append(n)
                cells.append(f"{x.mean():+6.2f} t {t:+5.1f} n {n:4d}")
            if abs(ts[0]) >= 3 and ns[0] >= 100:
                hold = np.sign(ts[1]) == np.sign(ts[0]) == np.sign(ts[2]) and abs(ts[1]) >= 2 and abs(ts[2]) >= 1
                say(f"  {label(a)} day {int(k):+d} | " + " | ".join(cells) + ("   <- HOLDS" if hold else ""))
    say("\nRead: a slot that HOLDS keeps its sign on all three periods (|t| >= 2 on find and judge, >= 1 in the Chrysos year)."
        "\nThat is the trader's 'where does the chart go' - next: trade only those slots, with the costs, in run.py.")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"time_map_{market}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "NQ")
