"""Live map: at every 15-minute close, the chance that the day's high (low) is already in, from three things: distance back from it, time left, how wild today is.
p = 2 Phi(s z + e) - 1, z = distance / (sigma x sqrt(share of the day's variance still to come) x wildness^b). Then: does anything add to it? (coloured candles, volume, sweeps, levels vs random levels)   python live.py NQ -> live_NQ.txt"""
import sys; from core import *; from scipy.stats import norm; from scipy.optimize import minimize
def build(m):
    S, A, r = frame(m); sg, _ = forecast(S, "smart"); q = sg.notna().values; S, sg, r = S[q], sg[q].values, r[q]; A = {k: v[q] for k, v in A.items()}; tr = (S.index < SPLIT); o = S.o.values[:, None]
    v = (r[tr] ** 2 / (sg[tr, None] ** 2)); v = np.minimum(v, np.quantile(v, .999)).mean(0); done = np.cumsum(v) / v.sum(); B = np.arange(2, N - 6, 3)                  # last 5-minute bar of each 15 minutes, until 16:30
    rem = 1 - done[B]; wild = np.sqrt((np.cumsum(r ** 2, 1)[:, B] + .05 * sg[:, None] ** 2) / (sg[:, None] ** 2 * (done[B] + .05))); D = {}
    H_, L_ = np.maximum.accumulate(A["h"], 1), np.minimum.accumulate(A["l"], 1)
    for s, X, fin in (("high", H_, A["h"].max(1)), ("low", L_, A["l"].min(1))): D[s] = dict(ext=X[:, B], dist=np.abs(X[:, B] - A["c"][:, B]) / (o * sg[:, None] * np.sqrt(rem)), y=(X[:, B] == fin[:, None]))
    return S, A, sg, B, rem, wild, D, tr
def prob(th, dist, wild): return np.clip(2 * norm.cdf(np.exp(th[0]) * dist / wild ** th[2] + th[1]) - 1, .002, .998)
def fitp(D, wild, tr):
    d = np.concatenate([D[s]["dist"][tr].ravel() for s in D]); y = np.concatenate([D[s]["y"][tr].ravel() for s in D]); w = np.concatenate([wild[tr].ravel()] * 2); return minimize(lambda t: np.mean((prob(t, d, w) - y) ** 2), [0, .05, .5], method="Nelder-Mead", options=dict(maxiter=200)).x
def bars15(A):
    n = A["c"].shape[0]; T = N // 3; return dict(o=A["o"][:, ::3], h=A["h"].reshape(n, T, 3).max(2), l=A["l"].reshape(n, T, 3).min(2), c=A["c"][:, 2::3], v=A["v"].reshape(n, T, 3).sum(2))
