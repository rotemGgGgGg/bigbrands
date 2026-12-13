"""NIGHT MEGA - the night factory, x30. Billions of variants a market, three markets, the whole 24 hours.
A strategy = TRIGGER x MODE (CONT / REV) x up to K confirmations out of 64 x EXIT (10).
TRIGGERS (40, the first of each per day): NY - AVP pierce, AVP blue-zone touch, STDV 0.5/1/2, OTE, FVG retest, fib 0.618,
  VWAP cross, VWAP +/-1 sigma, VWAP +/-2 sigma, RSI 25/75, opening-range break, initial-balance (first hour) break, 09:30
  first-5-min drive, 10:00 reversal of the first half hour, yesterday's high/low, yesterday's close (gap fill), overnight
  high/low, overnight mid, new day high/low after 11:00, lunch break of the morning range, 15:00 last-hour drive, round 100,
  EMA 20/50 cross, value-area edge, POC, last week's high/low, inside-day break, NR7 break, 3-6-9 times (36/63/99), 3-6-9
  level (99) | LONDON - Asia-range break 02:00-05:00, London 03:00 drive | ASIA - 18:00-20:00 range break 20:00-23:00,
  Asia 19:00 drive.
CONFIRMATIONS (64): the 40 of night_factory + Tuesday / Wednesday / Thursday, yesterday's range big / small, 5-day trend with
  the trade, price vs the 20-day average with the trade, overnight inside yesterday, VXN rising / falling, near VWAP +/-1
  sigma, near overnight high/low, near yesterday's close, gap already filled, opening-range mid with the trade, first event
  of the day, the SISTER MARKET's move since the open with the trade / against it (NQ <-> ES, gold <-> NQ), its RSI side,
  its VWAP side, the sister's range doubled since 09:45, 3-6-9 hour, golden hour 10:00-11:00.
NO LOOK-AHEAD: before 09:30 there is no 09:30 open, no gap and no finished overnight range - those confirmations use the price
and the overnight range SO FAR (a first version did not: on random data it showed "969x more survivors than chance").
EXITS (10 x the 20-day ADR): 0.05/0.10, 0.10/0.20, 0.10/0.30, 0.15/0.45, 0.20/0.10, 0.30/0.30, 30 / 60 / 120 min, to the close.
PERIODS: choose 2018-21 (t >= 3, >= 40 trades), confirm 2022-24 (t >= 2), double costs, the sister market (t > 1 both),
  HOLDOUT 2025-26 untouched. PLACEBO: the same factory on coin-flip sides counts luck at every stage.
    set NM_KMAX=4   (~0.9 billion variants a market, ~1 hour)      set NM_KMAX=5   (~8 billion a market, the whole night)
    python pipe\\night_mega.py [NQ ES GOLD]        -> pipe\\out\\night_mega.md + night_mega_survivors.csv
"""
import os, sys, itertools, time, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, hm, MK
from ml_lab import value_area
import night_factory as NF
T0, T1, X = hm("09:30"), hm("16:00"), hm("15:55")
TRIG = ["AVP_PIERCE", "AVP_BLUE", "STDV_0.5", "STDV_1", "STDV_2", "OTE", "FVG_RETEST", "FIB618_Y", "VWAP_CROSS", "VWAP_1SD", "VWAP_2SD",
        "RSI_EXT", "ORB_BREAK", "IB_BREAK", "DRIVE_0935", "REV_1000", "PDHL", "PDC_FILL", "ONHL", "ON_MID", "NEWHL_11", "LUNCH_BRK",
        "DRIVE_1500", "ROUND100", "EMA_CROSS", "VA_EDGE", "POC_Y", "PWHL", "INSIDE_BRK", "NR7_BRK", "T369_36", "T369_63", "T369_99", "L369_99",
        "ASIA_BRK_LDN", "LDN_DRIVE", "ASIA_BRK", "ASIA_DRIVE", "VWAP_RECLAIM", "HOD_RETEST"]
