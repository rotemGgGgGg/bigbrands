"""LEVEL ABSORB - Rotem's idea (14 Dec 2026): go long only at a real level (yesterday's value-area low, put wall, gamma
flip ...) when sellers hit hard there and price does NOT go down - they are absorbed ("sellers who got stuck") - with a
small stop under the absorption and a big target, stop moved up as it works. Shorts are the mirror at resistance.
Absorption alone, anywhere, was tested in flow_lab and lost; the new claim is that the LEVEL makes it work.

Levels per day (all known before 09:30):
  VAL / VAH / POC   yesterday's RTH value area (70 %) and point of control, from the 1-second bars
  PDL / PDH         yesterday's RTH low / high
  PML / PMH         today's 08:00-09:30 low / high
  PUTW / CALLW / FLIP   QQQ options, expiries <= 7 days (allo/avp_gex.py, open interest from Databento), x 41.35 -> NQ
                        only on days whose open interest file exists ($EDGE_DATA/opra/QQQ_OI_<month>.npz)
  support (longs): VAL, POC (from above), PDL, PML, PUTW, FLIP (from above) | resistance (shorts): the mirror
Signal (09:35-15:30 New York, first per level per day, one position at a time per variant):
  price inside level +/- 2 % of yesterday's range; over the last W s the selling (buying for shorts) volume >= K x the day's normal and
  net delta <= -0.3 x that, while the low of those W s held within 3 % of the range of the level and the close did not fall more
  than 2 ticks -> ABSORBED. Entry: the first second that trades above the absorption window's high, at the ask.
  Stop: the window's low - 2 ticks (risk 6 ticks to 8 % of the range; the break must come within 10 min). Target T x R. Management: fixed, or stop to
  entry + 1 tick after +1R ("be"). Flat 15:55. $1.24 a round trip per MNQ, spread paid, stop filled 1 tick worse.
  Variants: W 30 / 60 s x K 1.5 / 2.5 x T 3 / 5 x fixed / be = 16, for each level family and for all levels together.
Honesty:
  RANDOM LEVELS  the same machine on levels moved by +/- 20..80 NQ points at random (30 runs): does the level matter?
  NO-ABSORB TWIN the same levels, entry on the first reclaim of the level after trading through it, same stop/target:
                 does the absorption matter?
  CHOOSE on the first half of the days, JUDGE on the second half. Nothing is picked by the judge half.
    python pipe\\level_absorb.py      (needs $EDGE_DATA/ticks/MNQ_flow_1s.npz)  -> pipe\\out\\level_absorb.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, "..", "allo"))
from data import DATA
TICK, PV, COMM = 0.25, 2.0, 1.24
S930, S935, S1530, S1555, S1600 = 5400, 5700, 27000, 28500, 28800          # seconds after 08:00
# Sizes scale with yesterday's RTH range (NQ 2026: ~300-400 pts): zone +/- 2 %, the absorption low may poke 3 % through
# the level, risk 6 ticks to 8 % of the range. Fixed tick sizes (the first version) let almost nothing through on real
# NQ, where 30-60 s of heavy volume often spans more than 10 points.
ZF, HF, MINR, RF = 0.02, 0.03, 6, 0.08
DIAG = {}
VARS = [(W, K, T, m) for W in (30, 60) for K in (1.5, 2.5) for T in (3, 5) for m in ("fixed", "be")]
SUP = ["VAL", "POC", "PDL", "PML", "PUTW", "FLIP"]; RES = ["VAH", "POC", "PDH", "PMH", "CALLW", "FLIP"]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def value_area(c, v):
    if v.sum() <= 0: v = np.ones_like(c)
    lo = c.min(); idx = np.round((c - lo) / TICK).astype(int); hist = np.bincount(idx, v)
    poc = int(np.argmax(hist)); i0 = i1 = poc; acc = hist[poc]; tot = hist.sum()
    while acc < 0.7 * tot and (i0 > 0 or i1 < len(hist) - 1):
        up = hist[i1 + 1] if i1 < len(hist) - 1 else -1; dn = hist[i0 - 1] if i0 > 0 else -1
        if up >= dn: i1 += 1; acc += up
        else: i0 -= 1; acc += dn
    return lo + i0 * TICK, lo + i1 * TICK, lo + poc * TICK


_CL = {}
def gex_levels(day):
    try:
        import avp_gex as gx
        if not os.path.exists(os.path.join(DATA, "opra", f"QQQ_OI_{day:%Y-%m}.npz")): return {}
        if "c" not in _CL:                                                  # NQ session closes once, not once a day
            zz = np.load(os.path.join(DATA, "databento", "NQ.npz"))
            t = pd.to_datetime(zz["t"] * 60, unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
            s = pd.Series(zz["c"], index=t); _CL["c"] = s.groupby((s.index + pd.Timedelta(hours=6)).normalize()).last()
            gx.nq_prev_close = lambda d: _CL["c"][_CL["c"].index < pd.Timestamp(d)].iloc[-1]
        S, res = gx.levels(day.strftime("%Y-%m-%d")); r = res.get("<=7d")
        if not r: return {}
        out = {"PUTW": r["put"] * gx.RATIO, "CALLW": r["call"] * gx.RATIO}
        if r["flips"]: out["FLIP"] = r["flips"][0] * gx.RATIO
        return out
    except (Exception, SystemExit): return {}


def day_levels(Ds, days, use_gex=True):
    L = [None]
    for i in range(1, len(Ds)):
        y, d = Ds[i - 1], Ds[i]; c, v = y["c"][S930:S1600], (y["bv"] + y["sv"])[S930:S1600]
        if np.ptp(c) == 0: L.append(None); continue
        val, vah, poc = value_area(c, v)
        lv = {"_rng": y["h"][S930:S1600].max() - y["l"][S930:S1600].min(), "VAL": val, "VAH": vah, "POC": poc, "PDL": y["l"][S930:S1600].min(), "PDH": y["h"][S930:S1600].max(),
              "PML": d["l"][:S930].min(), "PMH": d["h"][:S930].max()}
        if use_gex: lv.update(gex_levels(days[i]))
        L.append(lv)
    return L


def simulate(D, e_i, side, ent, stp, T, mgmt):
    """$ per MNQ. Seconds after e_i: stop / target checked on each second's high and low (stop first when both)."""
    end = S1555; h, l = D["h"][e_i + 1:end + 1], D["l"][e_i + 1:end + 1]
    if len(h) == 0: return None
    risk = abs(ent - stp); tgt = ent + side * T * risk; one = ent + side * risk
    hit_s = (l <= stp) if side == 1 else (h >= stp); hit_t = (h >= tgt + TICK) if side == 1 else (l <= tgt - TICK)
    first = lambda m: int(np.argmax(m)) if m.any() else len(m)
    iS, iT = first(hit_s), first(hit_t)
    if mgmt == "be":
        i1 = first((h >= one) if side == 1 else (l <= one))
        if i1 < min(iS, iT):
            be = ent + side * TICK; hb = (l[i1 + 1:] <= be) if side == 1 else (h[i1 + 1:] >= be)
            iB = i1 + 1 + first(hb)
            if iB < iT and iB < len(h): return (be - ent) * side * PV - COMM
    if iS < len(h) and iS <= iT: return (stp - side * TICK - ent) * side * PV - COMM
    if iT < len(h): return (tgt - ent) * side * PV - COMM
    x = D["bid"][end] if side == 1 else D["ask"][end]; return (x - ent) * side * PV - COMM


