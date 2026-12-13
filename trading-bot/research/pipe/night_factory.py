"""NIGHT FACTORY - millions of strategy variants in one night, judged the honest way.
A strategy = TRIGGER (when) x MODE (CONT = with it / REV = against it) x up to 4 CONFIRMATIONS (out of 40) x EXIT (6).
19 triggers x 2 modes x 102,091 confirmation sets x 6 exits = ~23 million variants per market.
TRIGGERS (first occurrence of each per day, 09:45-15:30 NY): AVP pierce, STDV 0.5 / 1 / 2 SD touch (open +/- k x open x IV x
  sqrt(1/252), IV = VXN), OTE (0.62-0.79 retrace of the day's leg), FVG retest, yesterday's fib 0.618, VWAP cross, RSI(14) < 25
  / > 75, opening-range break, yesterday's high / low, new day high / low after 11:00, 3-6-9 times (open + 36 / 63 / 99 min),
  3-6-9 level (open +/- 99 pts), EMA 20/50 cross, yesterday's value-area edge, yesterday's POC.
CONFIRMATIONS: with the trade - VWAP side, EMA trend, RSI side, yesterday's POC side, gap, yesterday's candle, overnight
  move, move since the open, last 15 min, upper / lower half of the day, VWAP slope | regime - day range big / small, VXN high
  / low, overnight range wide / narrow, open inside yesterday's value area, big gap, trend day, inside day, RSI extreme,
  outside Bollinger, volume burst | time - before 10:30, 10:30-12, 12-14, after 14 | calendar - Monday, Friday, month-end,
  opex week, date root 3-6-9, minute root 3-6-9, moon new / full | near - an STDV level, fib 0.618, inside an FVG, an AVP zone,
  a round 100. (The "dumb", Tesla, complex-confluence and STDV + AVP + OTE ideas are all in this one grammar.)
EXITS (x the 20-day ADR): stop 0.10 / target 0.20, 0.10 / 0.30 (1:3), 0.20 / 0.10 (high win), 30 min, 60 min, to 15:55 (stop 0.25).
HONESTY - the same factory runs on PLACEBO outcomes (each event's side replaced by a coin flip, fixed across all variants),
so luck is measured, not guessed. Stages: A choose 2018-21: >= 40 trades, t >= 3 | B confirm 2022-24: >= 20 trades, t >= 2 |
C double costs still > 0 in both | D the same variant on ES: t > 1 in both periods. 2025-26 is a HOLDOUT that no stage
sees: night_book.py judges the survivors' book there (first version filtered on 2023-26 and then "judged" a book on the
same years - on random data that book showed Sharpe 3: selection, not edge).
The result is the COUNT at each stage, real vs placebo; survivors are listed in words with their prop numbers.
    python pipe\\night_factory.py                    4 confirmations: ~23 million variants (~15-40 min)
    set NF_KMAX=5 & python pipe\\night_factory.py   5 confirmations: ~170 million variants (a few hours - the night run)
    -> pipe\\out\\night_factory.md (+ night_survivors.csv)
"""
import os, sys, itertools, time, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK, DATA
from ml_lab import value_area
from prop import simulate, meets_bar, meets_bar_no_time
T0, T1, X, A0, A1 = hm("09:30"), hm("16:00"), hm("15:55"), hm("09:45"), hm("15:30")
TRIG = ["AVP_PIERCE", "STDV_0.5", "STDV_1", "STDV_2", "OTE", "FVG_RETEST", "FIB618_Y", "VWAP_CROSS", "RSI_EXT", "ORB_BREAK",
        "PDHL", "NEWHL_11", "T369_36", "T369_63", "T369_99", "L369_99", "EMA_CROSS", "VA_EDGE", "POC_Y"]