CONF = NF.CONF + ["tuesday", "wednesday", "thursday", "yrng_big", "yrng_small", "trend5_side", "ma20_side", "on_inside", "vxn_up", "vxn_down",
                  "near_vw1", "near_onhl", "near_pdc", "gap_filled", "ormid_side", "first_event", "sis_side", "sis_against", "sis_rsi", "sis_vwap",
                  "sis_bigday", "hour369", "golden_hour", "far_from_open"]
EXITS = [("sl", .05, .10), ("sl", .10, .20), ("sl", .10, .30), ("sl", .15, .45), ("sl", .20, .10), ("sl", .30, .30), ("time", 30), ("time", 60), ("time", 120), ("sl", .25, 99.0)]
EXN = ["0.05/0.10", "0.10/0.20", "0.10/0.30", "0.15/0.45", "0.20/0.10", "0.30/0.30", "30min", "60min", "120min", "to close"]
SIS = dict(NQ="ES", ES="NQ", GOLD="NQ")
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)
droot = NF.droot


def sister_map(mk):
    try: S = load(SIS[mk], since="2017-10-01")
    except Exception: return {}
    out = {}
    for s in S:
        c = s["c"]; out[s["d"]] = dict(c=c, o930=s["o"][T0], r=NF.rsi(c), vw=np.r_[np.full(T0, np.nan), np.cumsum(((s["h"] + s["l"] + c) / 3 * np.maximum(s["v"], 1e-9))[T0:]) / np.cumsum(np.maximum(s["v"], 1e-9)[T0:])],
                                   rng=np.maximum.accumulate(s["h"][T0:]) - np.minimum.accumulate(s["l"][T0:]))
    return out


