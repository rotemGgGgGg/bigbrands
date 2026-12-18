"""HOD / LOD stage 4 - the timing map: at what time of day, and after how long a hold, is the RTH high / low catchable
better than chance? Spec: PROMPT_STAGE4.md. Two phases, each run once:

    python hodlod\\stage4.py discover   NQ 2011-2022 only (confirmation data is never loaded): engine checks, Part A (minute
                                        map), Part B1 (hold probability), Part B2 (600 tradeable cells), Part C (day filters)
                                        -> RESULTS_STAGE4.md + PREREG_STAGE4.md (this file's sha256, the qualified cells, the
                                        filters, the pass criteria). Refuses if PREREG_STAGE4.md exists.
    python hodlod\\stage4.py confirm    NQ 2023-2026 and ES 2011-2026, ONLY the registered cells. Refuses if this file's hash
                                        differs from PREREG_STAGE4.md or if the confirmation was already run.

Decisions the spec leaves open (fixed here, before any run; copied into PREREG_STAGE4.md):
  - RTH minutes 09:30-15:59 = index 0-389. Trades are flat at 15:55 = the close of the 15:54 minute (index 384), as in
    stage 1. A trigger must be at index <= 383 so that at least one minute is left.
  - running low L_t = min low of minutes 0..t; its minute s = the minute that low was first touched; age a = t - s.
    "The first minute in the window where the running low reaches age a" = the first minute in the window with age
    EXACTLY a (a fresh event: the low has just completed a minutes). A low already older than a when the window opens
    does not trigger that cell.
  - "final LOD" = the RTH low to 16:00 (index 389). Highs are mirrored everywhere.
  - random-walk replicas are built here, vectorised (stage 1's walk() loops over days and is too slow for 200 replicas):
    the same days, every day starting at its real 09:30 open, each day's own 1-minute volatility, NQ's RTH U-shaped
    profile, 4 sub-steps a minute. A replica's ATR is its own 14-day RTH range. 200 replicas for Part A and B1,
    20 for the B2 walk placebo (the trade engine is the slow part; 20 x ~3,000 days is enough for a mean).
  - random-time twin: same day, same window, a uniform random minute in the window (<= index 383), same side, the same
    stop distance in points (after the floor). Seed 7.
  - costs: COST = 0.87 NQ points (stage 1); ES 0.5 points (0.5 tick a side + MES commission, as in stage 3b); stress 1.5x.
  - stop and target in the same minute: stop (conservative). Target R and the stop are fixed at entry.
  - Part C: terciles cut on discovery days. A multi-group filter keeps its best group; "better side vs worse side" =
    that group vs all other groups (Welch t). Kept only if mean difference >= 0.15R and t >= 2; at most one filter per
    cell (the highest t).
  - t = mean / (std / sqrt n) of net R per trade.
"""
import os, sys, json, hashlib, tempfile, argparse, numpy as np, pandas as pd
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_)
import hodlod as S1

R0, NR = 930, 390                        # RTH start (session minute) and length
LAST = 384                               # the 15:54 minute: flat at its close (= 15:55)
WINS = [(i * 30, (i + 1) * 30) for i in range(12)]          # 09:30-10:00 ... 15:00-15:30, in RTH index
AGES = (5, 10, 15, 30, 60)
SIDES = ("long", "short")                # long = the running LOW holds; short = the running HIGH holds
EXITS = (2, 3, 5, 10, None)              # None = hold to 15:55
TICK = S1.TICK
COSTS = {"NQ": S1.COST, "ES": 0.5}
DISC_END = pd.Timestamp("2023-01-01")
PREREG = os.path.join(H_, "PREREG_STAGE4.md"); RES = os.path.join(H_, "RESULTS_STAGE4.md")
OUT = []


def say(x=""):
    print(x, flush=True); OUT.append(x)


def own_hash():
    return hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r", b"")).hexdigest()


