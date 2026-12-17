"""ELIAV ONE - the single bot eliav_factory ranked FIRST on 2018-24 (before anyone looked at 2025-26), put under stress.
  BRK1_15 CONT + mom_with + second + winA | +5 / -55
  = in 05:45-07:10 New York, take the FIRST 1-minute fresh break of the prior 15-minute high (long) / low (short);
    trade it only if (a) the last 10 minutes moved that way and (b) it is at least the SECOND fresh break of the prior
    30-minute range that way in this window; entry at that minute's close; target +5, stop 55, flat 15:55.
Its factory line on 2025-26: 422 trades, win 96 %, +1.9 pts, t +2.4, green 96 %, streak 65 days, LucidFlex 5 MNQ pass 83 %
lost 0 %. One pre-ranked pick = one fair test, but +5-point targets are exactly where 1-minute backtests lie. So:
  1 MINUTE DATA 2018-26: the rule as coded, by year; then the stress grid: entry at the NEXT minute's open (no fill at the
    signal close), cost 0.5 / 1.0 / 1.5 pts, target 3-8, stop 30-80. A real edge survives a worse fill and double cost.
  2 LUCIDFLEX: pass, days, funded lost, at 2 / 3 / 5 / 8 MNQ, 2025-26 and 2022-24.
  3 TICKS (if $EDGE_DATA/ticks/MNQ_flow_1s_0500.npz exists - build it with FLOW_S0=5 / FLOW_TAG=_0500, see flow_bars.py):
    real fills on 256 days - buy at the ask the second after the signal, the +5 limit only fills when a later second trades
    1 tick THROUGH it, the stop is filled 1 tick worse, $1.24 a round trip per MNQ.
    python pipe\\eliav_one.py      -> pipe\\out\\eliav_one.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, DATA
import prop_shape as PS
A0, A1, FLAT = hm("05:45"), hm("07:10"), hm("15:55")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def fresh(h, l, m, N, side):
    if side == 1: return h[m] > h[m - N:m].max() and not h[m - 1] > h[m - 1 - N:m - 1].max()
    return l[m] < l[m - N:m].min() and not l[m - 1] < l[m - 1 - N:m - 1].min()


def signal(h, l, c, a=A0, b=A1):
    """-> (minute, side) or None. The first fresh 15-min break of the window decides; the filters must hold at that minute."""
    nb = {1: 0, -1: 0}
    for m in range(a, b):
        for side in (1, -1): nb[side] += fresh(h, l, m, 30, side)
        for side in (1, -1):
            if fresh(h, l, m, 15, side):
                ok = (c[m] - c[m - 10]) * side > 0 and nb[side] >= 2
                return (m, side) if ok else None
    return None


def trade(s, m, side, tg, sl, cost, nextopen):
    h, l, c, o = s["h"], s["l"], s["c"], s["o"]; e = o[m + 1] if nextopen else c[m]; end = min(FLAT, m + 400)   # factory horizon
    for j in range(m + 1, end + 1):                       # a bar that holds both: the stop
        hs = (l[j] <= e - sl) if side == 1 else (h[j] >= e + sl); ht = (h[j] >= e + tg) if side == 1 else (l[j] <= e - tg)
        if hs: return -sl - cost
        if ht: return tg - cost
    return (c[end] - e) * side - cost


def run(S, tg=5, sl=55, cost=0.5, nextopen=False):
    rows = []
    for s in S:
        x = signal(s["h"], s["l"], s["c"])
        if x: rows.append((s["d"], trade(s, x[0], x[1], tg, sl, cost, nextopen), x[1]))
    return pd.DataFrame(rows, columns=["d", "p", "side"]).set_index("d")


def stats(p, var0=5 * 55):
    p = np.asarray(p, float)
    if len(p) < 5: return f"n {len(p)}"
    t = p.mean() / np.sqrt(max(p.var(ddof=1), var0)) * np.sqrt(len(p))            # fair-bracket variance floor (eliav_factory)
    return f"n {len(p):4d} win {np.mean(p > 0):4.0%} {p.mean():+5.2f} pts t {t:+5.2f}"


def lucid(D, days, mnq, y0, y1):
    d = D.p.reindex(days).fillna(0.0); d = d[(d.index.year >= y0) & (d.index.year <= y1)]; p = (d * 2.0 * mnq).values
    sts = range(0, max(1, len(p) - 120), 3); res = [PS.run_eval(p[s:], 1.0, 0, 0, 1.0) for s in sts]; ok = [r for r in res if r is not None]
    lost = np.mean([PS.run_funded(p[s:], 1.0, 0, 1.0)[0] for s in sts])
    return f"{mnq} MNQ: pass {len(ok) / max(1, len(res)):4.0%} in {np.median(ok) if ok else float('nan'):4.0f} d, funded lost {lost:4.0%}"


def ticks():
    f = os.path.join(DATA, "ticks", "MNQ_flow_1s_0500.npz")
    if not os.path.exists(f): say("\n## 3 TICKS: no MNQ_flow_1s_0500.npz yet (see the header for how to build it)"); return
    z = np.load(f); days = pd.to_datetime(z["day"], unit="D"); rows = []
    sec0 = lambda nym: (nym - 5 * 60) * 60                          # NY minute -> second index of the 05:00 file
    for i in range(len(days)):
        h, l, c, bid, ask = (z[k][i].astype(float) for k in ("h", "l", "c", "bid", "ask")); n = len(c) // 60
        Hm, Lm, Cm = h[:n * 60].reshape(n, 60).max(1), l[:n * 60].reshape(n, 60).min(1), c[:n * 60].reshape(n, 60)[:, -1]
        x = signal(Hm, Lm, Cm, 45, 130)                             # 05:45-07:10 in minutes after 05:00
        if not x: continue
        m, side = x; e_i = (m + 1) * 60; ent = ask[e_i] if side == 1 else bid[e_i]
        if not ent > 0: continue
        tgt, stp = ent + side * 5, ent - side * 55; end = min(sec0(15 * 60 + 55), e_i + 400 * 60); p = None
        for j in range(e_i + 1, min(end, len(c) - 1) + 1):
            if (l[j] <= stp) if side == 1 else (h[j] >= stp): p = (stp - side * 0.25 - ent) * side; break
            if (h[j] >= tgt + 0.25) if side == 1 else (l[j] <= tgt - 0.25): p = 5.0; break
        if p is None: p = ((bid[end] if side == 1 else ask[end]) - ent) * side
        rows.append((days[i], p * 2.0 - 1.24))
    p = np.array([r[1] for r in rows])
    say(f"\n## 3 TICKS ({len(days)} days {days[0].date()} -> {days[-1].date()}), $ per MNQ with real fills")
    if len(p) >= 5:
        t = p.mean() / np.sqrt(max(p.var(ddof=1), (10 * 110))) * np.sqrt(len(p))     # floor = the fair +5/-55 bracket in $ per MNQ
        say(f"   n {len(p)} | win {np.mean(p > 0):.0%} | ${p.mean():+.2f} a trade | t {t:+.2f} | worst ${p.min():+.0f} | total ${p.sum():+.0f}")
    else: say(f"   only {len(p)} trades")


def main():
    S = [s for s in load("NQ", since="2017-12-01") if s["d"].year >= 2018]; days = pd.DatetimeIndex([s["d"] for s in S])
    say(f"ELIAV ONE | BRK1_15 CONT + mom_with + second + winA | NQ {days[0].date()} -> {days[-1].date()}")
    D = run(S)
    say("\n## 1 THE RULE AS CODED (+5 / -55, entry at the signal close, cost 0.5)")
    for y, g in D.groupby(D.index.year): say(f"   {y}: {stats(g.p)} | longs {np.mean(g.side > 0):.0%}")
    for nm, a, b in (("2018-21 (choose)", 2018, 2021), ("2022-24 (confirm)", 2022, 2024), ("2025-26 (holdout)", 2025, 2026)):
        g = D[(D.index.year >= a) & (D.index.year <= b)]; say(f"   {nm:18s} {stats(g.p)}")
    say("\n   STRESS on 2025-26 (the holdout) and 2018-24, every cell = the same signals")
    for nxt in (False, True):
        for cost in (0.5, 1.0, 1.5):
            for tg, sl in ((5, 55), (3, 55), (4, 55), (6, 55), (8, 55), (5, 30), (5, 80)):
                X = run(S, tg, sl, cost, nxt); a = X[X.index.year >= 2025]; b = X[X.index.year <= 2024]
                say(f"   {'next open' if nxt else 'close    '} cost {cost:.1f} +{tg}/-{sl} | 2025-26 {stats(a.p, tg * sl)} | 2018-24 {stats(b.p, tg * sl)}")
    say("\n## 2 LUCIDFLEX 50K (prop.RULES)")
    for a, b in ((2025, 2026), (2022, 2024)):
        say(f"   {a}-{b}: " + " | ".join(lucid(D, days, m, a, b) for m in (2, 3, 5, 8)))
    ticks()
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "eliav_one.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
