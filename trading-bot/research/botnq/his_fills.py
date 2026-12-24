"""HIS TRADES AGAINST THE TICKS. The stories print no entry or exit price: they give the arrow's bar (trades_exact.csv) and the day's dollars.
So, per trade: the moment the range edge is touched, whether that is inside his bar, what a late entry would have paid, and by when it must
have happened for the exit to be in his bar. Then the dollars: can they come from an exact +T on every contract, and does a fill delay explain them?
    python his_fills.py      -> his_fills.md, his_fills.csv"""
import os, glob, math, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
WIN = {1: (0, 360, 600), 2: (540, 605, 780)}; DL = (0, .05, .1, .25, .5, 1, 2, 3, 5, 10, 20, 30)
USD = {"2026-11-16": ("eval", 246.0), "2026-11-17": ("eval", 124.5), "2026-11-18": ("eval", 394.0), "2026-11-19": ("eval", 196.0), "2026-11-20": ("eval", 640.0), "2026-11-23": ("eval", 3647.78),
       "2026-11-24": ("live", 525.56), "2026-11-25": ("live", 290.56), "2026-11-30": ("live", 336.30), "2026-12-01": ("live", 217.78), "2026-12-02": ("live", 267.78)}
F = [np.load(f) for f in sorted(glob.glob(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks", "MNQ *.Last.npz")))]
F = [(z["t"], z["p"].astype(float)) for z in F]


def ns(d, m): return (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value


def day(d):                                                                              # the busiest contract of the day
    return max(F, key=lambda z: np.searchsorted(z[0], ns(d, 960)) - np.searchsorted(z[0], ns(d, 0)))


T = pd.read_csv(os.path.join(H, "trades_exact.csv")); P = []
for r in T.itertuples():
    t, p = day(r.date); m = int(r.t0[:2]) * 60 + int(r.t0[3:]) - 420; s = 1 if r.side == "long" else -1; a, b = ns(r.date, m), ns(r.date, m + r.tf); hit = None
    for bot, (x, y, u) in WIN.items():
        if not y <= m + r.tf - 1 <= u: continue
        i, j, k = (int(np.searchsorted(t, ns(r.date, q))) for q in (x, y, u)); lv = p[i:j].max() if s > 0 else p[i:j].min(); w = (p[j:k] - lv) * s >= 0
        if w.any() and a <= t[j + int(w.argmax())] < b: hit = (bot, float(lv), j + int(w.argmax()))
    P.append(dict(date=r.date, side=r.side, bar=r.t0, tf=r.tf, s=s, hit=hit, end=b, t=t, p=p))


def fill(q, d):                                                                          # index of the last trade d seconds after the touch
    n = q["hit"][2]; return n if d == 0 else int(np.searchsorted(q["t"], q["t"][n] + int(d * 1e9), "right")) - 1


def reach(q, n, tg):                                                                     # seconds from the touch until +tg from the fill (one tick beyond), 30 minutes at most
    t, p = q["t"], q["p"]; e = int(np.searchsorted(t, t[n] + 1800 * 10**9)); w = (p[n + 1:e] - p[n]) * q["s"] >= tg + .25
    return (n + 1 + int(w.argmax())) if w.any() else None


rows = []
say("# His own trades against the ticks (24 Dec 2026)"); say()
say("The stories show no entry or exit price. Known: the bar of each arrow and the day's dollars. Ticks: MNQ, all charted trades from 12 Nov to 2 Dec."); say()
say("| date | side | his bar (Israel) | bar length | edge | touch, second of his bar | seconds left | to +3 / +4 from a touch fill, s | price vs edge after 0.1 / 0.5 / 1 / 2 / 5 s | best move past the edge in his bar |"); say("|---|---|---|---|---|---|---|---|---|---|")
for q in P:
    if not q["hit"]: say(f"| {q['date']} | {q['side']} | {q['bar']} | {q['tf']} min | no edge touched in this bar | | | | | |"); continue
    bot, lv, n = q["hit"]; t, p, s = q["t"], q["p"], q["s"]; e = int(np.searchsorted(t, q["end"])); sec = q["tf"] * 60 - (q["end"] - t[n]) / 1e9; off = [(p[fill(q, d)] - lv) * s for d in (.1, .5, 1, 2, 5)]
    to = [None if (k := reach(q, n, g)) is None else (t[k] - t[n]) / 1e9 for g in (3, 4)]; best = ((p[n:e] - lv) * s).max()
    say(f"| {q['date']} | {q['side']} | {q['bar']} | {q['tf']} min | {lv:.2f} | {sec:.1f} | {q['tf'] * 60 - sec:.1f} | {' / '.join('-' if x is None else f'{x:.1f}' for x in to)} | {' / '.join(f'{x:+.2f}' for x in off)} | {best:+.2f} |")
    rows.append(dict(date=q["date"], side=q["side"], bar=q["bar"], tf=q["tf"], edge=lv, touch_ny=str(pd.Timestamp(t[n], tz="UTC").tz_convert("America/New_York"))[:23], sec_left=round(q["tf"] * 60 - sec, 2), s_to_3=to[0], s_to_4=to[1], off_01=off[0], off_05=off[1], off_1=off[2], off_2=off[3], off_5=off[4], best=best))
pd.DataFrame(rows).to_csv(os.path.join(H, "his_fills.csv"), index=False); K = [q for q in P if q["hit"]]
say(); say("## Can a late entry still give his picture?"); say(f"Target measured from the late fill. 'In his bar' = entry and exit both inside the bar he shows ({len(K)} trades with a touch)."); say()
say("| delay | entry worse than the edge: median / worst | +3 in his bar | +4 in his bar | lost 60 first |"); say("|---|---|---|---|---|")
for d in DL:
    o, c3, c4, l = [], 0, 0, 0
    for q in K:
        n = fill(q, d); t, p, s = q["t"], q["p"], q["s"]; o.append((p[n] - q["hit"][1]) * s)
        for g in (3, 4):
            k = reach(q, n, g); ok = t[n] < q["end"] and k is not None and t[k] < q["end"]
            if g == 3: c3 += ok
            else: c4 += ok; l += k is None or ((p[n:k] - p[n]) * s).min() <= -60
    say(f"| {d:g} s | {np.median(o):+.2f} / {max(o):+.2f} | {c3} | {c4} | {l} |")

say(); say("## Do the dollars allow an exact target?")
E = [v for a, v in USD.values() if a == "eval" and v != 3647.78]; h = [int(round(v * 2)) for v in E]; say(f"Evaluation account, days without cents: {E}. An exact +T on every contract makes the day a multiple of 2T dollars per MNQ, whatever the number of contracts (NQ is 10 MNQ).")
for g in (3, 4): say(f"   +{g}: the day must divide by ${2 * g}: " + ", ".join(f"${v:g} {'yes' if (v / (2 * g)) % 1 == 0 else 'NO'}" for v in E))
say(f"   Largest common step of all four in $0.50 units: {math.gcd(*h)}. So no single fixed net amount per contract, with any constant fee in half dollars, fits all days except $0.50.")
q = [q for q in K if q["date"] == "2026-11-23"][0]; n = q["hit"][2]; t, p = q["t"], q["p"]
say(); say("23 Nov, one trade, +$3,647.78. Points needed by size (before fees): " + ", ".join(f"{c} MNQ {3647.78 / 2 / c:.1f}" for c in (31, 50, 90, 100, 150)) + f". At +4 it would take {3647.78 / 8:.0f} MNQ.")
say("   price past the edge after the touch: " + ", ".join(f"{d:g} s {p[fill(q, d)] - q['hit'][1]:+.2f}" for d in (0, .01, .02, .05, .1, .25, .5, 1, 2, 3, 5, 10, 20)))

say(); say("## Does a delay explain the dollars?"); say("Entry D1 after the touch; exit either a limit at fill + T, a limit at edge + T (at once if already past), or a market order D2 after edge + T trades. Fixed size per account.")
DAYS = [d for d in USD if d != "2026-11-18"]; TR = {d: [q for q in K if q["date"] == d] for d in DAYS}; want = {d: sum(x["date"] == d for x in P) for d in DAYS}; DAYS = [d for d in DAYS if len(TR[d]) == want[d]]
def pts(q, d1, kind, tg, d2):
    t, p, s, lv = q["t"], q["p"], q["s"], q["hit"][1]; n = fill(q, d1); f = p[n]
    if kind == "fill": return tg if reach(q, n, tg) is not None else -60
    e = int(np.searchsorted(t, t[n] + 1800 * 10**9)); w = (p[n:e] - lv) * s >= tg
    if not w.any(): return -60
    k = n + int(w.argmax())
    if kind == "edge": return max(tg - (f - lv) * s, (p[k] - f) * s if k == n else -99)
    k = int(np.searchsorted(t, t[k] + int(d2 * 1e9), "right")) - 1; return (p[k] - f) * s
M = {}
for tg in (2, 3, 4, 5, 6, 8, 10):
    M[("fill", 0, tg, 0)] = None
    for d1 in (0, .05, .1, .25, .5, 1, 2, 3): M[("edge", d1, tg, 0)] = None; M.update({("market", d1, tg, d2): None for d2 in (.05, .1, .25, .5, 1, 2, 3)})
for k in M: M[k] = np.array([sum(pts(q, k[1], k[0], k[2], k[3]) for q in TR[d]) for d in DAYS])
acc = np.array([USD[d][0] for d in DAYS]); usd = np.array([USD[d][1] for d in DAYS])
def err(x, y):
    if (x <= 0).any(): return 9.0
    r = np.log(y / x); return float(np.sqrt(sum(((r[acc == a] - r[acc == a].mean()) ** 2).sum() for a in set(acc)) / (len(x) - 2)))
sc = {k: err(x, usd) for k, x in M.items()}; best = sorted(sc, key=sc.get)[:5]; const = sc[("fill", 0, 4, 0)]; say(f"Days: {len(DAYS)}. Error = spread of dollars per point inside an account (0 = perfect). Exact target on every trade: {const:.2f}. {sum(v < 9 for v in sc.values())} of {len(sc)} models never lose a day.")
for k in best: say(f"   {k[0]:6s} entry +{k[1]:g} s, target {k[2]}, exit +{k[3]:g} s: error {sc[k]:.2f} | points a day {np.round(M[k], 2).tolist()} | implied MNQ {np.round(usd / M[k] / 2, 0).astype(int).tolist()}")
rng = np.random.default_rng(1); b0 = sc[best[0]]; z = []
for _ in range(400):
    y = usd.copy()
    for a in set(acc): y[acc == a] = rng.permutation(y[acc == a])
    z.append(min(err(x, y) for x in M.values()))
say(f"   Same search with the dollars shuffled between days of an account: {np.mean(np.array(z) <= b0 + 1e-12):.0%} fit as well or better.")
y = np.delete(np.arange(len(DAYS)), DAYS.index("2026-11-23")); acc0, usd0 = acc, usd; acc = acc0[y]; usd = usd0[y]; s2 = {k: err(x[y], usd) for k, x in M.items()}; b2 = min(s2, key=s2.get); z = []
for _ in range(400):
    w = usd.copy()
    for a in set(acc): w[acc == a] = rng.permutation(w[acc == a])
    z.append(min(err(x[y], w) for x in M.values()))
say(f"   Without 23 Nov: exact target {s2[('fill', 0, 4, 0)]:.2f}, best {s2[b2]:.2f} {b2}, shuffled as good: {np.mean(np.array(z) <= s2[b2] + 1e-12):.0%}.")
say(); say("## Reading"); say("""- Entry distance and exact exit CANNOT be read: no story prints a fill. Only bounds are possible.
- 24 of 25 charted trades touch the edge inside his bar; 18 Nov 19:30 does not.
- The bars cannot tell a touch fill from a late one: a perfect fill puts +4 inside his bar in 23 of 24, a fill 0.05 to 2 seconds late in 21 of 24, 5 seconds or more in 11-18.
- The exits are not an exact +3 or +4 every time: three of the five evaluation days (17, 18, 19 Nov) fit neither, at any number of contracts. This assumes the
  panel shows profit before fees or fees in half dollars (all balances end in .00 or .50). A target that changes from day to day would also fit.
- 23 Nov cannot be +4: it would take 456 MNQ. Ten milliseconds after the touch price was already 25.5 points past the edge and stayed there for at least five seconds.
- No single fixed delay plus fixed size explains the dollars better than shuffled dollars do (9 %; 60 % without 23 Nov).
Bottom line: his fills are not the model's perfect +3 / +4, and the screenshots cannot show whether he entered at the touch or up to about two seconds late.
A fill list from his platform (time, price, quantity) for two or three days would settle it.""")
open(os.path.join(H, "his_fills.md"), "w", encoding="utf8").write("\n".join(OUT))