def wname(w):
    a, b = WINS[w]; f = lambda m: f"{(m + R0 + 1080) // 60 % 24:02d}:{(m + R0 + 1080) % 60:02d}"
    return f"{f(a)}-{f(b)}"


def ename(e):
    return "hold 15:55" if e is None else f"{e}R"


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 and x.std() > 0 else 0.0


# ------------------------------------------------------------------ data
def load_until(mk, end=None):
    """stage 1's load(), but sessions on or after `end` are cut from the raw file BEFORE anything is built"""
    z = dict(np.load(os.path.join(S1.DATA, "databento", f"{mk}.npz")))
    if end is not None:
        t = pd.to_datetime(z["t"].astype(np.int64) * 60, unit="s", utc=True).tz_convert(S1.NY).tz_localize(None)
        keep = np.asarray((t + pd.Timedelta(hours=6)).normalize() < end)
        z = {k: v[keep] for k, v in z.items()}
    tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "databento"))
    np.savez(os.path.join(tmp, "databento", f"{mk}.npz"), **z)
    return S1.load(mk, root=os.path.join(tmp, ""))


def rth(D, days):
    """RTH matrices for the chosen sessions + per-day info"""
    sl = slice(R0, R0 + NR)
    X = dict(o=D["O"][days, sl], h=D["H"][days, sl], l=D["L"][days, sl], c=D["C"][days, sl], atr=D["atr"][days],
             per=D["per"][days], d=D["d"][days])
    X["gap"] = np.abs(D["O"][days, R0] - D["C"][days - 1, R0 + NR - 1]) / X["atr"]
    X["onr"] = (D["H"][days, :R0].max(1) - D["L"][days, :R0].min(1)) / X["atr"]
    X["pup"] = (D["C"][days - 1, R0 + NR - 1] > D["O"][days - 1, R0]).astype(int)
    X["dow"] = np.array([d.weekday() for d in X["d"]])
    return X


def day_list(D, lo=None, hi=None):
    return np.array([s for s in range(15, len(D["C"])) if D["valid"][s] and np.isfinite(D["atr"][s]) and D["per"][s] >= 0
                     and (lo is None or D["d"][s] >= lo) and (hi is None or D["d"][s] < hi)])


# ------------------------------------------------------------------ random walk (vectorised)
def walk_profile(X):
    r = np.diff(np.c_[X["o"][:, :1], X["c"]], axis=1)
    sd = r.std(1); sd[sd <= 0] = np.median(sd[sd > 0])
    U = np.sqrt(((r / sd[:, None]) ** 2).mean(0))
    return sd, U


def walk_rep(X, sd, U, seed, plant=False):
    rng = np.random.default_rng(seed); n = len(sd)
    z = rng.normal(size=(n, NR, 4)) * (sd[:, None, None] * U[None, :, None] / 2)
    x = X["o"][:, :1, None] + np.cumsum(z.reshape(n, -1), 1).reshape(n, NR, 4)
    o = np.c_[X["o"][:, :1], x[:, :-1, 3]]; h = np.maximum(x.max(2), o); l = np.minimum(x.min(2), o); c = x[:, :, 3].copy()
    rg = h.max(1) - l.min(1); cs = np.r_[0, np.cumsum(rg)]
    atr = np.full(n, np.nan); atr[14:] = (cs[14:-1] - cs[:-15]) / 14
    W = dict(o=o, h=h, l=l, c=c, atr=atr, per=X["per"])
    if plant:   # "the 10:00-10:30 low with age >= 15 is the LOD 70 % of the time"
        lm, age = run_low(l)
        t = trig(age, 15, WINS[1])
        for i in np.flatnonzero((t >= 0) & (rng.random(n) < 0.7)):
            j = t[i]; fut = l[i, j + 1:].min() if j + 1 < NR else np.inf
            lift = max(0.0, lm[i, j] - fut + TICK)
            for k in ("o", "h", "l", "c"): W[k][i, j + 1:] += lift
    return W


