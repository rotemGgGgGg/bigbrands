"""ZONE MAP - which price zones does the market actually react to? No theory picks the zone: every zone a trader watches is
measured the same way, against random levels on the same day, and ranked.
For every session, 09:30-15:30 New York, the FIRST touch of each level (from above or from below) is an event. Outcome:
does price go P points back away from the level (BOUNCE) before it goes Z points through it (BREAK)? P = Z = k x the
previous session's RTH range. Symmetric, so a coin gives 50 %. Counted from the minute AFTER the touch (inside the touch minute the order of high and low is unknown - counting from it
would score the bar's own low as a bounce); a minute that hits both counts as a BREAK (pessimistic).
PLACEBO: every level is compared to itself shifted 5-15 % of yesterday's range up and down - same day, same time of day,
same neighbourhood, so a real zone must beat the prices right next to it (a fixed bounce rate is NOT 50 %: the 1-minute
bars and the time of day bend it the same way for the level and its placebo).
Levels (all known before they are touched): PDH PDL PDC (yesterday's RTH high, low, 16:00 close), ONH ONL (18:00-09:29
high, low), OPEN (09:30), PWH PWL (previous week high, low), IBH IBL (09:30-10:29 high, low; only after 10:30), R100 R50
(round numbers), AVP blue and L1-L3 (the decoded zones in data.py).
Choose on 2018-2023, judge on 2024-2025, and the Chrysos year (2025-12-12 on) on its own.
    python pipe\\zone_map.py [NQ|GOLD]   -> pipe\\out\\zone_map_<market>.md
The equation it hands over: touch of X -> enter at the level (limit) -> target P -> stop Z; edge per trade =
(bounce - break) x k x range - costs, for a bounce trade (or the other way round for a break trade).
"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK
T0, T1, IB1 = hm("09:30"), hm("15:30"), hm("10:30")
KS = (0.05, 0.10, 0.20)
PER = dict(choose=("2018-01-01", "2023-12-31"), judge=("2024-01-01", "2025-12-11"), chrysos=("2025-12-12", "2026-12-31"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def outcome(s, m, lvl, side, dist):
    """side +1: price came from below (touch from below) -> a bounce is DOWN. Returns 1 bounce, 0 break, None open."""
    h, l = s["h"][m:hm("15:59") + 1], s["l"][m:hm("15:59") + 1]
    away = lvl - side * dist; thru = lvl + side * dist
    hb = (l <= away) if side == 1 else (h >= away)
    ht = (h >= thru) if side == 1 else (l <= thru)
    ib = int(np.argmax(hb)) if hb.any() else 10 ** 9; it = int(np.argmax(ht)) if ht.any() else 10 ** 9
    if ib == it == 10 ** 9: return None
    return 1 if ib < it else 0


def first_touch(s, lvl, a0):
    """first minute in [a0, T1) whose range reaches lvl, and the side it came from (+1 below, -1 above)."""
    o, h, l = s["o"], s["h"], s["l"]
    for m in range(a0, T1):
        if l[m] <= lvl <= h[m]:
            prev = s["c"][m - 1]
            if prev == lvl: return None
            return m, (1 if prev < lvl else -1)
    return None


def levels(S, i):
    s, y = S[i], S[i - 1]; L = {}
    yh, yl = y["h"][T0:hm("16:00")].max(), y["l"][T0:hm("16:00")].min()
    L["PDH"], L["PDL"], L["PDC"] = yh, yl, y["c"][hm("15:59")]
    L["ONH"], L["ONL"] = s["h"][:T0].max(), s["l"][:T0].min()
    L["OPEN"] = s["o"][T0]
    wk = [x for x in S[max(0, i - 10):i] if x["d"].isocalendar()[1] == (s["d"] - pd.Timedelta(days=7)).isocalendar()[1]]
    if wk: L["PWH"], L["PWL"] = max(x["h"].max() for x in wk), min(x["l"].min() for x in wk)
    for step in (100, 50):
        base = np.floor(s["o"][T0] / step) * step; L[f"R{step}u"], L[f"R{step}d"] = base + step, base
    if "avp" in s:
        for k, (a, b) in s["avp"].items(): L[f"AVP {k}"] = (a + b) / 2
    return L, yh - yl


def run(market):
    S = load(market, since="2017-12-01"); rng = np.random.default_rng(5); rows = []
    for i in range(6, len(S)):
        s = S[i]; L, rg = levels(S, i)
        if rg <= 0: continue
        ib = (s["h"][T0:IB1].max(), s["l"][T0:IB1].min())
        items = [(k, v, T0 + 1) for k, v in L.items()] + [("IBH", ib[0], IB1), ("IBL", ib[1], IB1)]
        # PLACEBO for each level: the same level shifted by 5-15 % of yesterday's range up and down - same day, same
        # neighbourhood, same time of day, so the only difference is that the exact price is not the level itself
        items += [(f"{n0}~", v0 + sgn * rng.uniform(0.05, 0.15) * rg, a0) for n0, v0, a0 in list(items) for sgn in (1, -1)]
        for name, lvl, a0 in items:
            ft = first_touch(s, lvl, a0)
            if ft is None: continue
            m, side = ft; res = {}
            for k in KS:                                       # a break already done inside the touch minute = BREAK; else from the next minute
                thru = lvl + side * k * rg
                res[f"k{k}"] = 0 if ((s["h"][m] >= thru) if side == 1 else (s["l"][m] <= thru)) else outcome(s, m + 1, lvl, side, k * rg)
            rows.append(dict(d=s["d"], level=name, side="from below" if side == 1 else "from above", hour=f"{(m + 18 * 60) // 60 % 24:02d}", **res))
    D = pd.DataFrame(rows)
    say(f"ZONE MAP {market} | {D.d.min().date()} -> {D.d.max().date()} | first touches 09:30-15:30 | bounce = P back before Z through, P = Z = k x yesterday's range")
    for k in KS:
        col = f"k{k}"; say(f"\n## k = {k} (P = Z = {k:.0%} of yesterday's range) | bounce % at the level vs at its placebo (the level shifted 5-15 % of the range), z")
        say(f"{'level':14s} {'side':11s} | " + " | ".join(f"{p + ': level vs its placebo':^34s}" for p in PER))
        lines = []
        for (lv, sd), g in D[~D.level.str.endswith("~")].groupby(["level", "side"]):
            pg = D[(D.level == lv + "~") & (D.side == sd)]
            cells, zs = [], []
            for p, (a, b) in PER.items():
                x = g[(g.d >= a) & (g.d <= b)][col].dropna(); y = pg[(pg.d >= a) & (pg.d <= b)][col].dropna()
                n, r, c0 = len(x), x.mean() if len(x) else np.nan, y.mean() if len(y) else np.nan
                z = (r - c0) / np.sqrt(c0 * (1 - c0) / n + c0 * (1 - c0) / max(len(y), 1)) if n >= 20 and len(y) >= 20 else np.nan; zs.append(z)
                cells.append(f"{100 * r:5.1f}% vs {100 * c0:5.1f}% n {n:5d} z {z:+5.1f}" if n else f"{'-':^34s}")
            lines.append((zs[0] if not np.isnan(zs[0]) else 0, f"{lv:14s} {sd:11s} | " + " | ".join(cells)))
        for _, ln in sorted(lines, key=lambda t: -abs(t[0])): say(ln)
    say("\nRead: |z| > 3 on 'choose' AND the same sign on 'judge' and the Chrysos year = a price the market really reacts to."
        "\nBounce above control -> fade the touch (limit at the level, target P, stop Z); below -> trade the break.")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", f"zone_map_{market}.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "NQ")