CONF = ["vwap_side", "ema_trend", "rsi_side", "poc_side", "gap_side", "yday_side", "on_side", "open_side", "m15_side", "half_side",
        "vwap_slope", "rng_big", "rng_small", "vxn_hi", "vxn_lo", "on_wide", "on_narrow", "open_in_va", "gap_big", "trend_day",
        "inside_day", "rsi_extreme", "bb_out", "vol_burst", "t_early", "t_mid", "t_lunch", "t_late", "monday", "friday",
        "month_end", "opex_week", "date369", "minute369", "moon", "near_stdv", "near_fib", "in_fvg", "near_avp", "near_round"]
EXITS = [("sl", .10, .20), ("sl", .10, .30), ("sl", .20, .10), ("time", 30), ("time", 60), ("sl", .25, 99.0)]
EXN = ["0.10/0.20", "0.10/0.30", "0.20/0.10", "30min", "60min", "to 15:55"]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
def droot(n): n = abs(int(n)); return 0 if n == 0 else 1 + (n - 1) % 9


def vxn_series():
    try:
        V = pd.read_csv(os.path.join(DATA, "vxn.csv")); V.index = pd.to_datetime(V["DATE"], format="%m/%d/%Y"); return V["CLOSE"].astype(float).sort_index()
    except Exception: return None


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n).mean().values; dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n).mean().values
    return 100 - 100 / (1 + up / np.maximum(dn, 1e-12))


def ema(c, n): return pd.Series(c).ewm(span=n).mean().values


