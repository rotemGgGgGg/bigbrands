"""SUB-MINUTE LAB - ideas that live inside the minute, on the 1-second MNQ bars from sec_bars.py (the Chrysos year).
Same discipline as run.py: choose on H1 (15 Dec 2025 - 18 Jun 2026), judge on H2 (19 Jun - 11 Dec 2026); the stage-1 bar
is the 95th percentile of the BEST variant's t when every trade's side is random (200 nulls), so a big grid needs a big t.
The number that matters for the prop target is the DAILY Sharpe (annualised): the target is >= 7 (see README).
Fills, all against us: market entry = the signal second's close + 1 tick (crossing the spread); limit entry = off ticks
better, filled only when price trades a tick THROUGH it within 30 s (back of the queue); stop = market, filled 1 tick
past the stop; target = limit, filled only on a trade-through; time exit at the close - 1 tick; stop and target in the same second = stop.
Commission $1.24 per MNQ round trip, $2 a point. One trade at a time; the next signal only after the hold time is over
(fixed, so it does not depend on how the trade went - the random-side null stays fair).
IDEAS
  burst   the last W seconds moved >= q x the day's typical W-second move AND traded >= m x the typical volume -> fade/follow
  imbal   in the last W seconds >= thr of the volume was buying (or selling, by the tick rule) on >= m x typical volume -> fade/follow
  round   the first touch of a round number (every 50 / 100 points) after 09:35 -> fade/follow
Exits: stop = stop_k x the day's typical 60-second move (min 2 ticks), target = R x stop (0 = none), out after hold seconds.
    python pipe\\sec_lab.py      -> pipe\\out\\sec_report.md
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import DATA
from prop import simulate, meets_bar, meets_bar_no_time
TICK, PV, COMM = 0.25, 2.0, 1.24
S0 = 8 * 3600
def sk(hhmm): h, m = map(int, hhmm.split(":")); return h * 3600 + m * 60 - S0
A0, A1, FLAT = sk("09:35"), sk("15:50"), sk("15:55")
H1, H2 = (pd.Timestamp("2025-12-15"), pd.Timestamp("2026-06-18")), (pd.Timestamp("2026-06-19"), pd.Timestamp("2026-12-11"))
GRID = {
    "burst": dict(W=[5, 10, 30], q=[3.0, 5.0], m=[2.0], mode=["fade", "follow"], stop_k=[0.5, 1.0], R=[1, 2], hold=[30, 120], entry=["limit"], off=[1, 4]),
    "imbal": dict(W=[10, 30], thr=[0.55, 0.65], m=[1.0], mode=["fade", "follow"], stop_k=[0.5, 1.0], R=[1, 2], hold=[30, 120], entry=["market", "limit"], off=[1]),
    "brk30": dict(mode=["follow", "fade"], tgt_pts=[5, 10, 15], stop_pts=[5, 10, 20], hold=[30, 60, 180], entry=["stop"], first=[0, 1]),
    "round": dict(step=[25, 50, 100], mode=["fade", "follow"], stop_k=[0.5, 1.0], R=[1, 2], hold=[60, 300], entry=["market", "limit"], off=[1]),
}
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def rolling_sum(x, W):
    """r[k] = x[k-W+1] + ... + x[k]"""
    c = np.r_[0.0, np.cumsum(x, dtype=float)]; i = np.arange(len(x)); return c[i + 1] - c[np.maximum(0, i + 1 - W)]


def signals(D, idea, v):
    """-> list of (second, side) for one day D (dict of 1-second arrays)."""
    c, vol = D["c"].astype(float), D["v"].astype(float)
    if idea in ("burst", "imbal"):
        W = v["W"]; mv = np.zeros_like(c); mv[W:] = c[W:] - c[:-W]; vw = rolling_sum(vol, W)
        typ_mv = np.median(np.abs(mv[A0 - 1800:A0])) if A0 > 1800 else np.median(np.abs(mv))  # the 30 minutes before 09:35
        typ_v = np.median(vw[A0 - 1800:A0]) if A0 > 1800 else np.median(vw)
        typ_mv = max(typ_mv, TICK); typ_v = max(typ_v, 1.0)
        if idea == "burst":
            hit = (np.abs(mv) >= v["q"] * typ_mv) & (vw >= v["m"] * typ_v); sd = np.sign(mv)
        else:
            sv = rolling_sum(D["sv"].astype(float), W); fr = np.where(vw > 0, sv / np.maximum(vw, 1), 0)
            hit = (np.abs(fr) >= v["thr"]) & (vw >= v["m"] * typ_v); sd = np.sign(fr)
    elif idea == "brk30":
        # Eliav's entry (botnq/GROUND_TRUTH.md): a FRESH break of the prior 30-minute high / low, 09:30-12:30 NY. On 1-second
        # bars: the first second whose high trades a tick above the prior 30 completed minutes' high (low: below their low),
        # in a minute whose previous minute had not broken its own 30-minute level. Entry = a stop order 1 tick beyond the
        # level, filled 1 tick worse (follow); fade = sell / buy back into the break at the same moment, 1 tick worse.
        hi, lo = D["h"].astype(float), D["l"].astype(float); nm = len(c) // 60
        mh, ml = hi[:nm * 60].reshape(nm, 60).max(1), lo[:nm * 60].reshape(nm, 60).min(1)
        H30 = np.full(nm, np.nan); L30 = np.full(nm, np.nan)
        for j in range(30, nm): H30[j] = mh[j - 30:j].max(); L30[j] = ml[j - 30:j].min()
        out, busy, done = [], -1, set()
        for j in range(max(30, A0 // 60), min(nm, sk("12:30") // 60)):
            for side, lvl, broke_prev in ((1, H30[j], mh[j - 1] > H30[j - 1]), (-1, L30[j], ml[j - 1] < L30[j - 1])):
                if np.isnan(lvl) or broke_prev or (v["first"] and side in done): continue
                seg = hi[j * 60:(j + 1) * 60] >= lvl + TICK if side == 1 else lo[j * 60:(j + 1) * 60] <= lvl - TICK
                if not seg.any(): continue
                k = j * 60 + int(np.argmax(seg))
                if k < busy: continue
                done.add(side); e = lvl + side * 2 * TICK
                tside = side if v["mode"] == "follow" else -side
                out.append((k, tside, e if v["mode"] == "follow" else lvl + side * TICK - side * TICK)); busy = k + v["hold"]
        return sorted(out)
    else:
        lv = np.floor(c / v["step"]); hit = np.zeros_like(c, bool); sd = np.zeros_like(c)
        seen = set(np.unique(lv[:A0]))
        for k in np.nonzero(np.diff(lv, prepend=lv[0]) != 0)[0]:
            if k < A0: continue
            lvl = max(lv[k], lv[k - 1])                         # the round number crossed
            if lvl in seen: continue
            seen.add(lvl); hit[k] = True; sd[k] = np.sign(lv[k] - lv[k - 1])
    out, busy = [], -1
    for k in np.nonzero(hit)[0]:
        if k < A0 or k >= A1 or k < busy or sd[k] == 0: continue
        side = -int(sd[k]) if v["mode"] == "fade" else int(sd[k]); out.append((int(k), side)); busy = k + v["hold"]
    return out


def trade(D, k, side, v, unit, e0=None):
    """points (after the tick costs) for a trade signalled at second k on this side; unit = the day's typical 60-second move.
    entry "market": the close + 1 tick. entry "limit": a resting order off ticks better than the close, for 30 seconds; filled
    only when a later second trades a tick THROUGH it (so being at the back of the queue is assumed); no fill -> no trade (None)."""
    if e0 is not None and v.get("entry") == "stop": e = e0
    elif v.get("entry", "market") == "limit":
        lim = D["c"][k] - side * v["off"] * TICK; w = min(k + 31, FLAT)
        hit = (D["l"][k + 1:w] <= lim - TICK) if side == 1 else (D["h"][k + 1:w] >= lim + TICK)
        if not hit.any(): return None
        k = k + 1 + int(np.argmax(hit)); e = lim
    else: e = D["c"][k] + side * TICK
    if "stop_pts" in v: dist = float(v["stop_pts"]); tgt = e + side * float(v["tgt_pts"])
    else:
        dist = max(v["stop_k"] * unit, 2 * TICK); tgt = e + side * v["R"] * dist if v["R"] else None
    stp = e - side * dist; end = min(k + v["hold"], FLAT)
    if end <= k: return None
    hh, ll = D["h"][k + 1:end + 1], D["l"][k + 1:end + 1]
    hs = (ll <= stp) if side == 1 else (hh >= stp); i_s = int(np.argmax(hs)) if hs.any() else 10 ** 9
    if tgt is not None:
        ht = (hh >= tgt + TICK) if side == 1 else (ll <= tgt - TICK); i_t = int(np.argmax(ht)) if ht.any() else 10 ** 9   # limit target: trade-through
    else: i_t = 10 ** 9
    if i_s == i_t == 10 ** 9: x = D["c"][end] - side * TICK
    elif i_s <= i_t: x = stp - side * TICK
    else: x = tgt
    return (x - e) * side


def st(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0: return dict(n=len(x), net=float(x.sum()), t=0.0, win=float((x > 0).mean()) if len(x) else 0.0)
    return dict(n=len(x), net=float(x.sum()), t=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), win=float((x > 0).mean()))


def sharpe(daily): d = np.asarray(daily, float); return float(d.mean() / d.std(ddof=1) * np.sqrt(252)) if len(d) > 2 and d.std() > 0 else 0.0


def main():
    z = np.load(os.path.join(DATA, "ticks", "MNQ_1s.npz")); days = pd.to_datetime(z["day"], unit="D")
    Z = {k: z[k] for k in ("o", "h", "l", "c", "v", "sv")}       # load each array ONCE (z[k] reads the whole file every time)
    Ds = [{k: Z[k][i] for k in Z} for i in range(len(days))]
    for D in Ds:
        c = D["c"].astype(float); m60 = np.abs(c[60:] - c[:-60]); D["unit"] = max(float(np.median(m60[max(0, A0 - 1800):A0])) if A0 > 1800 else float(np.median(m60)), TICK)
    rng = np.random.default_rng(11); in1 = np.asarray((days >= H1[0]) & (days <= H1[1])); in2 = np.asarray((days >= H2[0]) & (days <= H2[1]))
    say(f"SUB-MINUTE LAB | {len(days)} days {days[0].date()} -> {days[-1].date()} | choose H1 {H1[0].date()}..{H1[1].date()} judge H2 {H2[0].date()}..{H2[1].date()} | target: daily Sharpe >= 7")
    for idea, g in GRID.items():
        keys = list(g); V = [dict(zip(keys, combo)) for combo in itertools.product(*g.values())]; R = []
        for v in V:
            T = []                                               # (day index, pts long-side-adjusted for side, for -side)
            for i, D in enumerate(Ds):
                for sg in signals(D, idea, v):
                    k, side = sg[0], sg[1]; e0 = sg[2] if len(sg) > 2 else None
                    a = trade(D, k, side, v, D["unit"], e0); b = trade(D, k, -side, v, D["unit"], e0)
                    if a is None: continue                         # our limit never filled: no trade
                    if b is None: b = (COMM / PV)                  # the opposite limit would not have filled: worth $0 to the null
                    T.append((i, a, b))
            usd = lambda pts: pts * PV - COMM
            h1 = [usd(a) for i, a, b in T if H1[0] <= days[i] <= H1[1]]; h2 = [usd(a) for i, a, b in T if H2[0] <= days[i] <= H2[1]]
            T = np.array(T, float).reshape(-1, 3)                 # day index, pts this side, pts the other side
            R.append(dict(v=v, T=T, h1=st(h1), h2=st(h2), full=st(h1 + h2)))
        nullmax = []
        for _ in range(200):
            ts = []
            for r in R:
                ab = r["T"][in1[r["T"][:, 0].astype(int)], 1:]
                if len(ab) < 30: continue
                sd = rng.random(len(ab)) < 0.5; ts.append(st(np.where(sd, ab[:, 0], ab[:, 1]) * PV - COMM)["t"])
            if ts: nullmax.append(max(ts))
        bar = float(np.percentile(nullmax, 95)) if nullmax else 9.0
        say(f"\n## {idea}: {len(V)} variants | stage-1 bar t > {bar:.2f}")
        for r in sorted(R, key=lambda r: -r["h1"]["t"])[:5]:
            daily = np.zeros(len(days))
            np.add.at(daily, r["T"][:, 0].astype(int), r["T"][:, 1] * PV - COMM)
            s1 = r["h1"]["n"] >= 30 and r["h1"]["net"] > 0 and r["h1"]["t"] > bar
            h2d = daily[in2]
            line = " ".join(f"{k}={x}" for k, x in r["v"].items())
            say(f"  {line}")
            for nm in ("h1", "h2", "full"):
                s = r[nm]; say(f"     {nm:4s} n {s['n']:5d} net ${s['net']:>9,.0f} avg ${s['net'] / max(s['n'], 1):6.2f} t {s['t']:+5.2f} win {100 * s['win']:3.0f}%")
            say(f"     daily Sharpe: full {sharpe(daily):+.2f} | H2 {sharpe(h2d):+.2f} | trades a day {len(r['T']) / len(days):.1f} | -> {'S1 PASS' if s1 else 'S1 fail'}")
            if s1 and r["h2"]["net"] > 0:
                for zc in (1, 2, 4, 8):
                    m = simulate(h2d, zc, R=1000, seed=7)
                    say(f"     prop on H2, {zc} ct: pass {m['pass_rate']:.0%} in {m['median_days'] or 0:.0f} d | funded lost {m['funded_lost']:.0%} | paid avg ${m['avg_paid']:,.0f}{'  <- BAR' if meets_bar(m) else '  <- bar without days' if meets_bar_no_time(m) else ''}")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "sec_report.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
