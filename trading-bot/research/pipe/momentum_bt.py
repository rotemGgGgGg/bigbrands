"""MOMENTUM SETUP (an order-flow trader's video, sent by Rotem 14 Dec 2026) - rules as he states them:
  1 a range: volume profile from a swing high to a swing low; wait for price at its edge (the high / low, or the edge of
    the profile's value area)
  2 at the edge, ONE candle holds big market orders of BOTH sides (his Big Trades bubbles, >= 30 NQ minis)
  3 the candle closes toward the break: the side that pushed the other way is ABSORBED, the breaking side is REWARDED
    (no absorbed side = no trade)
  4 entry: buy stop 1 tick above the candle (sell stop below for shorts)
  5 stop: under the absorbed side's lowest bubble (above its highest for shorts)
  6 management: at least 1:3; stop to breakeven fast (at 1R or less); then trail under every new bubble in the trade's
    direction
Translated for our data (MNQ ticks with bid / ask -> 1-second bars): a "bubble" = a second whose aggressive volume on one
side >= X MNQ (X 30 / 60 / 120; his 30 NQ = 300 MNQ, rarely seen in one MNQ second - MNQ is a proxy for NQ flow).
  range: the last R minutes' high / low (R 60 / 120), or that window's 70 % value area | candle: 1 / 2 minutes
  management: FIXED 3R | BE at 1R then TRAIL under new bubbles (no cap; flat 15:55) | BE at 0.5R then TRAIL
  = 3 x 2 x 2 x 2 x 3 = 72 variants, 09:35-15:30 New York, one position at a time per variant, $1.24 + spread per MNQ,
  stops filled 1 tick worse.
Honesty:
  NO-BUBBLES TWIN  the same edge-break candle and the same entry / stop distance, WITHOUT the bubble conditions - his
                   own claim is that without Big Trades "it is a guess"; this checks it
  COIN SIDE        the same entries with the side flipped at random (both sides simulated)
  CHOOSE on the first half of the days, JUDGE on the second half; one variant carried over, nothing picked on the judge.
    python pipe\\momentum_bt.py      (needs $EDGE_DATA/ticks/MNQ_flow_1s.npz)  -> pipe\\out\\momentum_bt.md"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import DATA
TICK, PV, COMM = 0.25, 2.0, 1.24
S935, S1530, S1555 = 5700, 27000, 28500
VARS = [(X, R, rt, C, m) for X in (30, 60, 120) for R in (60, 120) for rt in ("hilo", "va") for C in (1, 2) for m in ("fixed3", "be1trail", "be05trail")]
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def va_edges(c, v):
    if v.sum() <= 0: v = np.ones_like(c)
    lo = c.min(); idx = np.round((c - lo) / TICK).astype(int); hist = np.bincount(idx, v)
    p = int(np.argmax(hist)); i0 = i1 = p; acc = hist[p]; tot = hist.sum()
    while acc < 0.7 * tot and (i0 > 0 or i1 < len(hist) - 1):
        up = hist[i1 + 1] if i1 < len(hist) - 1 else -1; dn = hist[i0 - 1] if i0 > 0 else -1
        if up >= dn: i1 += 1; acc += up
        else: i0 -= 1; acc += dn
    return lo + i0 * TICK, lo + i1 * TICK


def setups(D, X, R, rt, C, bubbles=True):
    """-> list of (entry second, side, entry price, stop price). One candidate per candle, in time order."""
    c, h, l, o, bv, sv = D["c"], D["h"], D["l"], D["o"], D["bv"], D["sv"]; out = []; cs = C * 60; Rs = R * 60
    for a in range(S935 - S935 % cs, S1530, cs):
        b = a + cs
        if a - Rs < 0: continue
        wh, wl = h[a - Rs:a].max(), l[a - Rs:a].min()
        if rt == "va":
            v = (bv + sv)[a - Rs:a].astype(float); lo_, hi_ = va_edges(c[a - Rs:a], v)
        else: lo_, hi_ = wl, wh
        ch, cl, co, cc = h[a:b].max(), l[a:b].min(), o[a], c[b - 1]
        for side in (1, -1):
            edge = hi_ if side == 1 else lo_
            at = (ch >= edge - 4 * TICK) if side == 1 else (cl <= edge + 4 * TICK)          # the candle reached the edge
            closes = (cc > co and cc >= edge - 2 * TICK) if side == 1 else (cc < co and cc <= edge + 2 * TICK)
            if not (at and closes): continue
            if bubbles:
                mine = (bv[a:b] >= X) if side == 1 else (sv[a:b] >= X)                     # the rewarded side
                theirs = (sv[a:b] >= X) if side == 1 else (bv[a:b] >= X)                   # the side that must fail
                if not (mine.any() and theirs.any()): continue
                ab = c[a:b][theirs]                                                        # where the absorbed side hit
                if side == 1 and not (cc > ab.max()): continue                             # price ended past them: absorbed
                if side == -1 and not (cc < ab.min()): continue
                stp = (ab.min() - 2 * TICK) if side == 1 else (ab.max() + 2 * TICK)
            else:
                stp = (cl - 2 * TICK) if side == 1 else (ch + 2 * TICK)
            trig = ch + TICK if side == 1 else cl - TICK
            nxt = np.flatnonzero((h[b:b + cs] >= trig) if side == 1 else (l[b:b + cs] <= trig))   # stop order lives one candle
            if not len(nxt): continue
            e = b + int(nxt[0]); ent = max(trig, D["ask"][e]) if side == 1 else min(trig, D["bid"][e])
            if (ent - stp) * side < 4 * TICK or (ent - stp) * side > 60: continue
            out.append((e, side, ent, stp))
    return out


def manage(D, e, side, ent, stp, X, m):
    end = S1555; h, l, c = D["h"][e + 1:end + 1], D["l"][e + 1:end + 1], D["c"][e + 1:end + 1]
    if not len(h): return None
    risk = abs(ent - stp); fav = (h - ent) if side == 1 else (ent - l)
    if m == "fixed3":
        tgt = ent + side * 3 * risk; st = np.full(len(h), stp)
    else:
        k = 1.0 if m == "be1trail" else 0.5; mfe = np.maximum.accumulate(fav); armed = mfe >= k * risk
        bub = (D["bv"][e + 1:end + 1] >= X) if side == 1 else (D["sv"][e + 1:end + 1] >= X)
        cand = np.where(armed & bub, c - side * 2 * TICK, np.nan)
        st = np.where(armed, ent + side * TICK, stp)                                   # breakeven (+1 tick) once armed
        if side == 1: tr = np.fmax.accumulate(np.where(np.isnan(cand), -np.inf, cand)); st = np.maximum(st, tr)
        else: tr = np.fmin.accumulate(np.where(np.isnan(cand), np.inf, cand)); st = np.minimum(st, tr)
        st = np.r_[stp, st[:-1]]                                                        # a stop set this second works from the next
        tgt = None
    if tgt is None: st[0] = stp
    hit = (l <= st) if side == 1 else (h >= st); i = int(np.argmax(hit)) if hit.any() else len(h)
    if tgt is not None:
        ht = (h >= tgt + TICK) if side == 1 else (l <= tgt - TICK); j = int(np.argmax(ht)) if ht.any() else len(h)
        if j < i: return (tgt - ent) * side * PV - COMM, 3.0
    if i < len(h): px = st[i] - side * TICK; p = (px - ent) * side * PV - COMM; return p, p / (risk * PV)
    x = D["bid"][end] if side == 1 else D["ask"][end]; p = (x - ent) * side * PV - COMM; return p, p / (risk * PV)


def run(Ds, idx, v, bubbles=True, flip=None):
    X, R, rt, C, m = v; res = []
    for i in idx:
        busy = -1
        for e, side, ent, stp in setups(Ds[i], X, R, rt, C, bubbles):
            if e <= busy: continue
            if flip is not None and flip.random() < 0.5:
                side = -side; d = abs(ent - stp); ent = Ds[i]["ask"][e] if side == 1 else Ds[i]["bid"][e]; stp = ent - side * d
            r = manage(Ds[i], e, side, ent, stp, X, m)
            if r is None: continue
            res.append(r); busy = e + 1
    return res


def st(r):
    if len(r) < 5: return len(r), np.nan, np.nan, np.nan, np.nan
    p = np.array([x[0] for x in r]); R = np.array([x[1] for x in r])
    return len(r), (p > 0).mean(), R.mean(), p.mean(), R.mean() / (R.std(ddof=1) + 1e-12) * np.sqrt(len(R))


def fmt(s): n, w, R, p, t = s; return f"n {n:4d} win {w:4.0%} {R:+5.2f}R ${p:+7.1f} t {t:+5.2f}" if n >= 5 else f"n {n:4d}  (too few)"


def main():
    z = np.load(os.path.join(DATA, "ticks", "MNQ_flow_1s.npz")); days = pd.to_datetime(z["day"], unit="D")
    Ds = [{k: z[k][i].astype(float) for k in ("o", "h", "l", "c", "bid", "ask", "bv", "sv")} for i in range(len(days))]
    half = len(days) // 2; CH, JU = range(half), range(half, len(days))
    say(f"MOMENTUM SETUP | {len(days)} days {days[0].date()} -> {days[-1].date()} | choose first {half}, judge last {len(days) - half} | $1.24 + spread per MNQ")
    allv = np.concatenate([d["bv"][S935:S1530] for d in Ds[::8]] + [d["sv"][S935:S1530] for d in Ds[::8]]); allv = allv[allv > 0]
    say(f"   one-side MNQ volume in a second (seconds with any): median {np.median(allv):.0f}, 99th pct {np.percentile(allv, 99):.0f}, 99.9th {np.percentile(allv, 99.9):.0f}")
    say("   X = bubble size (MNQ in one second, one side) | R = range minutes | hilo / va = range edge | C = candle minutes")
    rows = []
    for v in VARS:
        a = st(run(Ds, CH, v)); rows.append((v, a))
        say(f"   X{v[0]:<4d} R{v[1]:<4d} {v[2]:4s} C{v[3]} {v[4]:9s} | choose {fmt(a)}")
    ok = [r for r in rows if r[1][0] >= 20 and np.isfinite(r[1][4])]
    if not ok: say("\nno variant had 20 trades on the choose half"); return save()
    v, a = max(ok, key=lambda r: r[1][4])
    j = st(run(Ds, JU, v)); tw = st(run(Ds, JU, v, bubbles=False)); twc = st(run(Ds, CH, v, bubbles=False))
    rng = np.random.default_rng(14); coin = [st(run(Ds, JU, v, True, rng))[2] for _ in range(20)]
    pc = np.mean(np.array(coin) >= (j[2] if np.isfinite(j[2]) else 9))
    say(f"\n## THE TEST - the best variant on the choose half: X{v[0]} R{v[1]} {v[2]} C{v[3]} {v[4]}")
    say(f"   choose {fmt(a)}")
    say(f"   JUDGE  {fmt(j)}")
    say(f"   no-bubbles twin   choose {fmt(twc)} | judge {fmt(tw)}   (do the Big Trades add anything?)")
    say(f"   coin side, judge half: mean {np.nanmean(coin):+.2f}R | p {pc:.2f}")
    pas = j[0] >= 20 and j[2] > 0 and j[4] >= 2 and pc < 0.05 and (not np.isfinite(tw[2]) or j[2] > tw[2])
    say(f"   -> {'PASS' if pas else 'fail'}   (PASS = judge mean R > 0, t >= 2, 20+ trades, beats the coin (p < 0.05) and the no-bubbles twin)")
    say("\n## the whole map on the JUDGE half (look only - the variant above is the test)")
    for X in (30, 60, 120):
        for m in ("fixed3", "be1trail", "be05trail"):
            r = st(run(Ds, JU, (X, 120, "hilo", 1, m))); say(f"   X{X:<4d} R120 hilo C1 {m:9s} | judge {fmt(r)}")
    save()


def save():
    os.makedirs(os.path.join(H, "out"), exist_ok=True); open(os.path.join(H, "out", "momentum_bt.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