def signals(D, lv, W, K, absorb=True):
    """-> list of (second, side, entry, stop, level name), first per level per day."""
    c, h, l, bv, sv = D["c"], D["h"], D["l"], D["bv"].astype(float), D["sv"].astype(float); n = len(c)
    avg = np.cumsum(bv + sv) / np.arange(1, n + 1); cb, cs = np.r_[0, np.cumsum(bv)], np.r_[0, np.cumsum(sv)]
    out = []; rg = lv.get("_rng", 100.0); Zp, Hp, Rmax = ZF * rg, HF * rg, RF * rg
    for side, names in ((1, SUP), (-1, RES)):
        for nm in names:
            if nm not in lv or nm.startswith("_"): continue
            L = lv[nm]
            if nm in ("POC", "FLIP") and not ((c[S930] > L) if side == 1 else (c[S930] < L)): continue   # support only from above
            t = np.arange(max(S935, W), S1530)
            t = t[np.abs(c[t] - L) <= Zp]                               # inside the level zone
            DIAG["in zone"] = DIAG.get("in zone", 0) + (len(t) > 0)
            if not len(t): continue
            if absorb:
                B = cb[t + 1] - cb[t + 1 - W]; S_ = cs[t + 1] - cs[t + 1 - W]; norm = K * avg[t] * W
                agg = S_ if side == 1 else B; net = (B - S_) * side
                pre = (agg >= norm) & (net <= -0.3 * norm) & (avg[t] > 0); t = t[pre]; DIAG["heavy one-sided volume"] = DIAG.get("heavy one-sided volume", 0) + (len(t) > 0)
                if not len(t): continue
                lo = np.array([l[x - W + 1:x + 1].min() for x in t]) if side == 1 else np.array([h[x - W + 1:x + 1].max() for x in t])
                held = (lo >= L - Hp) if side == 1 else (lo <= L + Hp)
                drift = (c[t] - c[t - W]) * side >= -2 * TICK
                ok = held & drift
            else:
                prev = (c[t - 1] < L) if side == 1 else (c[t - 1] > L); now = (c[t] >= L) if side == 1 else (c[t] <= L)
                ok = prev & now
            k = np.flatnonzero(ok); DIAG["absorbed" if absorb else "reclaimed"] = DIAG.get("absorbed" if absorb else "reclaimed", 0) + (len(k) > 0)
            W_ = W if absorb else 30; got = None
            for x in t[k][:50]:                                                # the first candidate that gives a valid trade
                x = int(x); hi = h[x - W_ + 1:x + 1].max() if side == 1 else l[x - W_ + 1:x + 1].min()
                ext = l[x - W_ + 1:x + 1].min() if side == 1 else h[x - W_ + 1:x + 1].max()
                brk = np.flatnonzero((h[x + 1:min(x + 1 + 600, S1530)] > hi) if side == 1 else (l[x + 1:min(x + 1 + 600, S1530)] < hi))   # break within 10 min
                if not len(brk): continue
                e = x + 1 + int(brk[0]); ent = D["ask"][e] if side == 1 else D["bid"][e]
                stp = ext - side * 2 * TICK; r = abs(ent - stp)
                if r < MINR * TICK or r > Rmax or ent <= 0: DIAG["risk out of range"] = DIAG.get("risk out of range", 0) + 1; continue
                got = (e, side, ent, stp, nm); break
            if got is None: continue
            e, side, ent, stp, nm = got
            out.append((e, side, ent, stp, nm))
    return sorted(out)


