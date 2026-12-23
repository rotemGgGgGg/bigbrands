"""The best rule pairs of two_bots.py on 38 months (and 16 Dec 2026): do they trade ~2.24 a day (1,777 trades) and win ~98.8 %?
Entry at the close of the minute the rule becomes true, 04:00-13:00 NY, 15-min cooldown per bot; exits +tp / -sl (points at
NQ 27,000, both in one bar = loss) else 16:00 NY; cost 0.5 pt. Placebo: same minutes and sides, moved to random other days.
    python botnq/two_bots_hist.py  -> botnq/two_bots_hist.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.argv = sys.argv[:1]
import mimic_factory as MF
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento"); OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def get(sym):
    z = np.load(os.path.join(DATA, sym + ".npz")); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    X = pd.DataFrame({k: z[k].astype(float) for k in "ohlcv"}, index=t); X = X[X.index >= "2023-09-10"]
    f = pd.read_csv(os.path.join(H, "recent_all_1m" + ("" if sym == "NQ" else "_ES") + ".csv")); hh = f.ny.str[:2].astype(int)
    tt = pd.to_datetime(f.date) + pd.to_timedelta(hh, unit="h") + pd.to_timedelta(f.ny.str[3:].astype(int), unit="m"); tt = tt.where(hh < 18, tt - pd.Timedelta(days=1))
    Y = pd.DataFrame({k: f[k].values.astype(float) for k in "ohlcv"}, index=tt); X = pd.concat([X, Y[Y.index > X.index[-1]]]); return X[~X.index.duplicated()].sort_index()
X, E = get("NQ"), get("ES")
base = MF.features(X, E); nym = np.asarray(X.index.hour * 60 + X.index.minute)
z = nym % 3 == 2; base["close3m"] = np.stack([z, z], 1); z = nym % 2 == 1; base["close2m"] = np.stack([z, z], 1)
P = {"P1": ("bigvol fresh2m30 fresh90 winA", "gap1m h07 pullback winA"), "P2": ("bigvol fresh2m30 fresh90 winA", "close3m fresh2m30 mom10big ny_am"),
     "P3": ("brk90 fresh2m30 vwslope winA", "close3m fresh2m30 mom10big ny_am"), "P4": ("bigvol day fresh2m60 mss15m", "gap1m h07 pullback winA"),
     "P5": ("bigvol day fresh2m60 mss15m", "close3m fresh2m30 mom10big ny_am")}
o, h, l, c = (X[k].values for k in "ohlc"); day = X.index.normalize(); dn = day.values; ok = (nym >= 240) & (nym < 780); start = X.index[-1] - pd.DateOffset(months=38)
days = np.unique(dn[ok & (day >= start) & (day.weekday < 5)]); pos = pd.Series(np.arange(len(X)), index=X.index)
def fire(r):
    m = np.logical_and.reduce([base[k] for k in r.split()]); on = m & ~np.r_[np.zeros((1, 2), bool), m[:-1]]; last = None; out = []
    for k in np.flatnonzero(on.any(1) & ok & (day >= start)):
        if last is not None and X.index[k] - last < pd.Timedelta("15min"): continue
        out.append((k, 1 if on[k, 0] else -1)); last = X.index[k]
    return out
def exits(S, tp, sl):
    R = []
    for k, s in S:
        e = c[k]; q = e / 27000; n = 960 - nym[k]; hh, ll = h[k+1:k+n], l[k+1:k+n]
        if len(hh) < 30: continue
        f, a = (hh - e, e - ll) if s == 1 else (e - ll, hh - e); w, b = f >= tp * q, a >= sl * q
        i, j = (w.argmax() if w.any() else 9999), (b.argmax() if b.any() else 9999)
        R.append(((tp if i < j else -sl if j < 9999 else (c[k+n-1] - e) * s / q)) - .5 / q)
    return np.array(R)
say(f"TWO BOTS, HISTORY | {pd.Timestamp(days[0]).date()} -> {pd.Timestamp(days[-1]).date()}, {len(days)} days | his v1 claim: 1,777 trades (~2.2 a day), 98.76 % wins")
rng = np.random.default_rng(5)
for nm, (a, b) in P.items():
    S = sorted(set(fire(a) + fire(b))); say(f"\n{nm}  A: {a}  |  B: {b}\n   {len(S):,} trades, {len(S)/len(days):.2f} a day")
    pl = []
    while len(pl) < 4 * len(S):
        k, s = S[rng.integers(len(S))]; t = pd.Timestamp(days[rng.integers(len(days))]) + pd.Timedelta(minutes=int(nym[k]))
        if t in pos.index: pl.append((pos[t], s))
    for tp, sl in ((5, 120), (10, 120), (15, 120), (10, 600)):
        r, q = exits(S, tp, sl), exits(pl, tp, sl); t = r.mean() / r.std(ddof=1) * len(r) ** .5
        say(f"   +{tp:2d}/-{sl}: win {np.mean(r>0):6.2%} (placebo {np.mean(q>0):6.2%}) | avg {r.mean():+6.2f} pts, t {t:+5.2f} (placebo {q.mean():+6.2f})")
    d16 = [f"{X.index[k].strftime('%H:%M')} {'long' if s==1 else 'short'} {c[k]:.0f}" for k, s in S if X.index[k].strftime("%Y-%m-%d") == "2026-12-16"]
    say(f"   16 Dec 2026 (his: 06:10 short ~26,250, 07:25 long ~26,345, 10:45 long ~26,140): {', '.join(d16) or 'no signal'}")
open(os.path.join(H, "two_bots_hist.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
