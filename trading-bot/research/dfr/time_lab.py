"""TIME LAB - is there ANY relationship between a time-based candle and what NQ does at another time?

The theory, widened into four families. Every candle of a given time (5 / 15 / 30 / 60-minute candles, 18:00-17:00 NY)
is treated as an object with a direction, a shape and a range (its high / low). Can that object predict later price?
  F1 MEMORY  - the SAME time slot on earlier days: yesterday's 10:00 candle, last week's same weekday 10:00 candle, the
               last 5 days' 10:00 candles together -> direction of today's 10:00 candle. (Persistence of the same
               half-hour across days is a known effect in stocks: Heston-Korajczyk-Sadka 2010.)
  F2 SHAPE   - today's candle at time A: direction (close vs open), close location (upper / lower half of its range),
               wicks (bigger lower or upper wick) -> price 15 / 30 / 60 / 120 min after the candle closes, or to 15:45.
  F3 LEVELS  - the high and the low of yesterday's / last week's candle at time A, back-adjusted for rolls: when today's
               price touches them DURING THE SAME TIME (the 30-min window of A) -> bounce or through, 15..120 min / 15:45.
               Also the magnet test: are they touched MORE often than placebo levels at the same distance?
  F4 BREAK   - today's candle at time A is a range: the first break of its high or low later in the day (until 15:15)
               -> follow or fade, 15..120 min / 15:45.
Each cell (family x candle size x time x signal x horizon) is a one-trade-a-day rule. Values in basis points of price
(so 2015 and 2025 count the same), cost 1 NQ point per trade converted to bps of that day's price.

PROTOCOL (the same that caught PSP and AVP x TIME):
  - 2012-19 chooses: |t| >= 3, >= 150 trades, positive after cost, the direction (follow / fade) is the sign.
  - 2020-26 judges: KEPT = still positive after cost; STRONG = kept with t >= 2.
  - NULL per family (3 runs): the signal is taken from a RANDOM other day (F1, F2, F4) or the levels are moved by
    0.5-1.5 candle ranges (F3). REAL must beat NULL clearly in kept / strong counts, or the family is noise.
  - Also a COST-FREE count (does any relationship exist at all, even if too small to trade).

    python dfr\\time_lab.py              (a few minutes)
"""
import warnings, numpy as np, pandas as pd

warnings.filterwarnings("ignore", category=RuntimeWarning)
COST, EOD, LAST_ENTRY = 1.0, 1305, 1275
RES, HZ = (5, 15, 30, 60), (15, 30, 60, 120, 0)                    # 0 = exit at 15:45
TMIN, NMIN, NNULL = 3.0, 150, 3


def arrays(S):
    A = {k: np.stack([np.asarray(s[k], float) for s in S]) for k in "ohlc"}
    A["G"] = np.array([float(s.get("G", 0.0)) for s in S]); A["d"] = pd.DatetimeIndex([s["d"] for s in S])
    A["yr"] = A["d"].year.values; A["px"] = A["c"][:, 0]; A["cost"] = COST / A["px"] * 1e4
    return A


def candles(A, m):
    n, k = A["c"].shape[0], 1380 // m
    return A["o"][:, ::m], A["h"].reshape(n, k, m).max(2), A["l"].reshape(n, k, m).min(2), A["c"][:, m - 1::m]


def lag_index(d, days):
    """-> for every session the index of the session `days` calendar days back (1 = previous session if <= 4 days,
    7 = same weekday last week), -1 if missing."""
    pos = {x: i for i, x in enumerate(d)}; out = np.full(len(d), -1)
    for i, x in enumerate(d):
        if days == 1:
            if i > 0 and (x - d[i - 1]).days <= 4: out[i] = i - 1
        else:
            out[i] = pos.get(x - pd.Timedelta(days=days), -1)
    return out


def bps(A, pts):
    return pts / A["px"][:, None] * 1e4


def exit_at(A, end, h):
    """close at minute end+h (h = 0 -> 15:45), NaN if beyond 15:45. end: (n, k) minute index of the entry close."""
    j = np.full_like(end, EOD) if h == 0 else end + h
    ok = (end < LAST_ENTRY) & (j <= EOD)
    jj = np.clip(j, 0, 1379); out = np.take_along_axis(A["c"], jj.astype(int), 1)
    return np.where(ok, out, np.nan)