def build(mk):
    """-> events DataFrame (day, minute, trigger, cont side, year) + outcomes O[event, side(0 cont / 1 rev), exit] in $ +
    confirmation bits B[event, side, conf] + per-day index."""
    m_ = MK[mk]; S = load(mk, since="2017-10-01"); V = vxn_series(); cost = m_["slip"] + m_["comm"] / m_["pv"]
    ev, O, B, rngs = [], [], [], []
    for i in range(2, len(S)):
        s, y = S[i], S[i - 1]
        if s["d"].year < 2018: rngs.append(y["h"][T0:T1].max() - y["l"][T0:T1].min()); continue
        rngs.append(y["h"][T0:T1].max() - y["l"][T0:T1].min()); adr = float(np.mean(rngs[-20:]))
        o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"].astype(float)
        if adr <= 0 or np.ptp(c[T0:T1]) == 0: continue
        o930, o18 = o[T0], o[0]; yH, yL, yC, yO = y["h"][T0:T1].max(), y["l"][T0:T1].min(), y["c"][T1 - 1], y["o"][T0]
        VAL, VAH, POC = value_area(y, T0, T1); onh, onl = h[:T0].max(), l[:T0].min()
        iv = float(V[V.index < s["d"]].iloc[-1]) if V is not None and (V.index < s["d"]).any() else 23.0
        ivr = float((V[V.index < s["d"]].iloc[-252:] < iv).mean()) if V is not None and (V.index < s["d"]).sum() > 252 else 0.5
        em = o930 * iv / 100 * np.sqrt(1 / 252)
        tp = (h + l + c) / 3; vv = np.maximum(v, 1e-9); cv = np.cumsum((tp * vv)[T0:]); cw = np.cumsum(vv[T0:])
        vw = np.full(1380, np.nan); vw[T0:] = cv / cw
        r_ = rsi(c); e20, e50 = ema(c, 20), ema(c, 50); mid20 = pd.Series(c).rolling(20).mean().values; sd20 = pd.Series(c).rolling(20).std().values
        dh = np.maximum.accumulate(h[T0:]); dl = np.minimum.accumulate(l[T0:]); vnorm = np.median(v[T0:T1]) + 1e-9
        fib = yH - 0.618 * (yH - yL); orh, orl = h[T0:T0 + 15].max(), l[T0:T0 + 15].min()
        z = s.get("avp", {}); zones = list(z.values()) if z else []
        # latest FVG at each minute (1-minute candles, from 09:30)
        fv_lo, fv_hi, fv_dir = np.full(1380, np.nan), np.full(1380, np.nan), np.zeros(1380)
        cur = (np.nan, np.nan, 0)
        for m in range(T0 + 2, X):
            if l[m] > h[m - 2]: cur = (h[m - 2], l[m], 1)
            elif h[m] < l[m - 2]: cur = (h[m], l[m - 2], -1)
            fv_lo[m], fv_hi[m], fv_dir[m] = cur
        trig = {}
        def first(name, m, side):
            if name not in trig and A0 <= m <= A1 and side != 0: trig[name] = (m, int(side))
        for m in range(A0, A1 + 1):
            p, pp = c[m], c[m - 1]
            for nm, k in (("STDV_0.5", .5), ("STDV_1", 1), ("STDV_2", 2)):
                if h[m] >= o930 + k * em: first(nm, m, 1)
                if l[m] <= o930 - k * em: first(nm, m, -1)
            rg = dh[m - T0] - dl[m - T0]
            if m >= hm("10:00") and rg >= 0.3 * adr:
                up = np.argmax(h[T0:m + 1]) > np.argmin(l[T0:m + 1]); hi, lo = dh[m - T0], dl[m - T0]
                if up and hi - 0.79 * rg <= p <= hi - 0.62 * rg: first("OTE", m, 1)
                if (not up) and lo + 0.62 * rg <= p <= lo + 0.79 * rg: first("OTE", m, -1)
            if not np.isnan(fv_lo[m - 1]) and fv_lo[m - 1] <= p <= fv_hi[m - 1]: first("FVG_RETEST", m, fv_dir[m - 1])
            if l[m] <= fib <= h[m]: first("FIB618_Y", m, 1 if pp < fib else -1)
            if m >= hm("10:00") and (pp - vw[m - 1]) * (p - vw[m]) < 0: first("VWAP_CROSS", m, 1 if p > vw[m] else -1)
            if r_[m] < 25: first("RSI_EXT", m, -1)
            if r_[m] > 75: first("RSI_EXT", m, 1)
            if p > orh: first("ORB_BREAK", m, 1)
            if p < orl: first("ORB_BREAK", m, -1)
            if h[m] >= yH: first("PDHL", m, 1)
            if l[m] <= yL: first("PDHL", m, -1)
            if m >= hm("11:00"):
                if h[m] > dh[m - T0 - 1]: first("NEWHL_11", m, 1)
                if l[m] < dl[m - T0 - 1]: first("NEWHL_11", m, -1)
            for nm, mm in (("T369_36", 36), ("T369_63", 63), ("T369_99", 99)):
                if m == T0 + mm: first(nm, m, np.sign(p - o930))
            if h[m] >= o930 + 99 * s["k"]: first("L369_99", m, 1)
            if l[m] <= o930 - 99 * s["k"]: first("L369_99", m, -1)
            if m >= hm("10:00") and (e20[m - 1] - e50[m - 1]) * (e20[m] - e50[m]) < 0: first("EMA_CROSS", m, 1 if e20[m] > e50[m] else -1)
            if h[m] >= VAH and pp < VAH: first("VA_EDGE", m, 1)
            if l[m] <= VAL and pp > VAL: first("VA_EDGE", m, -1)
            if l[m] <= POC <= h[m]: first("POC_Y", m, 1 if pp < POC else -1)
            for lo_, hi_ in zones:
                if "AVP_PIERCE" in trig: break
                if pp < lo_ and h[m] >= lo_:
                    for k2 in range(m, min(m + 30, X)):
                        if h[k2] > hi_: first("AVP_PIERCE", k2, 1); break
                elif pp > hi_ and l[m] <= hi_:
                    for k2 in range(m, min(m + 30, X)):
                        if l[k2] < lo_: first("AVP_PIERCE", k2, -1); break
        if not trig: continue
        d = s["d"]; fri3 = pd.Timestamp(d.year, d.month, 15) + pd.offsets.Week(weekday=4)
        moonp = ((d - pd.Timestamp("2000-01-06")).days % 29.530588) / 29.530588
        for name, (m, sc) in trig.items():
            p = c[m]; row_o = np.zeros((2, 6)); row_b = np.zeros((2, len(CONF)), bool)
            for si, sd in ((0, sc), (1, -sc)):
                for ei, ex in enumerate(EXITS):
                    if ex[0] == "time": end = min(m + ex[1], X); x = (c[end] - p) * sd
                    else:
                        sl, tg = ex[1] * adr, ex[2] * adr; hh, ll = h[m + 1:X + 1], l[m + 1:X + 1]
                        adv = (p - ll) if sd == 1 else (hh - p); fav = (hh - p) if sd == 1 else (p - ll)
                        a1 = np.argmax(adv >= sl) if (adv >= sl).any() else 10 ** 9; a2 = np.argmax(fav >= tg) if (fav >= tg).any() else 10 ** 9
                        x = -sl if a1 <= a2 and a1 < 10 ** 9 else tg if a2 < 10 ** 9 else (c[X] - p) * sd
                    row_o[si, ei] = (x - cost) * m_["pv"]
                al = lambda q: q * sd > 0
                b = [al(p - vw[m]), al(e20[m] - e50[m]), al(r_[m] - 50), al(p - POC), al(o930 - yC), al(yC - yO), al(o930 - o18), al(p - o930),
                     al(p - c[m - 15]), al(p - (dh[m - T0] + dl[m - T0]) / 2), al(vw[m] - vw[max(m - 30, T0)]),
                     (dh[m - T0] - dl[m - T0]) > 0.6 * adr, (dh[m - T0] - dl[m - T0]) < 0.3 * adr, ivr > 0.67, ivr < 0.33,
                     (onh - onl) > 0.5 * adr, (onh - onl) < 0.25 * adr, VAL <= o930 <= VAH, abs(o930 - yC) > 0.3 * adr, abs(p - o930) > 0.5 * adr,
                     dh[m - T0] < yH and dl[m - T0] > yL, r_[m] < 30 or r_[m] > 70, abs(p - mid20[m]) > 2 * sd20[m] if sd20[m] > 0 else False,
                     v[m - 4:m + 1].mean() > 2 * vnorm, m < hm("10:30"), hm("10:30") <= m < hm("12:00"), hm("12:00") <= m < hm("14:00"), m >= hm("14:00"),
                     d.weekday() == 0, d.weekday() == 4, d.day >= 25, abs((d - fri3).days) <= 4, droot(sum(int(ch) for ch in f"{d.day}{d.month}{d.year}")) in (3, 6, 9),
                     droot((m + 18 * 60) % 60) in (3, 6, 9), moonp < 0.07 or moonp > 0.93 or 0.43 < moonp < 0.57,
                     min(abs(p - (o930 + kk * em)) for kk in (-2, -1, -.5, .5, 1, 2)) < 0.1 * em, abs(p - fib) < 0.05 * adr,
                     (not np.isnan(fv_lo[m])) and fv_lo[m] <= p <= fv_hi[m], any(lo_ - 0.05 * adr <= p <= hi_ + 0.05 * adr for lo_, hi_ in zones),
                     abs(p - round(p / 100) * 100) < 0.03 * adr]
                row_b[si] = np.array(b, bool)
            ev.append((d, m, TRIG.index(name), sc, d.year)); O.append(row_o); B.append(row_b)
        if i % 300 == 0: print(f"  {mk} {d.date()}: {len(ev):,} events", flush=True)
    E = pd.DataFrame(ev, columns=["d", "m", "trig", "side", "year"]); return E, np.array(O, np.float32), np.array(B, bool), cost * m_["pv"]