# ------------------------------------------------------------------ core: running extreme, age, triggers
def run_low(l):
    lm = np.minimum.accumulate(l, 1); idx = np.arange(l.shape[1])[None, :]
    new = np.c_[np.ones((len(l), 1), bool), lm[:, 1:] < lm[:, :-1]]
    s = np.maximum.accumulate(np.where(new, idx, 0), 1)
    return lm, idx - s


def trig(age, a, win):
    """first minute in the window (and <= LAST-1) with age exactly a; -1 if none"""
    w0, w1 = win; w1 = min(w1, LAST)
    if w1 <= w0: return np.full(len(age), -1)
    m = age[:, w0:w1] == a
    return np.where(m.any(1), w0 + m.argmax(1), -1)


def side_view(P, side):
    """long works on lows; short = the same engine on negated prices (high -> -low)"""
    if side == "long": return P["o"], P["h"], P["l"], P["c"]
    return -P["o"], -P["l"], -P["h"], -P["c"]


def resolve(h, l, c, rows, t, e, dist):
    """long trades (rows, entry minute t, entry e, stop distance dist) -> gross R per exit (len(EXITS) columns).
    From the minute after entry to LAST; stop first in a shared minute; flat at the close of LAST."""
    n = len(rows); out = np.zeros((n, len(EXITS)))
    if not n: return out
    H, L = h[rows], l[rows]; idx = np.arange(NR)[None, :]
    fut = (idx > t[:, None]) & (idx <= LAST)
    st = e - dist
    sh = (L <= st[:, None]) & fut; i_s = np.where(sh.any(1), sh.argmax(1), 10 ** 6)
    close = (c[rows, LAST] - e) / dist
    for k, T in enumerate(EXITS):
        if T is None:
            out[:, k] = np.where(i_s < 10 ** 6, -1.0, close); continue
        th = (H >= (e + T * dist)[:, None]) & fut; i_t = np.where(th.any(1), th.argmax(1), 10 ** 6)
        out[:, k] = np.where(i_t < i_s, float(T), np.where(i_s < 10 ** 6, -1.0, close))
    return out


def lowage(P, side):
    key = "_la_" + side
    if key not in P:
        o, h, l, c = side_view(P, side); P[key] = (o, h, l, c) + run_low(l)
    return P[key]


def b1_final(P, side):
    """(window, age) -> share of triggers whose running extreme is the final one"""
    o, h, l, c, lm, age = lowage(P, side); out = {}
    for a in AGES:
        for w in range(len(WINS)):
            t = trig(age, a, WINS[w]); r = np.flatnonzero(t >= 0)
            out[(w, a)] = (lm[r, t[r]] == lm[r, NR - 1]).mean() if len(r) else np.nan
    return out


def cell_trades(P, side, a, w, cost, twin_rng=None):
    """one (side, age, window) for every day -> dict with rows, gross[n, exits], dist, final(bool), twin gross"""
    o, h, l, c, lm, age = lowage(P, side)
    t = trig(age, a, WINS[w]); rows = np.flatnonzero(t >= 0); t = t[rows]
    res = dict(rows=rows, t=t, final=(lm[rows, t] == lm[rows, NR - 1]))
    e = c[rows, t]; atr = P["atr"][rows]
    dist = e - (lm[rows, t] - 2 * TICK)
    dist = np.maximum(dist, 0.10 * atr)
    ok = np.isfinite(atr) & (dist <= 0.35 * atr)
    rows, t, e, dist = rows[ok], t[ok], e[ok], dist[ok]
    res.update(trows=rows, tt=t, dist=dist, gross=resolve(h, l, c, rows, t, e, dist), cost=cost / dist)
    if twin_rng is not None:
        w0, w1 = WINS[w]; w1 = min(w1, LAST)
        rt = twin_rng.integers(w0, w1, len(rows)); et = c[rows, rt]
        res["twin"] = resolve(h, l, c, rows, rt, et, dist)
    return res


def net(r, k, mult=1.0, twin=False):
    g = r["twin"][:, k] if twin else r["gross"][:, k]
    return g - mult * r["cost"]


