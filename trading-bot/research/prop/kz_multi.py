"""Kill-zone wall on EVERY kill zone - aiming at several trades a day (the goal: a payout inside a month).
Level sources (same weekday, last 4 weeks, high / low / middle of the box), New York time:
  asia 20:00-00:00 | london 02:00-05:00 | ny_am 07:00-10:00 | lunch 12:00-12:45 | ny_pm 13:30-16:00
Check times (each opens its own window until the next one): 02:00, 09:30, 12:00, 13:30 (window ends 16:00).
At a check: nearest level of that source, 5-80 pts away; first touch inside the window -> fade, +20 / -100 (the frozen
exit) and +15 / -60 (one loss = 4 wins, fits bigger size under the $600 DLL).
Every source x check cell scored on 2023-24 and 2025-26. Then the BOOK: all cells positive on 2023-24, traded together
on 2025-26 -> trades a day, win rate, and per month with 2 MNQ: net $ and how many months reach +$250 with 3 green days.
Placebo for the book: the same with every level moved 20-60 pts at random (10 runs).
    python prop\\kz_multi.py     (~10-20 min)  -> prop\\kz_multi_results.txt
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from hunt2 import paths, trade, COST
J = lambda hh, mm: (hh * 60 + mm - 18 * 60) % 1440
SRC = {"asia": (J(20, 0), J(0, 0)), "london": (J(2, 0), J(5, 0)), "ny_am": (J(7, 0), J(10, 0)), "lunch": (J(12, 0), J(12, 45)), "ny_pm": (J(13, 30), J(16, 0))}
CHK = {"02:00": (J(2, 0), J(9, 30)), "09:30": (J(9, 30), J(12, 0)), "12:00": (J(12, 0), J(13, 30)), "13:30": (J(13, 30), J(16, 0))}
EXITS = ((20, 100), (15, 60)); USD2 = 4.0                    # 2 MNQ = $4 a point


def events(S, src, chk, y0, y1, shift=None):
    wd = [s["d"].weekday() for s in S]; ev = []; a, b = SRC[src]; k0, k1 = CHK[chk]
    for i in range(30, len(S)):
        s = S[i]
        if not y0 <= s["d"].year <= y1: continue
        days = [j for j in range(i - 1, i - 30, -1) if wd[j] == wd[i]][:4]
        if len(days) < 4: continue
        L = []
        for j in days:
            hh, ll = S[j]["h"][a:b].max(), S[j]["l"][a:b].min(); L += [hh, ll, (hh + ll) / 2]
        if shift is not None: L = [x + shift.choice([-1, 1]) * shift.uniform(20, 60) for x in L]
        h, l, c = s["h"], s["l"], s["c"]; px = c[k0 - 1]; lv = min(L, key=lambda x: abs(x - px)); d = abs(lv - px)
        if not 5 <= d <= 80: continue
        sd = int(np.sign(lv - px)); hit = np.nonzero((h[k0:k1] >= lv) if sd == 1 else (l[k0:k1] <= lv))[0]
        if len(hit): ev.append((i, k0 + hit[0], -sd, float(lv), True))
    return ev


def results(S, ev, tp, sl):
    P = paths(S, ev); return [(e[0], e[1], trade(p[0], tp, sl)[0]) for e, p in zip(ev, P) if p[0] is not None]


def months(S, trades):
    """per calendar month: net $ (2 MNQ) and whether it reaches +$250 with >= 3 green days"""
    by = {}
    for i, k, r in trades:
        m = S[i]["d"].strftime("%Y-%m"); by.setdefault(m, {}).setdefault(i, 0.0); by[m][i] += r * USD2
    net = {m: sum(d.values()) for m, d in by.items()}; ok = {m: net[m] >= 250 and sum(v > 0 for v in d.values()) >= 3 for m, d in by.items()}
    return net, ok


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); L_ = ["Kill-zone wall on every kill zone - NQ 2023-26 (pts per trade after cost)", "",
                      f"{'source':7} {'check':6} {'exit':8} | {'23-24 n':>7} {'win':>6} {'avg':>6} | {'25-26 n':>7} {'win':>6} {'avg':>6} | 1 loss ="]
    cells = []
    for src in SRC:
        for chk in CHK:
            for tp, sl in EXITS:
                row = dict(src=src, chk=chk, tp=tp, sl=sl)
                for per, (y0, y1) in (("is", (2023, 2024)), ("oos", (2025, 2026))):
                    t = results(S, events(S, src, chk, y0, y1), tp, sl); r = np.array([x[2] for x in t])
                    row[per] = (len(r), np.mean(r > 0) if len(r) else np.nan, r.mean() if len(r) else np.nan)
                cells.append(row)
                a, b = row["is"], row["oos"]
                L_.append(f"{src:7} {chk:6} +{tp}/-{sl:<4} | {a[0]:7d} {a[1]:6.1%} {a[2]:+6.2f} | {b[0]:7d} {b[1]:6.1%} {b[2]:+6.2f} | {(sl + COST) / (tp - COST):.1f} wins")
    for tp, sl in EXITS:
        pick = [c for c in cells if c["tp"] == tp and c["is"][0] >= 30 and c["is"][2] > 0]
        def book(y0, y1, shift=None):
            T = []
            for c in pick: T += results(S, events(S, c["src"], c["chk"], y0, y1, shift), tp, sl)
            return T
        T = book(2025, 2026); r = np.array([x[2] for x in T]); ndays = len({x[0] for x in T}); sess = sum(1 for s in S if s["d"].year >= 2025)
        net, ok = months(S, T); pl = [np.mean([x[2] for x in book(2025, 2026, np.random.default_rng(q))]) for q in range(10)]
        L_ += ["", f"BOOK +{tp}/-{sl}: {len(pick)} cells positive on 2023-24 -> 2025-26: {len(r)} trades ({len(r) / sess:.1f} a day, trades on {ndays} of {sess} days)",
               f"  win {np.mean(r > 0):.1%} | avg {r.mean():+.2f} pts | 1 loss = {(sl + COST) / (tp - COST):.1f} wins | placebo levels avg {np.mean(pl):+.2f} (max {np.max(pl):+.2f})",
               f"  2 MNQ per month: median {np.median(list(net.values())):+.0f} $, months reaching +$250 with 3 green days: {sum(ok.values())} of {len(ok)}",
               "  " + " ".join(f"{m[2:]}:{v:+.0f}" for m, v in sorted(net.items()))]
    open(os.path.join(H, "kz_multi_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