def combos(nc, kmax=4):
    out = [()]
    for k in range(1, kmax + 1): out += list(itertools.combinations(range(nc), k))
    return out


def blocks(E, O, Bt, cset, rng):
    """yields ((trigger, mode), block) one at a time - [n_combos, 4 x 13]: real choose / judge, placebo choose / judge."""
    ch = (E.year <= 2021).values; ju = ((E.year >= 2022) & (E.year <= 2024)).values     # 2025-26 = HOLDOUT, never used here
    flip = rng.random(len(E)) < 0.5                                         # the placebo coin, fixed for every variant
    for t in range(len(TRIG)):
        idx = np.flatnonzero(E.trig.values == t)
        if len(idx) < 50: continue
        for mode in (0, 1):
            o = O[idx, mode, :]; op = np.where(flip[idx, None], O[idx, 1 - mode, :], o); b = Bt[idx, mode, :]
            cols = []
            for arr in (o, op):
                for per in (ch[idx], ju[idx]):
                    w = per[:, None].astype(np.float32); cols += [arr * w, (arr ** 2) * w, w]
            Y = np.concatenate(cols, 1)
            out = np.zeros((len(cset), Y.shape[1]), np.float32)
            for a in range(0, len(cset), 20000):
                M = np.ones((min(20000, len(cset) - a), len(idx)), np.float32)
                for j, cs in enumerate(cset[a:a + 20000]):
                    if cs: M[j] = np.logical_and.reduce(b[:, list(cs)], axis=1)
                out[a:a + len(M)] = M @ Y
            yield (t, mode), out