# ------------------------------------------------------------------ engine checks
def causality(D, days, n=300, seed=11):
    rng = np.random.default_rng(seed); ok = 0
    for _ in range(n):
        s = days[rng.integers(len(days))]; t = int(rng.integers(0, NR))
        full = D["L"][s, R0:R0 + NR]; lm, age = run_low(full[None, :])
        cut = full.copy(); cut[t + 1:] = np.nan
        lc = np.minimum.accumulate(np.where(np.isnan(cut), np.inf, cut))[None, :]
        new = np.r_[True, lc[0, 1:] < lc[0, :-1]]; sc = np.maximum.accumulate(np.where(new, np.arange(NR), 0))
        ok += (lc[0, t] == lm[0, t]) and (t - sc[t] == age[0, t])
    return ok, n


def planted(X, sd, U):
    """the engine must find the planted cell (long, 10:00-10:30, age 15) on a walk where that low is the LOD 70 % of the time"""
    P = walk_rep(X, sd, U, seed=999, plant=True)
    Wr = [walk_rep(X, sd, U, seed=1000 + i) for i in range(5)]
    w, a = 1, 15
    rp = cell_trades(P, "long", a, w, COSTS["NQ"], np.random.default_rng(7))
    hold = rp["final"].mean()
    hold_w = np.mean([cell_trades(Q, "long", a, w, COSTS["NQ"])["final"].mean() for Q in Wr])
    k = EXITS.index(3)
    m = net(rp, k).mean(); mt = net(rp, k, twin=True).mean()
    mw = np.mean([net(cell_trades(Q, "long", a, w, COSTS["NQ"]), k).mean() for Q in Wr])
    return hold, hold_w, m, mt, mw, tstat(net(rp, k))