def run(Ds, LV, idx, var, absorb=True, fam=None):
    W, K, T, m = var; res = []
    for i in idx:
        lv = LV[i]
        if not lv: continue
        if fam: lv = {k: v for k, v in lv.items() if k in fam}
        busy = -1
        for e, side, ent, stp, nm in signals(Ds[i], lv, W, K, absorb):
            if e <= busy: continue
            p = simulate(Ds[i], e, side, ent, stp, T, m)
            if p is None: continue
            res.append((p, p / (abs(ent - stp) * PV), side, nm)); busy = e + 1   # next trade only after this entry second
    return res


def st(r):
    if len(r) < 5: return len(r), np.nan, np.nan, np.nan, np.nan
    p = np.array([x[0] for x in r]); R = np.array([x[1] for x in r])
    return len(r), (p > 0).mean(), R.mean(), p.mean(), R.mean() / (R.std(ddof=1) + 1e-12) * np.sqrt(len(R))


def fmt(s): n, w, R, p, t = s; return f"n {n:4d} win {w:4.0%} {R:+5.2f}R ${p:+7.1f} t {t:+5.2f}" if n >= 5 else f"n {n:4d}  (too few)"


def main():
    z = np.load(os.path.join(DATA, "ticks", "MNQ_flow_1s.npz")); days = pd.to_datetime(z["day"], unit="D")
    Ds = [{k: z[k][i].astype(float) for k in ("o", "h", "l", "c", "bid", "ask", "bv", "sv")} for i in range(len(days))]
    LV = day_levels(Ds, days); half = len(days) // 2; CH, JU = range(1, half), range(half, len(days))
    ng = sum(1 for x in LV if x and "PUTW" in x)
    say(f"LEVEL ABSORB | {len(days)} days {days[0].date()} -> {days[-1].date()} | choose days 2-{half}, judge {half + 1}-{len(days)} | "
        f"option levels on {ng} days | $1.24 + spread per MNQ")
    DIAG.clear(); _ = run(Ds, LV, range(1, len(days)), VARS[0], True, None)
    say("   funnel (level-days, W30 K1.5): " + " -> ".join(f"{k} {v}" for k, v in DIAG.items()))
    fams = {"value area (VAL/VAH)": ["VAL", "VAH"], "POC": ["POC"], "yesterday high/low": ["PDL", "PDH"],
            "pre-market high/low": ["PML", "PMH"], "options (walls + flip)": ["PUTW", "CALLW", "FLIP"], "ALL LEVELS": None}
    best = {}
    for fn, fam in fams.items():
        say(f"\n## {fn}")
        rows = []
        for v in VARS:
            a, b = st(run(Ds, LV, CH, v, True, fam)), st(run(Ds, LV, JU, v, True, fam))
            rows.append((v, a, b))
            say(f"   W{v[0]:<3d} K{v[1]:<3} T{v[2]}R {v[3]:5s} | choose {fmt(a)} | judge {fmt(b)}")
        ok = [r for r in rows if r[1][0] >= 15 and np.isfinite(r[1][4])]
        if ok: best[fn] = max(ok, key=lambda r: r[1][4])
    say("\n## THE TEST - each family's best variant on the CHOOSE half, judged on the other half, against two controls")
    rng = np.random.default_rng(14)
    for fn, (v, a, b) in best.items():
        fam = fams[fn]
        tw = st(run(Ds, LV, JU, v, False, fam))
        rnd = []
        for k in range(30):
            LR = [None if x is None else {q: (p if q.startswith("_") else p + rng.choice([-1, 1]) * rng.uniform(20, 80)) for q, p in x.items()} for x in LV]
            s_ = st(run(Ds, LR, JU, v, True, fam)); rnd.append(s_[2] if np.isfinite(s_[2]) else 0.0)
        pv = np.mean(np.array(rnd) >= (b[2] if np.isfinite(b[2]) else -9))
        verdict = "PASS" if (b[0] >= 15 and b[2] > 0 and b[4] >= 2 and pv < 0.05) else "fail"
        say(f"   {fn:24s} W{v[0]} K{v[1]:<3} T{v[2]}R {v[3]:5s} | judge {fmt(b)} | no-absorb twin {fmt(tw)} | random levels: mean {np.mean(rnd):+.2f}R, p {pv:.2f}  -> {verdict}")
    say("   PASS = judge-half mean R > 0, t >= 2, at least 15 trades, and beats 95 % of the random-level runs.")
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "level_absorb.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