def one(E, O, Bt, t, mode, cs, e):
    """stats of a single variant on another market's events: (t choose, t judge)"""
    idx = np.flatnonzero(E.trig.values == t)
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, mode][:, list(cs)], axis=1)]
    x = O[idx, mode, e]; yr = E.year.values[idx]; out = []
    for sel in (yr <= 2021, (yr >= 2022) & (yr <= 2024)):
        v = x[sel]; out.append(float(v.mean() / v.std(ddof=1) * np.sqrt(len(v))) if len(v) > 9 and v.std() > 0 else np.nan)
    return tuple(out)


def stats(blk, k):
    """block k = 0 real choose, 1 real judge, 2 placebo choose, 3 placebo judge -> n, mean, t  [combos x 6]"""
    s1, s2, n = blk[:, 13 * k:13 * k + 6], blk[:, 13 * k + 6:13 * k + 12], blk[:, 13 * k + 12:13 * k + 13]
    mu = s1 / np.maximum(n, 1); var = np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-9) * n / np.maximum(n - 1, 1)
    return n.repeat(6, 1), mu, mu / np.sqrt(var) * np.sqrt(n)


def describe(t, mode, cs, e):
    return f"{TRIG[t]} {'CONT' if mode == 0 else 'REV'}" + (" + " + " + ".join(CONF[c] for c in cs) if cs else "") + f" | exit {EXN[e]}"