# ---------------------------------------------------------------- families -> dict name -> (n_days,) raw signed bps
def f1_memory(A, src=None):
    """signal = sign of the same slot on an earlier day; trade today's candle of that slot (open -> close)."""
    out = {}; n = len(A["px"])
    for m in RES:
        O, H, L, C = candles(A, m); r = C - O; sg = np.sign(r)
        for name, lag in (("yday", lag_index(A["d"], 1)), ("lastwk", lag_index(A["d"], 7))):
            if src is not None: lag = np.where(lag >= 0, src, -1)
            P = np.where(lag[:, None] >= 0, sg[np.maximum(lag, 0)], 0)
            V = bps(A, P * r); V[P == 0] = np.nan
            for k in range(r.shape[1]): out[("F1", m, k, name, "candle")] = V[:, k]
        i1 = lag_index(A["d"], 1); P5 = np.zeros_like(r); ok = np.ones(n, bool); cur = np.arange(n)
        for _ in range(5):
            cur = np.where(cur >= 0, i1[np.maximum(cur, 0)], -1); ok &= cur >= 0
            P5 += np.where((cur >= 0)[:, None], r[np.maximum(cur, 0)] if src is None else r[src], 0)
        P = np.sign(P5) * ok[:, None]; V = bps(A, P * r); V[P == 0] = np.nan
        for k in range(r.shape[1]): out[("F1", m, k, "5d", "candle")] = V[:, k]
    return out


def f2_shape(A, src=None):
    out = {}
    for m in RES[:3]:
        O, H, L, C = candles(A, m); k = C.shape[1]
        end = np.tile(np.arange(k) * m + m - 1, (len(A["px"]), 1))
        sig = {"dir": np.sign(C - O), "clv": np.sign(2 * C - H - L),
               "wick": np.sign((np.minimum(O, C) - L) - (H - np.maximum(O, C)))}
        for name, P in sig.items():
            if src is not None: P = P[src]
            for h in HZ:
                x = exit_at(A, end, h); V = bps(A, P * (x - C)); V[P == 0] = np.nan
                for q in range(k): out[("F2", m, q, name, h)] = V[:, q]
    return out


def first_touch(A, lev, a, b):
    """first minute j in [a, b) where the bar touches lev coming from outside -> (j or -1, d: +1 from above)."""
    a = max(a, 1); h, l = A["h"][:, a:b], A["l"][:, a:b]; ph, pl = A["h"][:, a - 1:b - 1], A["l"][:, a - 1:b - 1]
    L = lev[:, None]; above, below = pl > L, ph < L
    t = (h >= L) & (l <= L) & (above | below)
    has = t.any(1); j = t.argmax(1)
    d = np.where(above[np.arange(len(j)), j], 1, -1)
    return np.where(has, a + j, -1), d


def f3_levels(A, shift_rng=None, magnet=None):
    out = {}; m = 30; O, H, L, C = candles(A, m); n = len(A["px"])
    for name, lag in (("yday", lag_index(A["d"], 1)), ("lastwk", lag_index(A["d"], 7))):
        ok = lag >= 0; li = np.maximum(lag, 0); adj = (A["G"] - A["G"][li])[:, None]
        for side, X in (("high", H), ("low", L)):
            lev = X[li] + adj
            if shift_rng is not None:
                rg = np.maximum((H - L)[li], 2.0); lev = lev + shift_rng.choice([-1, 1], lev.shape) * shift_rng.uniform(0.5, 1.5, lev.shape) * rg
            for k in range(C.shape[1]):
                lv = np.where(ok, lev[:, k], np.nan)
                j, d = first_touch(A, np.nan_to_num(lv, nan=-1e9), k * m, (k + 1) * m)
                hit = (j >= 0) & ok
                if magnet is not None: magnet.append((name, side, k, int(hit.sum()), int(ok.sum())))
                jj = np.maximum(j, 0)[:, None]; c0 = np.take_along_axis(A["c"], jj, 1)[:, 0]
                for h in HZ:
                    x = exit_at(A, jj, h)[:, 0]; V = bps(A, (d * (x - c0))[:, None])[:, 0]; V[~hit] = np.nan
                    out[("F3", m, k, f"{name}-{side}", h)] = V
    return out


def f4_break(A, src=None):
    out = {}
    for m in (15, 30, 60):
        O, H, L, C = candles(A, m); k = C.shape[1]
        for q in range(k):
            a, b = (q + 1) * m, LAST_ENTRY
            if a >= b: continue
            hi, lo = H[:, q], L[:, q]
            if src is not None: hi, lo = hi[src] - A["c"][src, a - 1] + A["c"][:, a - 1], lo[src] - A["c"][src, a - 1] + A["c"][:, a - 1]
            up = A["h"][:, a:b] > hi[:, None]; dn = A["l"][:, a:b] < lo[:, None]
            ju = np.where(up.any(1), up.argmax(1), 10 ** 6); jd = np.where(dn.any(1), dn.argmax(1), 10 ** 6)
            j = np.minimum(ju, jd); has = (j < 10 ** 6) & (ju != jd); d = np.where(ju < jd, 1, -1)   # +1 = broke the high; both in one bar = no direction
            jj = (a + np.minimum(j, b - a - 1))[:, None]; c0 = np.take_along_axis(A["c"], jj, 1)[:, 0]
            for h in HZ:
                x = exit_at(A, jj, h)[:, 0]; V = bps(A, (d * (x - c0))[:, None])[:, 0]; V[~has] = np.nan
                out[("F4", m, q, "break", h)] = V                                       # + = follow the break
    return out


