"""Shared base of the wide search (stage 1): minute matrices of NQ and ES by session, what is known before each day, entries at the
touch of a range edge, exits and filters. Everything a filter uses is complete before the entry minute.
    python base.py   -> BT_TMP/wide_base.pkl"""
import os, sys, pickle, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); TMP = os.environ["BT_TMP"]; CACHE = os.path.join(TMP, "wide_base.pkl")
DB = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "databento"); O = 360; END = 960                    # column = minute + 360; everything is flat at 16:00
SEL0, SEL1, JUD0, JUD1 = (pd.Timestamp(x) for x in ("2023-10-23", "2025-12-15", "2025-12-16", "2026-12-11"))
COMM = .67; SLIP = 1.25; STOPSLIP = .75; TIMESLIP = .25                                    # points a side of the trade; SLIP = mean cost of a fill 50 ms after the touch (payout/latency.txt)


def frame(sym):
    z = np.load(os.path.join(DB, sym + ".npz")); t = pd.to_datetime(z["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None); X = pd.DataFrame({k: z[k].astype(float) for k in "ohlcv"}, index=t); X = X[X.index >= "2021-06-01"]
    f = pd.read_csv(os.path.join(H, "..", "recent_all_1m" + ("_ES" if sym == "ES" else "") + ".csv")); hh = f.ny.str[:2].astype(int); d = pd.to_datetime(f.date) + pd.to_timedelta(hh, unit="h") + pd.to_timedelta(f.ny.str[3:].astype(int), unit="m"); d = d.where(hh < 18, d - pd.Timedelta(days=1))
    Y = pd.DataFrame({k: f[k].values.astype(float) for k in "ohlcv"}, index=d); X = pd.concat([X, Y[Y.index > X.index[-1]]]); return X[~X.index.duplicated()].sort_index()


def matrices(X, days=None):
    ses = (X.index + pd.Timedelta("6h")).normalize(); col = np.asarray(((X.index - ses).total_seconds() // 60).astype(int)) + O; ok = col < 1380
    if days is None: n = pd.Series(1, index=ses).groupby(level=0).size(); days = pd.DatetimeIndex([d for d in n.index if n[d] >= 600 and d.weekday() < 5])
    r = days.get_indexer(ses); ok &= r >= 0; out = {}
    for k in "ohlcv": A = np.full((len(days), 1380), np.nan, np.float32); A[r[ok], col[ok]] = X[k].values[ok]; out[k] = A
    return days, out


def build():
    X, E = frame("NQ"), frame("ES"); days, N = matrices(X); _, S = matrices(E, days); D = pd.DataFrame(index=days)
    with np.errstate(all="ignore"):
        hi, lo = np.nanmax(N["h"], 1), np.nanmin(N["l"], 1); cl = pd.DataFrame(N["c"][:, :O + 960]).ffill(axis=1).values[:, -1]; op = pd.DataFrame(N["o"][:, :60]).bfill(axis=1).values[:, 0]
    rng = pd.Series(hi - lo, index=days); D["adr"] = rng.rolling(5).mean().shift(1); D["volpct"] = D.adr.rolling(250, min_periods=120).rank(pct=True); c = pd.Series(cl, index=days)
    D["pclose"] = c.shift(1); D["pdir"] = np.sign(c - pd.Series(op, index=days)).shift(1); D["trend"] = np.sign(c - c.rolling(20).mean()).shift(1); D["open"] = op; D["dow"] = days.weekday
    pv = (N["h"] + N["l"] + N["c"]) / 3 * N["v"]; N["vw"] = (np.nancumsum(pv, 1) / np.maximum(np.nancumsum(N["v"], 1), 1)).astype(np.float32)
    H1 = X.resample("1h").agg({"h": "max", "l": "min", "c": "last"}).dropna(); st, sh, sl, state = [], np.nan, np.nan, 0; h, l, cc = H1.h.values, H1.l.values, H1.c.values      # last break of a confirmed 1H swing (two bars each side)
    for i in range(len(H1)):
        if i >= 4:
            if h[i - 2] == h[i - 4:i + 1].max(): sh = h[i - 2]
            if l[i - 2] == l[i - 4:i + 1].min(): sl = l[i - 2]
        if cc[i] > sh: state = 1
        elif cc[i] < sl: state = -1
        st.append(state)
    known = pd.Series(st, index=H1.index + pd.Timedelta("1h")); MS = np.zeros((len(days), 1380), np.int8)
    for i, d in enumerate(days): MS[i] = known.reindex(d + pd.to_timedelta(np.arange(-O, 1380 - O), unit="m"), method="ffill").fillna(0).values
    f5 = pd.DataFrame(N["h"]).ffill(axis=1).values, pd.DataFrame(N["l"]).ffill(axis=1).values, pd.DataFrame(N["c"]).ffill(axis=1).values; b5 = np.stack([np.nanmax(np.stack([f5[0][:, j::5] for j in range(5)]), 0), np.nanmin(np.stack([f5[1][:, j::5] for j in range(5)]), 0), f5[2][:, 4::5]])
    pc = np.c_[b5[2][:, :1], b5[2][:, :-1]]; tr = np.maximum(b5[0] - b5[1], np.maximum(abs(b5[0] - pc), abs(b5[1] - pc))); atr = pd.DataFrame(tr).T.rolling(14, min_periods=3).mean().T.values; A5 = np.repeat(np.c_[np.full(len(days), np.nan), atr[:, :-1]], 5, 1).astype(np.float32)      # ATR of the 14 last finished 5-minute bars
    keep = days >= "2023-10-01"; Z = dict(days=days[keep], D=D[keep], N={k: v[keep] for k, v in N.items()}, S={k: v[keep] for k, v in S.items() if k in "hlc"}, ms=MS[keep], a5=A5[keep]); pickle.dump(Z, open(CACHE, "wb")); return Z


Z = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else build(); DAYS, D, N, S = Z["days"], Z["D"], Z["N"], Z["S"]
RANGES = [(-360, 0), (-360, 180), (-360, 570), (0, 180), (0, 360), (0, 570), (120, 300), (180, 360), (180, 570), (360, 480), (360, 570), (480, 570), (540, 605), (570, 585), (570, 600), (570, 630), (570, 720), (600, 660), (660, 720), (720, 780)]
UNTIL = (60, 180, 360); SETS = [(a, b, u, k, w) for a, b in RANGES for u in UNTIL for k in (1, 2) for w in ("follow", "fade")]
TG = (8, 12, 16, 20, 30, 40, 60); SLF = (10, 15, 20, 30, 40, 60); SLN = [f"{x} pts" for x in SLF] + ["last 5 bars", "half range", "far side of the range", "1.5 ATR(5m)"]; TM = (30, 60, 120, 0); MODE = ("all", "half runs to 3x")
EX = [(a, b, c, d) for a in range(len(TG)) for b in range(len(SLN)) for c in range(len(TM)) for d in (0, 1)]


def signals(a, b, u, k, w, rows):
    """touch of the edge, first or second time, in minutes b..b+u. second = after price has gone back a quarter of the range. -> di, side of the EDGE (1 high), minute, edge, range"""
    R, W = slice(a + O, b + O), slice(b + O, min(b + u, 930) + O); out = []
    with np.errstate(all="ignore"): hi, lo = np.nanmax(N["h"][rows, R], 1), np.nanmin(N["l"][rows, R], 1)
    fine = np.isfinite(hi) & (np.isfinite(N["c"][rows, R]).mean(1) > .5); rg = hi - lo; add = .25 if w == "fade" else 0
    for s, lv, up, dn in ((1, hi, N["h"][rows, W], N["l"][rows, W]), (-1, -lo, -N["l"][rows, W], -N["h"][rows, W])):
        up, dn = np.nan_to_num(up, nan=-1e9), np.nan_to_num(dn, nan=1e9); hit = up >= lv[:, None] + (add if k == 1 else 0)
        if k == 2:
            f = np.where(hit.any(1), hit.argmax(1), 10**6)[:, None]; c = np.arange(up.shape[1])[None]; back = (dn <= (lv - .25 * rg)[:, None]) & (c > f); g = np.where(back.any(1), back.argmax(1), 10**6)[:, None]; hit = (up >= lv[:, None] + add) & (c > g)
        q = np.flatnonzero(hit.any(1) & fine & (rg > 0)); out.append(np.stack([rows[q], np.full(len(q), s), hit[q].argmax(1) + b, lv[q] * s, rg[q]]))
    return np.concatenate(out, 1).T


def stops(sg, w):
    """stop distance in points for every stop type: N x 10, clipped to 6..150; from what is known one minute before the entry"""
    di, e, m, lv, rg = sg[:, 0].astype(int), sg[:, 1], sg[:, 2].astype(int), sg[:, 3], sg[:, 4]; ix = (m + O)[:, None] - np.arange(1, 6); s = e if w == "follow" else -e
    with np.errstate(all="ignore"): lo, hi = np.nanmin(N["l"][di[:, None], ix], 1), np.nanmax(N["h"][di[:, None], ix], 1)
    last = np.where(s > 0, lv - lo, hi - lv); a = 1.5 * Z["a5"][di, m + O]; a = np.where(np.isfinite(a), a, 20)
    if w == "fade": last = hi - lo                                                         # beyond the edge there is no bar yet: the height of the last five bars
    return np.clip(np.nan_to_num(np.stack([np.full(len(sg), float(x)) for x in SLF] + [last, .5 * rg, rg, a], 1), nan=20.0), 6, 150)


def outcomes(sg, w, SL, fill=None):
    """points per trade after all costs for the 560 exits. Bars: in the entry bar a follow trade sees the bar's extreme first, a fade trade its loss first; the other
    extreme counts only if the bar opened nearer to the edge (open-near-extreme-far-close order). Later bars: stop first."""
    di, e, m, lv = sg[:, 0].astype(int), sg[:, 1], sg[:, 2].astype(int), sg[:, 3]; s = e if w == "follow" else -e; T_ = END - m.min(); ix = (m + O)[:, None] + np.arange(T_); bad = ix >= END + O; ix = np.minimum(ix, END + O - 1); r = np.arange(len(sg))
    h, l, c, o = (np.where(bad, np.nan, N[k][di[:, None], ix]).astype(np.float32) for k in "hlco"); o0 = np.where(np.isfinite(o[:, 0]), o[:, 0], lv)
    px = (np.where(e > 0, np.maximum(lv, o0), np.minimum(lv, o0)) + s * SLIP if w == "follow" else lv) if fill is None else fill; P, sc = px[:, None], s[:, None]
    up, dn = np.where(sc > 0, h - P, P - l), np.where(sc > 0, P - l, h - P); cl = (c - P) * sc; near = np.where(e > 0, h[:, 0] - o0 < o0 - l[:, 0], o0 - l[:, 0] < h[:, 0] - o0)      # the edge side came first
    if fill is None:
        if w == "follow": dn[:, 0] = np.where(near, dn[:, 0], -cl[:, 0])
        else: up[:, 0] = np.where(near, up[:, 0], cl[:, 0])
    up, dn = np.nan_to_num(up, nan=-1e9), np.nan_to_num(dn, nan=-1e9); U, W = np.maximum.accumulate(up, 1), np.maximum.accumulate(dn, 1); cl = pd.DataFrame(cl).ffill(axis=1).values; od = np.nan_to_num(-(o - P) * sc, nan=-1e9); B = 10**6
    first = lambda M, x: np.where(M[:, -1] >= x, (M >= (x[:, None] if np.ndim(x) else x)).argmax(1), B); ia = {t: first(U, t + .25) for t in sorted({t * f for t in TG for f in (1, 3)})}; ib = [first(W, SL[:, j]) for j in range(SL.shape[1])]; last = END - 1 - m
    loss = [np.where(ib[j] < B, -np.maximum(SL[:, j], np.where(ib[j] > 0, od[r, np.minimum(ib[j], T_ - 1)], 0)) - STOPSLIP, 0) for j in range(SL.shape[1])]; early = w == "follow" and fill is None
    def one(t, j, tm):
        lim = np.minimum(last, tm - 1) if tm else last; a, b = ia[t], ib[j]; win = (a <= lim) & ((a < b) | ((a == 0) & early)); los = ~win & (b <= lim); return np.where(win, t, np.where(los, loss[j], np.nan_to_num(cl[r, lim]) - TIMESLIP))
    base = {(t, j, tm): one(t, j, tm) for t in ia for j in range(SL.shape[1]) for tm in TM}; out = np.empty((len(sg), len(EX)), np.float32)
    for i, (a, j, tm, md) in enumerate(EX): x = base[(TG[a], j, TM[tm])]; out[:, i] = (x if not md else (x + base[(3 * TG[a], j, TM[tm])]) / 2) - COMM
    return out


FN = ["none", "narrow range", "middle range", "wide range", "range under 0.25 of a day", "range over 0.5 of a day", "ES broke its own edge too", "ES did not break", "calm weeks", "middle volatility", "wild weeks", "not Monday", "not Tuesday", "not Wednesday", "not Thursday", "not Friday", "gap with the trade", "gap against the trade", "big gap", "yesterday with the trade", "yesterday against", "20-day trend with", "20-day trend against", "day direction with", "day direction against", "near VWAP", "far from VWAP", "1H structure with", "1H structure against"]
FAM = [0, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10]


def filters(sg, a, b, w):
    di, e, m, lv, rg = sg[:, 0].astype(int), sg[:, 1], sg[:, 2].astype(int), sg[:, 3], sg[:, 4]; s = e if w == "follow" else -e; d = D.iloc[di]; adr = d.adr.values; R = slice(a + O, b + O)
    with np.errstate(all="ignore"):
        allr = np.nanmax(N["h"][:, R], 1) - np.nanmin(N["l"][:, R], 1); rel = pd.Series(allr / D.adr.values); pct = rel.rolling(120, min_periods=20).rank(pct=True).values[di]      # today's range is complete at entry
        eh, el = np.nanmax(S["h"][:, R], 1)[di], np.nanmin(S["l"][:, R], 1)[di]; es = np.zeros(len(sg), bool); known = np.zeros(len(sg), bool)
        for q in range(len(sg)):
            x = S["h"][di[q], b + O:m[q] + O] if e[q] > 0 else S["l"][di[q], b + O:m[q] + O]; known[q] = np.isfinite(eh[q]); es[q] = len(x) > 0 and (np.nanmax(np.r_[x, -1e9]) >= eh[q] if e[q] > 0 else np.nanmin(np.r_[x, 1e9]) <= el[q])
        gap = (N["o"][di, O + 570] - d.pclose.values) * s; late = m >= 571; gap = np.where(late, gap, (d.open.values - d.pclose.values) * s); vw = (lv - N["vw"][di, m + O - 1]) * e / adr; ms = Z["ms"][di, m + O] * s; dd = (lv - d.open.values) * s; ra = rg / adr; vp = d.volpct.values
        F = [np.ones(len(sg), bool), pct <= 1 / 3, (pct > 1 / 3) & (pct <= 2 / 3), pct > 2 / 3, ra < .25, ra > .5, known & es, known & ~es, vp <= 1 / 3, (vp > 1 / 3) & (vp <= 2 / 3), vp > 2 / 3] + [d.dow.values != k for k in range(5)]
        F += [gap > 0, gap < 0, abs(gap) > .3 * adr, d.pdir.values * s > 0, d.pdir.values * s < 0, d.trend.values * s > 0, d.trend.values * s < 0, dd > 0, dd < 0, vw < .15, vw > .3, ms > 0, ms < 0]
    return np.stack(F).astype(bool)


COMBO = [(i, 0) for i in range(len(FN))] + [(i, j) for i in range(1, len(FN)) for j in range(i + 1, len(FN)) if FAM[i] != FAM[j]]
def rows(lo, hi): return np.flatnonzero((DAYS >= lo) & (DAYS <= hi) & D.adr.notna().values)
def label(p):
    a, b, u, k, w = SETS[p["set"]]; t, j, tm, md = EX[p["ex"]]; f = [FN[x] for x in COMBO[p["f"]] if x]; hm = lambda x: f"{(x % 1440) // 60:02d}:{x % 60:02d}"
    return f"{'breakout' if w == 'follow' else 'fade'} of {hm(a)}-{hm(b)}, touch {k}, {min(u, 930 - b)} min, target {TG[t]}, stop {SLN[j]}, {'until 16:00' if not TM[tm] else f'{TM[tm]} min'}{', ' + MODE[md] if md else ''}" + (f" | {' + '.join(f)}" if f else "")
if __name__ == "__main__":
    r0, r1 = rows(SEL0, SEL1), rows(JUD0, JUD1); print("days", len(DAYS), "selection", len(r0), "judgement", len(r1), "| entries", len(SETS), "x exits", len(EX), "x filters", len(COMBO), "=", f"{len(SETS) * len(EX) * len(COMBO):,}"); print(D.isna().sum().to_dict())