def main():
    t0 = time.time(); cset = combos(len(CONF), int(os.environ.get("NF_KMAX", 4))); rng = np.random.default_rng(369)
    say(f"NIGHT FACTORY | {len(TRIG)} triggers x 2 modes x {len(cset):,} confirmation sets x 6 exits = {len(TRIG) * 2 * len(cset) * 6:,} variants per market")
    E, O, Bt, xc = build("NQ"); say(f"NQ: {len(E):,} events ({E.d.min().date()} -> {E.d.max().date()}), built in {(time.time() - t0) / 60:.0f} min")
    counts = {"real": np.zeros(5, int), "placebo": np.zeros(5, int)}; surv = []
    for nb, ((t, mode), blk) in enumerate(blocks(E, O, Bt, cset, rng)):
        for kind, (kc, kj) in (("real", (0, 1)), ("placebo", (2, 3))):
            nc, mc, tc = stats(blk, kc); nj, mj, tj = stats(blk, kj)
            ta, tb = (1.0, 0.0) if os.environ.get("NF_LOOSE") else (3.0, 2.0)          # NF_LOOSE: code-path test only
            A = (nc >= 40) & (tc >= ta); Bm = A & (nj >= 20) & (tj >= tb); C = Bm & (mc > (0 if os.environ.get("NF_LOOSE") else xc)) & (mj > (0 if os.environ.get("NF_LOOSE") else xc))
            counts[kind][:3] += [A.sum(), Bm.sum(), C.sum()]
            if kind == "real":
                for j, e in zip(*np.nonzero(C)):
                    surv.append(dict(rule=describe(t, mode, cset[j], e), t=t, mode=mode, j=int(j), e=int(e), n_c=int(nc[j, e]), t_c=float(tc[j, e]), mean_c=float(mc[j, e]),
                                     n_j=int(nj[j, e]), t_j=float(tj[j, e]), mean_j=float(mj[j, e])))
        del blk
        print(f"  block {nb + 1}/{2 * len(TRIG)} ({TRIG[t]} {'CONT' if mode == 0 else 'REV'}) done, {(time.time() - t0) / 60:.0f} min | real A/B/C {counts['real'][:3]} | placebo {counts['placebo'][:3]}", flush=True)
    if surv:
        Ee, Oe, Be, _ = build("ES"); say(f"ES: {len(Ee):,} events, the {len(surv):,} NQ survivors checked on it")
        for r in surv:
            r["es_t_c"], r["es_t_j"] = one(Ee, Oe, Be, r["t"], r["mode"], cset[r["j"]], r["e"]); r["es_ok"] = bool(r["es_t_c"] > 1 and r["es_t_j"] > 1)
    D = pd.DataFrame(surv); counts["real"][3] = int(D.es_ok.sum()) if len(D) else 0
    say("\n## HOW MANY GOT THROUGH (NQ), real vs placebo (the same factory with coin-flip sides)")
    say(f"   A choose 2018-21, t >= 3        : real {counts['real'][0]:>9,} | placebo {counts['placebo'][0]:>9,}")
    say(f"   B + confirm 2022-24, t >= 2      : real {counts['real'][1]:>9,} | placebo {counts['placebo'][1]:>9,}")
    say(f"   C + double costs > 0 in both     : real {counts['real'][2]:>9,} | placebo {counts['placebo'][2]:>9,}")
    say(f"   D + the same rule on ES, t > 1 x2: real {counts['real'][3]:>9,}")
    say("   Only an excess of real over placebo means anything; equal counts = luck.")
    if len(D):
        D = D.sort_values(["es_ok", "t_j"], ascending=False); D.to_csv(os.path.join(H, "out", "night_survivors.csv"), index=False)
        say("\n## SURVIVORS (top 30: ES-confirmed first, then by judge t) - $ per micro per trade")
        Dd = D.drop_duplicates("rule").head(30)
        for r in Dd.itertuples():
            say(f"   {r.rule[:110]:110s} | choose n {r.n_c} t {r.t_c:+.1f} ${r.mean_c:+.1f} | judge n {r.n_j} t {r.t_j:+.1f} ${r.mean_j:+.1f} | ES t {r.es_t_c:+.1f}/{r.es_t_j:+.1f}{'  <- ES OK' if r.es_ok else ''}")
        say("\n## LUCIDFLEX 50K (Chrysos way) for the top 10 survivors, on the Chrysos year (2025-12-12 on = inside the holdout)")
        days = pd.DatetimeIndex(sorted(E.d.unique())); cy = days[days >= pd.Timestamp("2025-12-12")]
        for r in Dd.head(10).itertuples():
            cs = list(cset[r.j]); idx = np.flatnonzero(E.trig.values == r.t)
            if cs: idx = idx[np.logical_and.reduce(Bt[idx, r.mode][:, cs], axis=1)]
            u = pd.Series(O[idx, r.mode, r.e], index=E.d.values[idx]).groupby(level=0).sum().reindex(cy, fill_value=0.0).values
            best = None
            for z in (2, 4, 6, 8, 10, 15, 20):
                mm = simulate(u, z, R=500, seed=1)
                if best is None or (meets_bar(mm), meets_bar_no_time(mm), mm["pass_rate"]) > (meets_bar(best[1]), meets_bar_no_time(best[1]), best[1]["pass_rate"]): best = (z, mm)
            z, mm = best
            say(f"   {r.rule[:90]:90s} | {z} micros: pass {mm['pass_rate']:.0%} in {mm['median_days'] or 0:.0f} d, funded lost {mm['funded_lost']:.0%}, paid ${mm['avg_paid']:,.0f}"
                + ("  <- THE BAR" if meets_bar(mm) else "  <- bar without days" if meets_bar_no_time(mm) else ""))
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "night_factory.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