def build(mk):
    m_ = MK[mk]; S = load(mk, since="2017-10-01"); V = NF.vxn_series(); cost = m_["slip"] + m_["comm"] / m_["pv"]; SM = sister_map(mk)
    ev, O, B, rngs, dclose = [], [], [], [], []
    for i in range(6, len(S)):
        s, y = S[i], S[i - 1]
        rngs.append(y["h"][T0:T1].max() - y["l"][T0:T1].min()); dclose.append(y["c"][T1 - 1])
        if s["d"].year < 2018 or len(rngs) < 20: continue
        adr = float(np.mean(rngs[-20:])); o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["v"].astype(float)
        if adr <= 0 or np.ptp(c[T0:T1]) == 0: continue
        o930, o18 = o[T0], o[0]; yH, yL, yC, yO = y["h"][T0:T1].max(), y["l"][T0:T1].min(), y["c"][T1 - 1], y["o"][T0]
        VAL, VAH, POC = value_area(y, T0, T1); onh, onl = h[:T0].max(), l[:T0].min()
        pw = S[i - 5:i]; pwh, pwl = max(z["h"][T0:T1].max() for z in pw), min(z["l"][T0:T1].min() for z in pw)
        nr7 = rngs[-1] <= min(rngs[-7:]); inside_y = yH <= S[i - 2]["h"][T0:T1].max() and yL >= S[i - 2]["l"][T0:T1].min()
        Vb = V[V.index < s["d"]] if V is not None else None
        iv = float(Vb.iloc[-1]) if Vb is not None and len(Vb) else 23.0; ivr = float((Vb.iloc[-252:] < iv).mean()) if Vb is not None and len(Vb) > 252 else 0.5
        ivup = Vb is not None and len(Vb) > 6 and iv > float(Vb.iloc[-6]); em = o930 * iv / 100 * np.sqrt(1 / 252)
        tp = (h + l + c) / 3; vv = np.maximum(v, 1e-9); vw = np.full(1380, np.nan); cw = np.cumsum(vv[T0:]); vw[T0:] = np.cumsum((tp * vv)[T0:]) / cw
        vsd = np.full(1380, np.nan); vsd[T0:] = np.sqrt(np.maximum(np.cumsum(((tp - np.nan_to_num(vw)) ** 2 * vv)[T0:]) / cw, 0))
        r_ = NF.rsi(c); e20, e50 = NF.ema(c, 20), NF.ema(c, 50); mid20 = pd.Series(c).rolling(20).mean().values; sd20 = pd.Series(c).rolling(20).std().values
        dh = np.maximum.accumulate(h[T0:]); dl = np.minimum.accumulate(l[T0:]); vnorm = np.median(v[T0:T1]) + 1e-9
        fib = yH - 0.618 * (yH - yL); orh, orl = h[T0:T0 + 15].max(), l[T0:T0 + 15].min(); ibh, ibl = h[T0:T0 + 60].max(), l[T0:T0 + 60].min()
        ash, asl = h[0:120].max(), l[0:120].min(); aph, apl = h[0:hm("02:00")].max(), l[0:hm("02:00")].min()
        z = s.get("avp", {}); zones = list(z.values()) if z else []; blue = z.get("blue") if z else None
        ma20 = np.mean(dclose[-20:]); tr5 = dclose[-1] - dclose[-6] if len(dclose) > 6 else 0.0
        sis = SM.get(s["d"])
        fv_lo, fv_hi, fv_dir = np.full(1380, np.nan), np.full(1380, np.nan), np.zeros(1380); cur = (np.nan, np.nan, 0)
        for m in range(T0 + 2, X):
            if l[m] > h[m - 2]: cur = (h[m - 2], l[m], 1)
            elif h[m] < l[m - 2]: cur = (h[m], l[m - 2], -1)
            fv_lo[m], fv_hi[m], fv_dir[m] = cur
        trig = {}
        def first(name, m, side):
            if name not in trig and side != 0: trig[name] = (m, int(side))
        for m in range(hm("02:00"), hm("05:00")):                        # London: Asia range break, London drive
            if h[m] > ash: first("ASIA_BRK_LDN", m, 1)
            if l[m] < asl: first("ASIA_BRK_LDN", m, -1)
        first("LDN_DRIVE", hm("03:05"), np.sign(c[hm("03:05")] - o[hm("03:00")]))
        for m in range(120, hm("23:00")):                                # Asia
            if h[m] > ash: first("ASIA_BRK", m, 1)
            if l[m] < asl: first("ASIA_BRK", m, -1)
        first("ASIA_DRIVE", hm("19:05"), np.sign(c[hm("19:05")] - o[hm("19:00")]))
        first("DRIVE_0935", T0 + 5, np.sign(c[T0 + 5] - o930)); first("REV_1000", hm("10:00"), -np.sign(c[hm("10:00")] - o930))
        first("DRIVE_1500", hm("15:05"), np.sign(c[hm("15:05")] - o[hm("15:00")]))
        for m in range(hm("09:45"), hm("15:30") + 1):
            p, pp = c[m], c[m - 1]
            for nm, k in (("STDV_0.5", .5), ("STDV_1", 1), ("STDV_2", 2)):
                if h[m] >= o930 + k * em: first(nm, m, 1)
                if l[m] <= o930 - k * em: first(nm, m, -1)
            rg = dh[m - T0] - dl[m - T0]
            if m >= hm("10:00") and rg >= 0.3 * adr:
                up = np.argmax(h[T0:m + 1]) > np.argmin(l[T0:m + 1]); hi_, lo_ = dh[m - T0], dl[m - T0]
                if up and hi_ - 0.79 * rg <= p <= hi_ - 0.62 * rg: first("OTE", m, 1)
                if (not up) and lo_ + 0.62 * rg <= p <= lo_ + 0.79 * rg: first("OTE", m, -1)
                if up and m - T0 - np.argmax(h[T0:m + 1]) > 10 and abs(p - hi_) <= 0.03 * adr: first("HOD_RETEST", m, 1)
            if not np.isnan(fv_lo[m - 1]) and fv_lo[m - 1] <= p <= fv_hi[m - 1]: first("FVG_RETEST", m, fv_dir[m - 1])
            if l[m] <= fib <= h[m]: first("FIB618_Y", m, 1 if pp < fib else -1)
            if m >= hm("10:00") and (pp - vw[m - 1]) * (p - vw[m]) < 0: first("VWAP_CROSS", m, 1 if p > vw[m] else -1)
            if m >= hm("10:00") and abs(p - vw[m]) >= vsd[m] > 0: first("VWAP_1SD", m, np.sign(p - vw[m]))
            if m >= hm("10:00") and abs(p - vw[m]) >= 2 * vsd[m] > 0: first("VWAP_2SD", m, np.sign(p - vw[m]))
            if m >= hm("11:00") and "VWAP_1SD" in trig and (pp - vw[m - 1]) * (p - vw[m]) < 0: first("VWAP_RECLAIM", m, 1 if p > vw[m] else -1)
            if r_[m] < 25: first("RSI_EXT", m, -1)
            if r_[m] > 75: first("RSI_EXT", m, 1)
            if p > orh: first("ORB_BREAK", m, 1)
            if p < orl: first("ORB_BREAK", m, -1)
            if m >= T0 + 60:
                if p > ibh: first("IB_BREAK", m, 1)
                if p < ibl: first("IB_BREAK", m, -1)
            if h[m] >= yH: first("PDHL", m, 1)
            if l[m] <= yL: first("PDHL", m, -1)
            if l[m] <= yC <= h[m]: first("PDC_FILL", m, 1 if pp < yC else -1)
            if h[m] >= onh: first("ONHL", m, 1)
            if l[m] <= onl: first("ONHL", m, -1)
            if l[m] <= (onh + onl) / 2 <= h[m]: first("ON_MID", m, 1 if pp < (onh + onl) / 2 else -1)
            if h[m] >= pwh: first("PWHL", m, 1)
            if l[m] <= pwl: first("PWHL", m, -1)
            if inside_y and h[m] > yH: first("INSIDE_BRK", m, 1)
            if inside_y and l[m] < yL: first("INSIDE_BRK", m, -1)
            if nr7 and h[m] > yH: first("NR7_BRK", m, 1)
            if nr7 and l[m] < yL: first("NR7_BRK", m, -1)
            if m >= hm("11:00"):
                if h[m] > dh[m - T0 - 1]: first("NEWHL_11", m, 1)
                if l[m] < dl[m - T0 - 1]: first("NEWHL_11", m, -1)
            if hm("12:00") <= m < hm("13:30"):
                mh, ml = h[T0:hm("12:00")].max(), l[T0:hm("12:00")].min()
                if h[m] > mh: first("LUNCH_BRK", m, 1)
                if l[m] < ml: first("LUNCH_BRK", m, -1)
            r100 = round(p / 100) * 100
            if l[m] <= r100 <= h[m]: first("ROUND100", m, 1 if pp < r100 else -1)
            for nm, mm in (("T369_36", 36), ("T369_63", 63), ("T369_99", 99)):
                if m == T0 + mm: first(nm, m, np.sign(p - o930))
            if h[m] >= o930 + 99 * s["k"]: first("L369_99", m, 1)
            if l[m] <= o930 - 99 * s["k"]: first("L369_99", m, -1)
            if m >= hm("10:00") and (e20[m - 1] - e50[m - 1]) * (e20[m] - e50[m]) < 0: first("EMA_CROSS", m, 1 if e20[m] > e50[m] else -1)
            if h[m] >= VAH and pp < VAH: first("VA_EDGE", m, 1)
            if l[m] <= VAL and pp > VAL: first("VA_EDGE", m, -1)
            if l[m] <= POC <= h[m]: first("POC_Y", m, 1 if pp < POC else -1)
            if blue and pp < blue[0] and h[m] >= blue[0]: first("AVP_BLUE", m, 1)
            if blue and pp > blue[1] and l[m] <= blue[1]: first("AVP_BLUE", m, -1)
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
        moonp = ((d - pd.Timestamp("2000-01-06")).days % 29.530588) / 29.530588; firstm = min(mm for mm, _ in trig.values())
        for name, (m, sc) in trig.items():
            # only what is KNOWN at minute m: before 09:30 there is no 09:30 open, no gap and no finished overnight range
            pre = m < T0; O9 = p_ = c[m]
            O9 = o930 if not pre else c[m]; ONH, ONL = (onh, onl) if not pre else (h[:m + 1].max(), l[:m + 1].min())
            p = c[m]; ref = o930 if m >= T0 else o18; row_o = np.zeros((2, len(EXITS))); row_b = np.zeros((2, len(CONF)), bool)
            for si, sd in ((0, sc), (1, -sc)):
                end_day = X if m >= T0 else min(m + 300, 1379)
                for ei, ex in enumerate(EXITS):
                    if ex[0] == "time": end = min(m + ex[1], end_day); x = (c[end] - p) * sd
                    else:
                        sl, tg = ex[1] * adr, ex[2] * adr; hh, ll = h[m + 1:end_day + 1], l[m + 1:end_day + 1]
                        adv = (p - ll) if sd == 1 else (hh - p); fav = (hh - p) if sd == 1 else (p - ll)
                        a1 = np.argmax(adv >= sl) if (adv >= sl).any() else 10 ** 9; a2 = np.argmax(fav >= tg) if (fav >= tg).any() else 10 ** 9
                        x = -sl if a1 <= a2 and a1 < 10 ** 9 else tg if a2 < 10 ** 9 else (c[end_day] - p) * sd
                    row_o[si, ei] = (x - cost) * m_["pv"]
                al = lambda q: bool(q * sd > 0)
                vwm = vw[m] if m >= T0 else p; rng_now = (dh[m - T0] - dl[m - T0]) if m >= T0 else (h[:m + 1].max() - l[:m + 1].min())
                b = [al(p - vwm), al(e20[m] - e50[m]), al(r_[m] - 50), al(p - POC), al(O9 - yC), al(yC - yO), al(O9 - o18), al(p - ref),
                     al(p - c[m - 15]), al(p - (h[:m + 1].max() + l[:m + 1].min()) / 2), al(vwm - (vw[max(m - 30, T0)] if m >= T0 + 30 else vwm)),
                     rng_now > 0.6 * adr, rng_now < 0.3 * adr, ivr > 0.67, ivr < 0.33, (ONH - ONL) > 0.5 * adr, (ONH - ONL) < 0.25 * adr,
                     VAL <= O9 <= VAH, abs(O9 - yC) > 0.3 * adr, abs(p - ref) > 0.5 * adr, h[:m + 1].max() < yH and l[:m + 1].min() > yL,
                     r_[m] < 30 or r_[m] > 70, bool(sd20[m] > 0 and abs(p - mid20[m]) > 2 * sd20[m]), v[m - 4:m + 1].mean() > 2 * vnorm,
                     m < hm("10:30"), hm("10:30") <= m < hm("12:00"), hm("12:00") <= m < hm("14:00"), m >= hm("14:00"),
                     d.weekday() == 0, d.weekday() == 4, d.day >= 25, abs((d - fri3).days) <= 4, droot(sum(int(ch) for ch in f"{d.day}{d.month}{d.year}")) in (3, 6, 9),
                     droot((m + 18 * 60) % 60) in (3, 6, 9), moonp < 0.07 or moonp > 0.93 or 0.43 < moonp < 0.57,
                     (not pre) and min(abs(p - (o930 + kk * em)) for kk in (-2, -1, -.5, .5, 1, 2)) < 0.1 * em, abs(p - fib) < 0.05 * adr,
                     bool((not np.isnan(fv_lo[m])) and fv_lo[m] <= p <= fv_hi[m]), any(lo_ - 0.05 * adr <= p <= hi_ + 0.05 * adr for lo_, hi_ in zones),
                     abs(p - round(p / 100) * 100) < 0.03 * adr,
                     d.weekday() == 1, d.weekday() == 2, d.weekday() == 3, rngs[-1] > 1.3 * adr, rngs[-1] < 0.7 * adr, al(tr5), al(p - ma20),
                     ONH <= yH and ONL >= yL, ivup, not ivup, bool(m >= T0 and vsd[m] > 0 and abs(abs(p - vw[m]) - vsd[m]) < 0.2 * vsd[m]),
                     min(abs(p - ONH), abs(p - ONL)) < 0.05 * adr, abs(p - yC) < 0.05 * adr, bool(m >= T0 and (l[T0:m + 1].min() <= yC <= h[T0:m + 1].max())),
                     (not pre) and al(p - (orh + orl) / 2), m == firstm,
                     bool(sis is not None and m >= T0 and (sis["c"][m] - sis["o930"]) * sd > 0), bool(sis is not None and m >= T0 and (sis["c"][m] - sis["o930"]) * sd < 0),
                     bool(sis is not None and (sis["r"][m] - 50) * sd > 0), bool(sis is not None and m >= T0 and (sis["c"][m] - sis["vw"][m]) * sd > 0),
                     bool(sis is not None and m >= T0 + 15 and sis["rng"][m - T0] > 2.0 * (sis["rng"][15] + 1e-9)),   # sister's range has doubled since 09:45 (known now)
                     droot(((m + 18 * 60) // 60) % 24) in (3, 6, 9), hm("10:00") <= m < hm("11:00"), abs(p - ref) > 1.0 * adr]
                row_b[si] = np.array(b, bool)
            ev.append((d, m, TRIG.index(name), sc, d.year)); O.append(row_o); B.append(row_b)
        if i % 400 == 0: print(f"  {mk} {d.date()}: {len(ev):,} events", flush=True)
    E = pd.DataFrame(ev, columns=["d", "m", "trig", "side", "year"]); return E, np.array(O, np.float32), np.array(B, bool), cost * m_["pv"]


def run_market(mk, cset, rng, t0):
    E, O, Bt, xc = build(mk); say(f"{mk}: {len(E):,} events ({E.d.min().date()} -> {E.d.max().date()}), built in {(time.time() - t0) / 60:.0f} min")
    ch = (E.year <= 2021).values; cf = ((E.year >= 2022) & (E.year <= 2024)).values; flip = rng.random(len(E)) < 0.5
    cnt = {"real": np.zeros(3, np.int64), "placebo": np.zeros(3, np.int64)}; surv = []; ne = len(EXITS)
    for t in range(len(TRIG)):
        idx = np.flatnonzero(E.trig.values == t)
        if len(idx) < 60: continue
        for mode in (0, 1):
            o = O[idx, mode, :]; op = np.where(flip[idx, None], O[idx, 1 - mode, :], o); b = Bt[idx, mode, :]
            cols = []
            for arr in (o, op):
                for per in (ch[idx], cf[idx]):
                    w = per[:, None].astype(np.float32); cols += [arr * w, (arr ** 2) * w, w]
            Y = np.concatenate(cols, 1); K = 2 * ne + 1
            for a in range(0, len(cset), 25000):
                part = cset[a:a + 25000]; M = np.ones((len(part), len(idx)), np.float32)
                for j, cs in enumerate(part):
                    if cs: M[j] = np.logical_and.reduce(b[:, list(cs)], axis=1)
                R = M @ Y
                for kind, k0 in (("real", 0), ("placebo", 2)):
                    st = []
                    for k in (k0, k0 + 1):
                        s1, s2, n = R[:, K * k:K * k + ne], R[:, K * k + ne:K * k + 2 * ne], R[:, K * k + 2 * ne:K * k + 2 * ne + 1]
                        mu = s1 / np.maximum(n, 1); var = np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-9) * n / np.maximum(n - 1, 1)
                        st.append((n.repeat(ne, 1), mu, mu / np.sqrt(var) * np.sqrt(n)))
                    (nc, mc, tc), (nf, mf, tf) = st
                    A = (nc >= 40) & (tc >= 3); Bm = A & (nf >= 20) & (tf >= 2); C = Bm & (mc > xc) & (mf > xc)
                    cnt[kind] += [A.sum(), Bm.sum(), C.sum()]
                    if kind == "real":
                        for j, e in zip(*np.nonzero(C)):
                            surv.append(dict(market=mk, rule=f"{TRIG[t]} {'CONT' if mode == 0 else 'REV'}" + "".join(" + " + CONF[q] for q in part[j]) + f" | exit {EXN[e]}",
                                             t=t, mode=mode, conf=" ".join(map(str, part[j])), e=int(e), n_c=int(nc[j, e]), t_c=float(tc[j, e]), n_f=int(nf[j, e]), t_f=float(tf[j, e]), mean_f=float(mf[j, e])))
            print(f"  {mk} {TRIG[t]} {'CONT' if mode == 0 else 'REV'}: {(time.time() - t0) / 60:.0f} min | real A/B/C {cnt['real']} | placebo {cnt['placebo']}", flush=True)
    return E, O, Bt, cnt, surv


def holdout(E, O, Bt, r):
    idx = np.flatnonzero(E.trig.values == r["t"]); cs = [int(q) for q in str(r["conf"]).split()] if str(r["conf"]) not in ("", "nan") else []
    if cs: idx = idx[np.logical_and.reduce(Bt[idx, r["mode"]][:, cs], axis=1)]
    x = O[idx, r["mode"], r["e"]][E.year.values[idx] >= 2025]
    return len(x), float(x.mean()) if len(x) else 0.0, float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 9 and x.std() > 0 else np.nan


def main():
    mks = [a for a in sys.argv[1:] if a in MK] or ["NQ", "ES", "GOLD"]; t0 = time.time(); rng = np.random.default_rng(369)
    cset = NF.combos(len(CONF), int(os.environ.get("NM_KMAX", 4)))
    say(f"NIGHT MEGA | {len(TRIG)} triggers x 2 modes x {len(cset):,} confirmation sets x {len(EXITS)} exits = {len(TRIG) * 2 * len(cset) * len(EXITS):,} variants per market | {', '.join(mks)}")
    allsurv, data = [], {}
    for mk in mks:
        E, O, Bt, cnt, surv = run_market(mk, cset, rng, t0); data[mk] = (E, O, Bt); allsurv += surv
        say(f"\n## {mk} - how many got through, real vs placebo (coin-flip sides)")
        say(f"   A choose 2018-21, t >= 3     : real {cnt['real'][0]:>12,} | placebo {cnt['placebo'][0]:>12,}")
        say(f"   B + confirm 2022-24, t >= 2   : real {cnt['real'][1]:>12,} | placebo {cnt['placebo'][1]:>12,}  ({cnt['real'][1] / max(1, cnt['placebo'][1]):.1f}x)")
        say(f"   C + double costs > 0          : real {cnt['real'][2]:>12,} | placebo {cnt['placebo'][2]:>12,}")
    D = pd.DataFrame(allsurv)
    if len(D):
        for mk in mks:
            sub = D.market == mk; E, O, Bt = data[mk]
            ho = [holdout(E, O, Bt, r) for r in D[sub].to_dict("records")]
            D.loc[sub, "n_h"] = [h[0] for h in ho]; D.loc[sub, "mean_h"] = [h[1] for h in ho]; D.loc[sub, "t_h"] = [h[2] for h in ho]
        os.makedirs(os.path.join(H, "out"), exist_ok=True); D.to_csv(os.path.join(H, "out", "night_mega_survivors.csv"), index=False)
        say("\n## THE HOLDOUT 2025-26 (no stage saw it) - share of survivors still positive there")
        for mk in mks:
            s = D[D.market == mk]
            if len(s): say(f"   {mk}: {len(s):,} survivors | positive in the holdout {100 * (s.mean_h > 0).mean():.0f}% | t >= 2 there {100 * (s.t_h >= 2).mean():.0f}%  (coin: ~50% / ~2%)")
        say("\n## TOP 25 by holdout t (distinct rules: one per trigger + exit)")
        top = D.sort_values("t_h", ascending=False).drop_duplicates(["market", "t", "mode", "e"]).head(25)
        for r in top.itertuples():
            say(f"   {r.market:4s} {r.rule[:100]:100s} | choose t {r.t_c:+.1f} | confirm t {r.t_f:+.1f} | HOLDOUT n {int(r.n_h)} ${r.mean_h:+.1f} t {r.t_h:+.1f}")
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    open(os.path.join(H, "out", "night_mega.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