# ---------------------------------------------------------------- judging
def st(V, mask):
    X = V[mask]; n = np.isfinite(X).sum(0); mu = np.nanmean(X, 0); sd = np.nanstd(X, 0, ddof=1)
    return n, mu, mu / sd * np.sqrt(n)


def judge(A, cells):
    keys = list(cells); R = np.column_stack([cells[k] for k in keys]); yr = A["yr"]
    a, b = (yr >= 2012) & (yr <= 2019), yr >= 2020
    _, _, tr = st(R, a); s = np.sign(np.nan_to_num(tr))
    N = s * R - A["cost"][:, None]
    nA, mA, tA = st(N, a); nB, mB, tB = st(N, b); _, gB, tgB = st(s * R, b)
    df = pd.DataFrame({"n": nA, "is_bps": mA, "is_t": tA, "raw_t": tr, "n_oos": nB, "oos_bps": mB, "oos_t": tB,
                       "raw_oos_t": tgB}, index=pd.MultiIndex.from_tuples(keys, names=["fam", "m", "slot", "sig", "h"]))
    df["dir"] = np.where(s > 0, "follow", "fade")
    df["sel"] = (df.raw_t.abs() >= TMIN) & (df.n >= NMIN) & (df.is_bps > 0)
    df["keep"] = df.sel & (df.oos_bps > 0)
    df["strong"] = df.keep & (df.oos_t >= 2)
    df["g_sel"] = (df.raw_t.abs() >= TMIN) & (df.n >= NMIN)                       # cost-free: any relationship?
    df["g_keep"] = df.g_sel & (df.raw_oos_t >= 2)
    return df


def counts(df):
    return int(df.sel.sum()), int(df.keep.sum()), int(df.strong.sum()), int(df.g_sel.sum()), int(df.g_keep.sum())


def hm(m, slot):
    t = 18 * 60 + m * slot
    return f"{t // 60 % 24:02d}:{t % 60:02d}"


FAMS = {"F1": f1_memory, "F2": f2_shape, "F3": f3_levels, "F4": f4_break}


def run_family(A, name, null_seed=None):
    f = FAMS[name]
    if null_seed is None: return judge(A, f(A))
    rng = np.random.default_rng(null_seed)
    if name == "F3": return judge(A, f(A, shift_rng=rng))
    return judge(A, f(A, src=rng.permutation(len(A["px"]))))


if __name__ == "__main__":
    import sys, tb_pda as TB
    from dfr_zones import load
    S = load(); TB.prep(S)
    S = [s for s in S if s["d"].year >= 2012]; A = arrays(S)
    print(f"{len(S)} sessions 2012-2026. Values in bps of price, cost 1 pt.\n")
    allreal = []
    print(" family | cells | REAL chosen / kept / STRONG | cost-free: |t|>=3 / held t>=2 | NULL x3 (same order)")
    for name in FAMS:
        R = run_family(A, name); allreal.append(R)
        nl = [counts(run_family(A, name, 70 + q)) for q in range(NNULL)]
        c = counts(R)
        print(f"  {name}    | {len(R):5d} | {c[0]:5d} / {c[1]:4d} / {c[2]:4d}        | {c[3]:5d} / {c[4]:4d}"
              f"                | " + "  ".join(f"{x[0]}/{x[1]}/{x[2]} cf {x[3]}/{x[4]}" for x in nl), flush=True)
    mg = []; f3_levels(A, magnet=mg); M = pd.DataFrame(mg, columns=["lag", "side", "slot", "hit", "days"])
    mn = []; f3_levels(A, shift_rng=np.random.default_rng(9), magnet=mn); Mn = pd.DataFrame(mn, columns=M.columns)
    print(f"\nMAGNET (F3): yesterday's / last week's same-time high & low touched in the same 30 min: "
          f"{100 * M.hit.sum() / M.days.sum():.2f}% of chances  vs placebo levels {100 * Mn.hit.sum() / Mn.days.sum():.2f}%")
    D = pd.concat(allreal); K = D[D.keep].sort_values("oos_t", ascending=False)
    print(f"\nKEPT cells (chosen 2012-19, positive after cost 2020-26), best 40 by 2020-26 t:")
    print(" fam  size  time   signal        exit | 2012-19 n  bps/trade   t  | 2020-26 n  bps/trade   t  | dir")
    for (fam, m, slot, sig, h), r in K.head(40).iterrows():
        ex = "15:45" if h == 0 else f"{h}m" if fam != "F1" else "candle"
        print(f" {fam}  {m:3d}m  {hm(m, slot)}  {sig:12} {ex:>6} | {int(r.n):6d} {r.is_bps:+8.2f} {r.is_t:5.2f} | {int(r.n_oos):6d} "
              f"{r.oos_bps:+8.2f} {r.oos_t:5.2f} | {r.dir}{'  STRONG' if r.strong else ''}")
    if "--csv" in sys.argv: D.to_csv("time_lab_cells.csv"); print("\nall cells -> time_lab_cells.csv")