def zscore(c, n=50): x = pd.Series(c.ravel()); return ((x - x.rolling(n).mean()) / x.rolling(n).std()).values.reshape(c.shape)
if __name__ == "__main__":
    m = sys.argv[1]; S, A, sg, B, rem, wild, D, tr = build(m); te = ~tr; th = fitp(D, wild, tr); hh = lambda j: f"{(18 + (B[j] + 1) * 5 // 60) % 24:02d}:{(B[j] + 1) * 5 % 60:02d}"
    print(f"=== {m}: {tr.sum()} days to learn, {te.sum()} days to judge. speed {np.exp(th[0]):.3f}, shift {th[1]:.3f}, wildness power {th[2]:.2f}")
    print("share of the day's variance still to come: " + ", ".join(f"{hh(j)} {rem[j]:.3f}" for j in range(3, len(B), 4)))
    for s in D: D[s]["p"] = prob(th, D[s]["dist"], wild); base = D[s]["y"][tr].mean(0); y = D[s]["y"][te]; p = D[s]["p"][te]; print(f"{s}: error score (0 perfect, lower better) by clock only {np.mean((base - y) ** 2):.4f}, plain random walk {np.mean((np.clip(2 * norm.cdf(D[s]['dist'][te]) - 1, 0, 1) - y) ** 2):.4f}, ours {np.mean((p - y) ** 2):.4f}"); bb = np.digitize(p, np.arange(.1, 1, .1)); print("   says -> really: " + ", ".join(f"{p[bb == i].mean() * 100:.0f}->{y[bb == i].mean() * 100:.0f}" for i in range(10)))
    ks = [j for j in range(len(B)) if hh(j) in ("20:00", "00:00", "03:00", "06:00", "08:30", "09:30", "10:00", "10:30", "11:00", "12:00", "14:00", "15:00", "16:00")]; print("already in, all days 2011-2026, by hour (high / low): " + ", ".join(f"{hh(j)} {D['high']['y'][:, j].mean() * 100:.0f}/{D['low']['y'][:, j].mean() * 100:.0f}" for j in ks))
    b = bars15(A); T = len(B); np.seterr(all="ignore"); z = zscore(b["c"])[:, :T]; rng = (b["h"] - b["l"]); u = (b["c"] - b["l"]) / np.where(rng > 0, rng, 1); vol = pd.DataFrame(b["v"]); rv = (vol / vol.rolling(20).median().shift()).values[:, :T].copy(); rv[~np.isfinite(rv)] = np.nan; va = b["v"].ravel(); v10 = (va / pd.Series(va).rolling(10).mean().shift().values).reshape(b["v"].shape)[:, :T]
    asia = slice(24, 108); hr = (18 + (B + 1) * 5 / 60); o = S.o.values[:, None]; rows = []; g = np.random.default_rng(7); band = (B >= 107)
    ph, pl = S.h.shift().values[:, None], S.l.shift().values[:, None]; ah, al = A["h"][:, asia].max(1)[:, None], A["l"][:, asia].min(1)[:, None]
    for s, sn, prev, As in (("high", 1, ph, ah), ("low", -1, pl, al)):
        d = D[s]; ext = d["ext"]; res = d["y"] - d["p"]; zz = z * sn; uu = u[:, :T] if sn == 1 else 1 - u[:, :T]; c = b["c"][:, :T]; e4 = np.c_[np.full((len(S), 4), np.nan), ext[:, :-4]]; new = (ext - e4) * sn > 0; k = (ext / o - 1) * sn / sg[:, None]; near = d["dist"] < .35; C = {}
        C["coloured (z over 2)"] = zz > 2; C["strong colour (z over 2.7)"] = zz > 2.7; C["coloured, 0.1-0.5 back"] = (zz > 2) & (d["dist"] > .1) & (d["dist"] < .5); C["colour just ended"] = (zz < 2) & (np.c_[zz[:, :1] * 0, zz[:, :-1]] > 2)
        C["big volume for the hour (x2), candle toward it"] = (rv > 2) & (uu > .6) & near; C["big volume (x2 of last 10)"] = (v10 > 2) & near; C["big volume, closed away from it"] = (v10 > 2) & (uu < .35) & new
        C["swept yesterday's, back inside"] = new & ((ext - prev) * sn > 0) & ((e4 - prev) * sn <= 0) & ((c - prev) * sn < 0); C["swept Asia's, back inside"] = band & new & ((ext - As) * sn > 0) & ((e4 - As) * sn <= 0) & ((c - As) * sn < 0); C["broke yesterday's, stayed out"] = new & ((ext - prev) * sn > 0) & ((e4 - prev) * sn <= 0) & ((c - prev) * sn >= 0)
        K = {"seller near zone": (.745, .855) if sn == 1 else (.56, .645), "seller far zone": (1.35, 1.555), "our 80 line +-0.06": (1.2, 1.32) if sn == 1 else (1.29, 1.41)}
        for n, (a, e) in K.items(): f = 1.03 if n[0] == "s" else 1; C["extreme sits in " + n] = (k >= a * f) & (k <= e * f) & (d["dist"] > .1)
        C["coloured at a seller/our level"] = (zz > 2) & (C["extreme sits in seller near zone"] | C["extreme sits in seller far zone"] | C["extreme sits in our 80 line +-0.06"]); C["coloured at any other level over 0.5"] = (zz > 2) & (k > .5) & (d["dist"] > .1) & ~C["coloured at a seller/our level"]
        for n, q in C.items(): rows.append((n, s, q & np.isfinite(prev), res))
    print("\nDoes it add anything? real minus our chance, in points of percent (t = strength; |t| over 3 in both periods = real)"); 
    for n in dict.fromkeys(r_[0] for r_ in rows):
        out = f"  {n:46}"
        for per, q in (("2011-19", tr), ("2020-26", te)):
            day = [np.where(x[2][q], x[3][q], 0).sum(1) for x in rows if x[0] == n]; cnt = sum(x[2][q].sum() for x in rows if x[0] == n); t = sum(day); out += f" | {per} {t.sum() / max(cnt, 1) * 100:+5.1f} (t {t.sum() / max(np.sqrt((t ** 2).sum()), 1e-9):+.1f}, {cnt})"
        print(out)
    x = [r_ for r_ in rows if r_[0] == "coloured (z over 2)"]; print("coloured by hours, 2011-19 / 2020-26:", ", ".join(f"{a}-{e_}: " + "/".join(f"{sum(np.where(r_[2][q][:, w], r_[3][q][:, w], 0).sum() for r_ in x) / max(sum(r_[2][q][:, w].sum() for r_ in x), 1) * 100:+.1f}" for q in (tr, te)) for a, e_ in ((18, 24), (24, 27), (27, 32), (32, 33.5), (33.5, 35), (35, 38), (38, 41)) for w in [(hr > a) & (hr <= e_)]))