# ------------------------------------------------------------------ discovery
def discover():
    if os.path.exists(PREREG): sys.exit("PREREG_STAGE4.md exists: discovery already ran and the cells are locked. Not running.")
    print("loading NQ up to 2022 (confirmation years are cut before anything is built) ...", flush=True)
    D = load_until("NQ", DISC_END)
    days = day_list(D, hi=DISC_END); X = rth(D, days)
    say("# HOD / LOD stage 4 — the timing map")
    say(f"Discovery: NQ {X['d'][0].date()} to {X['d'][-1].date()}, {len(days)} full days (2011-19: {(X['per'] == 0).sum()}, "
        f"2020-22: {(X['per'] == 1).sum()}). Confirmation data (NQ 2023-26, ES) was not loaded in this phase.")
    say()
    ok, n = causality(D, days)
    sd, U = walk_profile(X)
    ph = planted(X, sd, U)
    say("## Engine checks")
    say(f"- Causality: the running low and its age rebuilt from data cut at a random minute = the full build on {ok} of {n}.")
    say(f"- Planted test (walk where the 10:00-10:30 low with age 15 is the LOD 70 % of the time): hold probability "
        f"{100 * ph[0]:.1f} % vs {100 * ph[1]:.1f} % on clean walks; 3R net {ph[2]:+.3f}R (t {ph[5]:+.1f}) vs random-time twin "
        f"{ph[3]:+.3f}R and clean walks {ph[4]:+.3f}R -> {'FOUND' if ph[0] - ph[1] > 0.2 and ph[2] - ph[3] > 0.1 else 'NOT FOUND'}.")
    say()
    print("random walks: 200 for A and B1, the first 20 also for B2 ...", flush=True)
    NW, NB2 = 200, 20
    wA = {"h": [], "l": []}; wB1 = {sd_: [] for sd_ in SIDES}; wB2 = {}
    for i in range(NW):
        W = walk_rep(X, sd, U, seed=i)
        wA["h"].append(np.argmax(W["h"], 1) // 5); wA["l"].append(np.argmin(W["l"], 1) // 5)
        for side in SIDES: wB1[side].append(b1_final(W, side))
        if i < NB2:
            for side in SIDES:
                for w in range(len(WINS)):
                    for a in AGES:
                        q = cell_trades(W, side, a, w, COSTS["NQ"])
                        for k in range(len(EXITS)):
                            if len(q["trows"]): wB2.setdefault((side, w, a, k), []).append(net(q, k).mean())
        del W
        if i % 20 == 0: print(f"  walk {i}/{NW}", flush=True)
    wA = {k: np.array(v) for k, v in wA.items()}

    # ---------- Part A
    say("## Part A — when the RTH high / low is first touched (5-minute bins, % of days)")
    say("Band = 2.5-97.5 % of 200 random walks. A bin is flagged only if real is outside the band in BOTH sub-periods.")
    say()
    for nm, arr, f in (("HOD", "h", np.argmax), ("LOD", "l", np.argmin)):
        real = f(X[arr], 1) // 5
        wk = wA[arr]
        rows, flags = [], []
        for b in range(NR // 5):
            r = [f"{(b * 5 + R0 + 1080) // 60 % 24:02d}:{(b * 5 + R0 + 1080) % 60:02d}"]; fl = True
            for p in (0, 1):
                m = X["per"] == p; rv = 100 * (real[m] == b).mean(); wv = 100 * (wk[:, m] == b).mean(1)
                lo, md, hi = np.percentile(wv, [2.5, 50, 97.5]); fl &= not (lo <= rv <= hi)
                r += [f"{rv:.1f}", f"{md:.1f} ({lo:.1f}-{hi:.1f})"]
            r.append("**yes**" if fl else ""); rows.append(r); flags.append(fl)
        say(f"**{nm}**")
        S1.OUT = OUT; S1.table(["bin", "2011-19 real", "2011-19 walk (band)", "2020-22 real", "2020-22 walk (band)", "flag"], rows)
        try:
            import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(11, 3.2)); xb = np.arange(NR // 5)
            ax.fill_between(xb, *np.percentile([[100 * (wk[i] == b).mean() for b in xb] for i in range(len(wk))], [2.5, 97.5], axis=0), alpha=.3, label="walk 95 % band")
            ax.plot(xb, [100 * (real == b).mean() for b in xb], lw=1.4, label="NQ 2011-22")
            ax.set_xticks(xb[::6]); ax.set_xticklabels([f"{(b * 5 + R0 + 1080) // 60 % 24:02d}:{(b * 5 + R0 + 1080) % 60:02d}" for b in xb[::6]])
            ax.set_ylabel("% of days"); ax.set_title(f"{nm}: first touch by 5-minute bin"); ax.legend(); fig.tight_layout()
            fig.savefig(os.path.join(H_, f"stage4_{nm.lower()}.png"), dpi=130); plt.close(fig)
            say(f"![{nm}](stage4_{nm.lower()}.png)"); say()
        except Exception as ex:
            say(f"(chart not drawn: {ex})"); say()

    # ---------- Part B1
    say("## Part B1 — P(the running low / high is the final one | window, age held)")
    say("Cells: real % (n) / walk median % / excess. One sample per day per cell: the first minute in the window at that exact age.")
    say()
    b1best = []
    for side in SIDES:
        rows = []
        for w in range(len(WINS)):
            r = [wname(w)]
            for a in AGES:
                rr = cell_trades(X, side, a, w, COSTS["NQ"])
                if not len(rr["rows"]): r.append("-"); continue
                wv = np.nanmedian([q[(w, a)] for q in wB1[side]])
                rv = rr["final"].mean(); r.append(f"{100 * rv:.0f} ({len(rr['rows'])}) / {100 * wv:.0f} / {100 * (rv - wv):+.0f}")
                b1best.append((rv - wv, side, w, a, rv, wv))
            rows.append(r)
        say(f"**{'LOW holds (long)' if side == 'long' else 'HIGH holds (short)'}**")
        S1.OUT = OUT; S1.table(["window"] + [f"age {a}" for a in AGES], rows)

    # ---------- Part B2
    print("B2: 600 cells ...", flush=True)
    cells = []
    for side in SIDES:
        for w in range(len(WINS)):
            for a in AGES:
                rr = cell_trades(X, side, a, w, COSTS["NQ"], np.random.default_rng(7))
                if not len(rr["trows"]): continue
                per = X["per"][rr["trows"]]
                for k, ex in enumerate(EXITS):
                    x = net(rr, k)
                    wm = np.nanmean(wB2[(side, w, a, k)]) if (side, w, a, k) in wB2 else np.nan
                    c = dict(side=side, w=w, a=a, exit=ex, k=k, n=len(x), mean=float(x.mean()), t=tstat(x),
                             m0=float(x[per == 0].mean()) if (per == 0).any() else np.nan, m1=float(x[per == 1].mean()) if (per == 1).any() else np.nan,
                             twin=float(net(rr, k, twin=True).mean()), walk=float(wm), stress=float(net(rr, k, 1.5).mean()))
                    c["q"] = bool(c["m0"] > 0 and c["m1"] > 0 and c["t"] >= 3.0 and c["mean"] - c["twin"] >= 0.10 and c["mean"] - c["walk"] >= 0.10 and c["n"] >= 150)
                    cells.append(c)
    C = pd.DataFrame(cells)
    say(f"## Part B2 — tradeable cells ({len(C)} with trades out of 600)")
    say("**600 cells: about 30 look good by luck at p < 0.05.** Qualify = mean > 0 in both sub-periods, t >= 3, "
        ">= +0.10R over the random-time twin, >= +0.10R over the walk, n >= 150. Top 5 by t at most.")
    say()
    show = lambda df: [[c.side, wname(int(c.w)), int(c.a), ename(None if pd.isna(c.exit) else int(c.exit)), int(c.n), f"{c.mean:+.3f}", f"{c.t:+.2f}",
                        f"{c.m0:+.3f} / {c.m1:+.3f}", f"{c.twin:+.3f}", f"{c.walk:+.3f}", f"{c.stress:+.3f}", "**yes**" if c.q else ""] for c in df.itertuples()]
    head = ["side", "window", "age", "exit", "n", "mean R", "t", "2011-19 / 2020-22", "twin", "walk", "at 1.5x cost", "qualifies"]
    Q = C[C.q].sort_values("t", ascending=False).head(5)
    say(f"**Qualified: {int(C.q.sum())} cells**" + (" (top 5 kept)" if C.q.sum() > 5 else ""))
    S1.OUT = OUT
    if len(Q): S1.table(head, show(Q))
    say("**Top 20 by t, qualified or not (so luck is visible)**"); S1.table(head, show(C.sort_values("t", ascending=False).head(20)))

    # ---------- Part C
    reg = []
    if len(Q):
        say("## Part C — day filters for the qualified cells (discovery only)")
        cuts = {"gap": np.nanpercentile(X["gap"], [100 / 3, 200 / 3]).tolist(), "onr": np.nanpercentile(X["onr"], [100 / 3, 200 / 3]).tolist()}
        for c in Q.itertuples():
            rr = cell_trades(X, c.side, int(c.a), int(c.w), COSTS["NQ"]); x = net(rr, int(c.k)); r_ = rr["trows"]
            groups = {"gap": np.digitize(X["gap"][r_], cuts["gap"]), "onr": np.digitize(X["onr"][r_], cuts["onr"]),
                      "prior day up": X["pup"][r_], "weekday": X["dow"][r_]}
            best = None; lines = []
            for f, g in groups.items():
                vals = sorted(set(g.tolist())); means = {v: x[g == v].mean() for v in vals if (g == v).sum() >= 20}
                if len(means) < 2: continue
                bv = max(means, key=means.get); a_, b_ = x[g == bv], x[g != bv]
                diff = a_.mean() - b_.mean(); tt = diff / np.sqrt(a_.var(ddof=1) / len(a_) + b_.var(ddof=1) / len(b_))
                okf = diff >= 0.15 and tt >= 2; lines.append(f"{f} = {bv}: {diff:+.3f}R vs the rest, t {tt:+.2f}{' -> kept' if okf else ''}")
                if okf and (best is None or tt > best[2]): best = (f, int(bv), tt)
            say(f"- {c.side} {wname(int(c.w))} age {int(c.a)} {ename(None if pd.isna(c.exit) else int(c.exit))}: " + "; ".join(lines))
            reg.append(dict(side=c.side, w=int(c.w), a=int(c.a), k=int(c.k), filter=None if best is None else dict(name=best[0], keep=best[1])))
        say()
        say(f"Tercile cut-offs (discovery): gap {cuts['gap']}, ON range {cuts['onr']} (in ATR). Weekday 0 = Monday.")
        reg = dict(cells=reg, cuts=cuts)
    else:
        reg = dict(cells=[], cuts={})
        say("## Result: no cell qualifies. **No time window is better than chance.** Nothing goes to confirmation.")
    say()
    b1best.sort(reverse=True); ex_, sd_, w_, a_, rv_, wv_ = b1best[0]
    ans = ["## Answer (5 lines)"]
    if len(Q):
        c = Q.iloc[0]
        ans.append(f"- Best cell in discovery: {'LOD' if c.side == 'long' else 'HOD'} in {wname(int(c.w))}, after it held {int(c.a)} minutes, exit {ename(None if pd.isna(c.exit) else int(c.exit))}: {c['mean']:+.3f}R net a trade, t {c.t:+.2f}, n {int(c.n)}.")
        ans.append(f"- {int(C.q.sum())} of {len(C)} cells qualified; with 600 cells about 30 look good by luck, so this is a candidate, not a result.")
        ans.append("- Only `stage4.py confirm` (NQ 2023-26 + ES, run once) can say if it is real.")
    else:
        ans.append("- **No time of day beats chance.** None of the 600 cells passed the discovery rules on NQ 2011-2022.")
        ans.append(f"- Largest hold-probability excess over a random walk: {'LOD' if sd_ == 'long' else 'HOD'} {wname(w_)}, held {a_} min: {100 * rv_:.0f} % vs {100 * wv_:.0f} % — a description, not a trade.")
    for k_, line in enumerate(ans): OUT.insert(2 + k_, line)
    OUT.insert(2 + len(ans), "")
    say("## Not tested, ideas")
    say("- (none added by the engine; anything new goes here, not into this run)")
    open(RES, "w", encoding="utf-8").write("\n".join(OUT) + "\n")
    write_prereg(reg)
    print(f"\nwritten {RES} and {PREREG}", flush=True)


def write_prereg(reg):
    cl = "\n".join(f"- {c['side']} · {wname(c['w'])} · age {c['a']} · exit {ename(EXITS[c['k']])}"
                   + (f" · filter {c['filter']['name']} = {c['filter']['keep']}" if c["filter"] else " · no filter") for c in reg["cells"]) or "- none (no time window beats chance)"
    txt = f"""# HOD / LOD stage 4 — registration (written by `stage4.py discover`, before any confirmation data was loaded)

**stage4.py sha256 (line endings ignored): `{own_hash()}`** — `stage4.py confirm` refuses to run if it differs.

## Registered cells
{cl}

## Pass criteria (per cell, NQ 2023-26 and ES 2011-26 separately; costs NQ 0.87 pts, ES 0.5 pts)
1. Mean net R > 0 on NQ 2023-26 AND on ES.
2. Pooled confirmation t >= 2.0.
3. Mean > 0 at 1.5x cost.
4. Beats its random-time twin in confirmation (pooled mean).
With a filter, the filtered version is the one judged; the unfiltered one is reported next to it.

## Decisions
See the docstring of stage4.py (fixed before the discovery run).

<!-- registry: {json.dumps(reg)} -->
"""
    open(PREREG, "w", encoding="utf-8").write(txt)


# ------------------------------------------------------------------ confirmation
def confirm():
    if not os.path.exists(PREREG): sys.exit("PREREG_STAGE4.md is missing: run discover first.")
    pre = open(PREREG, encoding="utf-8").read()
    if own_hash() not in pre: sys.exit("stage4.py differs from the code registered in PREREG_STAGE4.md. Not running.")
    if os.path.exists(RES) and "## Confirmation" in open(RES, encoding="utf-8").read(): sys.exit("Confirmation already ran. Not running.")
    reg = json.loads(pre.split("<!-- registry: ")[1].split(" -->")[0])
    OUT.append("\n## Confirmation (run once: NQ 2023-26 and ES 2011-26, registered cells only)")
    if not reg["cells"]:
        OUT.append("No registered cells: nothing to confirm. Answer stays: no time window beats chance.")
        open(RES, "a", encoding="utf-8").write("\n".join(OUT) + "\n"); print("\n".join(OUT)); return
    print("loading NQ and ES ...", flush=True)
    DN, DE = S1.load("NQ"), S1.load("ES")
    XN = rth(DN, day_list(DN, lo=DISC_END)); XE = rth(DE, day_list(DE))
    rows = []
    for c in reg["cells"]:
        res = {}
        for nm, X, cost in (("NQ", XN, COSTS["NQ"]), ("ES", XE, COSTS["ES"])):
            rr = cell_trades(X, c["side"], c["a"], c["w"], cost, np.random.default_rng(7)); k = c["k"]
            m = np.ones(len(rr["trows"]), bool)
            if c["filter"]:
                f = c["filter"]; r_ = rr["trows"]
                g = {"gap": np.digitize(X["gap"][r_], reg["cuts"]["gap"]) if reg["cuts"] else None,
                     "onr": np.digitize(X["onr"][r_], reg["cuts"]["onr"]) if reg["cuts"] else None,
                     "prior day up": X["pup"][r_], "weekday": X["dow"][r_]}[f["name"]]
                m = g == f["keep"]
            res[nm] = dict(x=net(rr, k)[m], x1=net(rr, k, 1.5)[m], tw=net(rr, k, twin=True)[m], xa=net(rr, k))
        pool = np.r_[res["NQ"]["x"], res["ES"]["x"]]; pool1 = np.r_[res["NQ"]["x1"], res["ES"]["x1"]]; tw = np.r_[res["NQ"]["tw"], res["ES"]["tw"]]
        mN = res["NQ"]["x"].mean() if len(res["NQ"]["x"]) else np.nan; mE = res["ES"]["x"].mean() if len(res["ES"]["x"]) else np.nan
        crit = [mN > 0 and mE > 0, tstat(pool) >= 2.0, len(pool1) > 0 and pool1.mean() > 0, len(pool) > 0 and pool.mean() > tw.mean()]
        rows.append([f"{c['side']} {wname(c['w'])} age {c['a']} {ename(EXITS[c['k']])}" + (f" [{c['filter']['name']}={c['filter']['keep']}]" if c["filter"] else ""),
                     f"{len(res['NQ']['x'])} / {mN:+.3f}", f"{len(res['ES']['x'])} / {mE:+.3f}", f"{tstat(pool):+.2f}",
                     f"{pool1.mean():+.3f}" if len(pool1) else "-", f"{pool.mean():+.3f} vs {tw.mean():+.3f}" if len(pool) else "-",
                     f"{np.r_[res['NQ']['xa'], res['ES']['xa']].mean():+.3f}", "**PASS**" if all(crit) else "FAIL"])
    OUT.append(""); OUT.append("| cell | NQ 2023-26 n / mean | ES n / mean | pooled t | at 1.5x cost | vs twin | unfiltered mean | verdict |")
    OUT.append("|---|---|---|---|---|---|---|---|")
    OUT.extend("| " + " | ".join(str(v) for v in r) + " |" for r in rows)
    open(RES, "a", encoding="utf-8").write("\n".join(OUT) + "\n"); print("\n".join(OUT))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("phase", choices=["discover", "confirm"]); a = ap.parse_args()
    discover() if a.phase == "discover" else confirm()
