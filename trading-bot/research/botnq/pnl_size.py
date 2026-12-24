"""WHY DOES HIS PROFIT PER TRADE CHANGE? Day dollars against exits (fixed, scaled target, trailing stop, bar close, time), adds (with or against the
move) and size rules, on real MNQ ticks. One free number per account (the size). Placebo: the same search with the dollars shuffled between the days.
    python pnl_size.py      -> pnl_size.md"""
import os, glob, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
EV = {2: 167.5, 3: 184.5, 4: 113, 5: 469, 6: 63, 9: 1096.5, 10: 432.5, 11: 734.5, 12: 570.5, 13: 529, 16: 246, 17: 124.5, 19: 196, 20: 640, 23: 3647.78}   # 18 Nov left out: one of its trades is not explained
USD = {f"2026-11-{d:02d}": ("eval", v) for d, v in EV.items()}
USD.update({"2026-11-24": ("live", 525.56), "2026-11-25": ("live", 290.56), "2026-11-30": ("live", 336.30), "2026-12-01": ("live", 217.78), "2026-12-02": ("live", 267.78)})
WIN = {1: (0, 360, 600), 2: (540, 605, 780)}; HOR = 1800 * 10**9; STOP = 60
F = [np.load(f) for f in sorted(glob.glob(os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "ticks", "MNQ *.Last.npz")))]; F = [(z["t"], z["p"].astype(float)) for z in F]
def ns(d, m): return (pd.Timestamp(d) + pd.Timedelta(minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value
def day(d): return max(F, key=lambda z: np.searchsorted(z[0], ns(d, 960)) - np.searchsorted(z[0], ns(d, 0)))
X = pd.read_csv(os.path.join(H, "trades_exact.csv")); X = X[X.date >= "2026-11-12"]

def adr(d):                                                                               # mean range of the 5 trading days before
    r, q = [], pd.Timestamp(d)
    while len(r) < 5:
        q -= pd.Timedelta(days=1)
        if q.weekday() > 4: continue
        t, p = day(q.strftime("%Y-%m-%d")); a, b = np.searchsorted(t, [ns(q, 0), ns(q, 960)])
        if b - a > 5000: r.append(p[a:b].max() - p[a:b].min())
    return float(np.mean(r))

T = {}
for d in USD:
    t, p = day(d); A = adr(d); L = []; ch = X[X.date == d]
    for bot, (x, y, u) in WIN.items():
        i, j, k = (int(np.searchsorted(t, ns(d, q))) for q in (x, y, u)); hi, lo = p[i:j].max(), p[i:j].min()
        for s, lv in ((1, hi), (-1, lo)):
            w = (p[j:k] - lv) * s >= 0
            if not w.any(): continue
            n = j + int(w.argmax()); m = (t[n] - ns(d, 0)) / 6e10
            if len(ch):                                                                   # charted day: only the trades he shows
                ok = [r for r in ch.itertuples() if (r.side == "long") == (s > 0) and 0 <= m - (int(r.t0[:2]) * 60 + int(r.t0[3:]) - 420) < r.tf]
                if not ok or any(abs(n - q["n"]) < 1 for q in L): continue
            e = int(np.searchsorted(t, t[n] + HOR + 10**10)); L.append(dict(n=n, s=s, lv=lv, t=(t[n:e] - t[n]) / 1e9, g=(p[n:e] - lv) * s, w=hi - lo, adr=A, min=m, px=lv))
    T[d] = L
DAYS = list(USD); acc = np.array([USD[d][0] for d in DAYS]); V = np.array([USD[d][1] for d in DAYS])
say("# Why does his profit per trade change? (24 Dec 2026)"); say(); say("| day | his $ | account | trades (rule, or his chart) | $ per trade | 5-day range | best move in 60 s, per trade |"); say("|---|---|---|---|---|---|---|")
for d in DAYS: say(f"| {d} | {USD[d][1]:,.2f} | {USD[d][0]} | {len(T[d])} | {USD[d][1] / len(T[d]):,.0f} | {T[d][0]['adr']:.0f} | {', '.join('%.0f' % q['g'][q['t'] <= 60].max() for q in T[d])} |")

def at(q, sec): return max(int(np.searchsorted(q["t"], sec, "right")) - 1, 0)
def leg(q, dl, C={}):                                                                      # path after the fill, with running best and worst (kept, so each is built once)
    k = (id(q), dl)
    if k not in C:
        n = at(q, dl); h = q["g"][n:] - q["g"][n]; C[k] = (h, q["t"][n:], np.maximum.accumulate(h), -np.minimum.accumulate(h))
    return C[k]
def exit_(q, dl, ex, a, b):                                                              # -> (index of the exit, points of the first unit)
    h, tt, pk, dn = leg(q, dl); last = len(h) - 1; lim = None; sc = {"adr": q["adr"] / 100, "rng": q["w"] / 100}; after = lambda s: max(int(np.searchsorted(tt, s, "right")) - 1, 0)
    st = min(int(np.searchsorted(dn, STOP)), last)
    if ex in ("fix", "adr", "rng"):
        tg = round((a if ex == "fix" else a * sc[ex]) * 4) / 4; k = int(np.searchsorted(pk, tg + .25))
        if k <= last: lim = tg
        else: k = last
    elif ex == "trail":                                                                  # after +a the stop follows b behind the best price, market 50 ms after the trigger
        i = int(np.searchsorted(pk, a)); w = h[i:] <= pk[i:] - b; k = after(tt[i + int(w.argmax())] + .05) if i <= last and w.any() else last
    elif ex == "sec": k = after(tt[0] + a)
    else: k = after(max(np.ceil((q["min"] + dl / 60 + 1e-6) / a) * a * 60 - q["min"] * 60, tt[0]))
    if st < k: k, lim = st, None
    return k, lim if lim is not None else h[k]
def adds(q, dl, k, out, add, ax):                                                        # adds of one unit each, ax points apart, + with the move, - against it -> points over all units
    h, tt, pk, dn = leg(q, dl); pts = out
    for i in range(1, abs(add) + 1):
        z = int(np.searchsorted(pk if add > 0 else dn, i * ax))
        if z <= k: pts += out - h[min(z, len(h) - 1)]
    return pts
EX = [("fix", a, 0) for a in (2, 3, 4, 6, 10, 15, 20)] + [("adr", a, 0) for a in (.5, 1, 1.5, 2, 3)] + [("rng", a, 0) for a in (1, 2, 3, 5, 10)] + [("trail", a, b) for a in (1, 2, 4, 6, 10, 15) for b in (.5, 1, 2, 4, 8, 15)] + [("sec", a, 0) for a in (1, 2, 5, 10, 20, 30, 60)] + [("bar", a, 0) for a in (1, 2, 5)]
AD = [(0, 0)] + [(n, x) for n in (1, 2, 3) for x in (1, 2, 5, 10)] + [(-n, x) for n in (1, 2) for x in (2, 5, 10, 20)]; DL = (0, .05, .25, .5, 1, 2, 5)
SZ = {"same size": lambda q: 1, "size ~ 5-day range": lambda q: q["adr"], "size ~ 1 / 5-day range": lambda q: 1 / q["adr"], "size ~ range width": lambda q: q["w"], "size ~ 1 / range width": lambda q: 1 / q["w"]}
names, R = [], []
for dl, (ex, a, b) in itertools.product(DL, EX):
  K = {d: [exit_(q, dl, ex, a, b) for q in T[d]] for d in DAYS}
  for ad, ax in AD:
    P = {d: [adds(q, dl, *k, ad, ax) for q, k in zip(T[d], K[d])] for d in DAYS}
    for z, fn in SZ.items(): names.append((dl, ex, a, b, ad, ax, z)); R.append([sum(x * fn(q) for x, q in zip(P[d], T[d])) for d in DAYS])
R = np.array(R); np.save(os.path.join(os.environ.get("BT_TMP", "."), "pnl_R.npy"), R)
N = pd.DataFrame(names, columns="delay ex a b adds gap size".split()); say(); say(f"Models: {len(N):,}. Score = typical miss factor of the day's dollars, one free size per account (1.00 = perfect; every day must be a winner).")

def score(R, V, use):
    ok = (R[:, use] > 0).all(1); L = np.log(np.where(R > 0, R, 1)); E = np.zeros(len(R)); c = 0
    for g in set(acc[use]):
        i = use[acc[use] == g]; D = np.log(V[i])[None] - L[:, i]; D -= D.mean(1, keepdims=True); E += (D ** 2).sum(1); c += len(i) - 1
    return np.where(ok, np.sqrt(E / c), 9.)
rg = np.random.default_rng(1); al = np.arange(len(DAYS)); no = np.array([i for i in al if DAYS[i] != "2026-11-23"])
for nm, use in (("all 20 days", al), ("without 23 Nov", no)):
    S = score(R, V, use); base = np.sqrt(sum(((np.log(V[use][acc[use] == g]) - np.log(V[use][acc[use] == g]).mean()) ** 2).sum() for g in ("eval", "live")) / (len(use) - 2))
    B = {}; fam = {"any": np.ones(len(N), bool), "fixed / scaled target": N.ex.isin(["fix", "adr", "rng"]).values, "trailing stop": (N.ex == "trail").values, "time or bar close": N.ex.isin(["sec", "bar"]).values, "no adds": (N.adds == 0).values, "adds with the move": (N.adds > 0).values, "adds against": (N.adds < 0).values}
    fam.update({k: (N["size"] == k).values for k in SZ}); pl = {k: [] for k in fam}
    for _ in range(300):
        W = V.copy()
        for g in ("eval", "live"): i = use[acc[use] == g]; W[i] = rg.permutation(V[i])
        s = score(R, W, use)
        for k, m in fam.items(): pl[k].append(s[m].min())
    say(); say(f"## {nm}: his dollars alone vary by a factor of {np.exp(base):.2f}; models with every day positive {(S < 9).mean():.0%}"); say(); say("| family | best model | miss factor | shuffled dollars fit as well |"); say("|---|---|---|---|")
    for k, m in fam.items():
        j = np.flatnonzero(m)[S[m].argmin()]; r = N.iloc[j]
        say(f"| {k} | {r.ex} {r.a:g}/{r.b:g}, delay {r.delay:g} s, adds {r.adds:+d} x {r.gap:g}, {r['size']} | {np.exp(S[j]):.2f} | {np.mean(np.array(pl[k]) <= S[j] + 1e-12):.0%} |")
    for j in S.argsort()[:3]:
        r = N.iloc[j]; say(); say("   " + " ".join(f"{k}={v}" for k, v in r.items()) + " | implied size per day, relative: " + " ".join(f"{DAYS[i][5:]} {x:.2f}" for i, x in zip(use, (V[use] / R[j, use]) / np.median(V[use] / R[j, use]))))
say("""
## Reading
- $ per trade runs from $32 (6 Nov) to $548 (9 Nov) on one account, 17 times. An exact +3 on both trades of each day would need 5 MNQ on 6 Nov and 91 on 9 Nov,
  so a fixed target with a fixed size is out: the size, the points, or both change.
- Several parts per signal: on 2 Nov the calendar's win rate is below 100 % (blurred, 80 or 88 %). That needs at least 5 counted trades; the entry rule gives 4 signals.
  One of them lost and the day still made +$167.50, so that loss was small - not a full 60-point stop at the usual size. It fits split orders or adds, but does not say which.
- 23 Nov: the evaluation account shows +$3,647.78, the calendar $649.50. Price ran at most 94 points past the edge in his bar, so $3,647.78 took at least 19 MNQ.
- Search over exits, adds and size rules: no model explains the day dollars. Best miss factor 2.26 with 23 Nov (29 % of shuffled searches do as well), 1.82 without (10 %).
  Adds do not beat no adds clearly (1.82 against 1.86). The trailing stop is best with 23 Nov (12 %) and poor without it (54 %).
- Best lead, weak: target or size that grows with the 5-day range (5-6 % in its family, before counting the other families). The same lead came up on the same days before, so it is not a second proof.
- Limits: 2-10 Nov and 13 Nov use the rule's signals, not charted trades; 18 Nov is left out; the size may also have been changed by hand.
""".strip())
open(os.path.join(H, "pnl_size.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
