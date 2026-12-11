"""O8 in of/PLAN.md (Liel Koppel's absorption entry, from his videos: of/KOPPEL.md). Needs tick prints with the
aggressor side: $EDGE_DATA/ninja/out/NQ_ticks.npz from of/nt_ticks.py (or the same columns from another source).
Rules fixed in PLAN.md before any data; nothing here may be tuned after seeing results.

    python of\\o8_koppel.py      -> prints and writes of/o8_results.txt
"""
import os, sys, datetime as dt
import numpy as np
from zoneinfo import ZoneInfo

DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
F = DATA + "ninja/out/NQ_ticks.npz"
NY = ZoneInfo("America/New_York")
TICK, PV, COST = 0.25, 20.0, 1.0                    # NQ: tick, $ per point, 1 point round trip
STOP, BE, REV, WAIT = 10.0, 5.0, 3.0, 60_000        # 10 pt stop, breakeven at +5, 3 pt reversal within 60 s
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

if not os.path.exists(F): sys.exit(f"missing {F}: export ticks from NinjaTrader and run of/nt_ticks.py")
z = np.load(F); ms, p, s, a = z["ms"], z["p"], z["s"], z["a"]
day = (ms // 86_400_000); ud, inv = np.unique(day, return_inverse=True)
off = np.array([int(dt.datetime.fromtimestamp(int(d) * 86400 + 43200, NY).utcoffset().total_seconds() * 1000) for d in ud])[inv]
nyms = (ms + off) % 86_400_000; nyday = (ms + off) // 86_400_000
say(f"O8 Koppel absorption entry. {len(ms):,} trades, {len(np.unique(nyday))} days. Results in points and R (1R = 10 pt) after 1 pt costs.")

# previous RTH session's value area (70 % of volume by price), per New York day
def value_areas():
    va = {}; days = np.unique(nyday); prev = None
    for d in days:
        m = (nyday == d) & (nyms >= 9.5 * 3600e3) & (nyms < 16 * 3600e3)
        if prev is not None: va[d] = prev
        if m.sum() > 100:
            pr, sz = p[m], s[m]; lv, inv_ = np.unique(pr, return_inverse=True); vol = np.bincount(inv_, weights=sz)
            i = vol.argmax(); lo = hi = i; tot = vol.sum(); acc = vol[i]
            while acc < 0.7 * tot:
                up = vol[hi + 1] if hi + 1 < len(vol) else -1; dn = vol[lo - 1] if lo > 0 else -1
                if up >= dn: hi += 1; acc += up
                else: lo -= 1; acc += dn
            prev = (lv[lo], lv[hi])
    return va
VA = value_areas()

def big_prints(B):
    """one-second bursts of same-side aggressor volume at one price >= B: (index of the last print, side, price)."""
    key = (ms // 1000) * 4 + (a + 1)                      # second x side
    out = []; i = 0; n = len(ms)
    while i < n:
        j = i
        while j + 1 < n and ms[j + 1] // 1000 == ms[i] // 1000: j += 1
        for sd in (1, -1):
            sel = np.flatnonzero(a[i:j + 1] == sd)
            if len(sel):
                pr = p[i:j + 1][sel]; v = s[i:j + 1][sel]
                for lv in np.unique(pr):
                    if v[pr == lv].sum() >= B: out.append((i + sel[pr == lv][-1], sd, lv))
        i = j + 1
    return out

def run(B, use_va, control=False, rng=None):
    """trades for one variant. control: the same reversal after a one-second window of normal volume."""
    trades = []; open_until = -1; stops = {}
    cands = big_prints(B) if not control else None
    if control:
        idx = np.flatnonzero((nyms >= 9 * 3600e3 + 50 * 60e3) & (nyms < 11 * 3600e3) & (a != 0))
        pick = rng.choice(idx, min(len(idx), 4000), replace=False); pick.sort()
        cands = [(i, int(a[i]), p[i]) for i in pick]
    for i, sd, lv in cands:
        if not (9 * 3600e3 + 50 * 60e3 <= nyms[i] < 11 * 3600e3) or i <= open_until: continue
        d = nyday[i]
        if stops.get(d, 0) >= 3: continue
        if use_va:
            v = VA.get(d)
            if v is None or (sd < 0 and lv > v[0]) or (sd > 0 and lv < v[1]): continue
        side = -sd                                          # absorbed sellers -> long
        j = i + 1; end = np.searchsorted(ms, ms[i] + WAIT); entry = None
        while j < min(end, len(ms)):
            if side > 0 and p[j] < lv - TICK: break         # went more than a tick through: not absorbed
            if side < 0 and p[j] > lv + TICK: break
            if side * (p[j] - lv) >= REV: entry = j; break
            j += 1
        if entry is None or entry + 1 >= len(ms): continue
        e = entry + 1; px = p[e] + side * TICK
        stp = px - side * STOP; tgt = (np.ceil(px / 50) * 50 if side > 0 else np.floor(px / 50) * 50)
        if side * (tgt - px) < 20: tgt += side * 50
        last = np.searchsorted(ms, ms[e] - (nyms[e] - 11.5 * 3600e3)) if nyms[e] < 11.5 * 3600e3 else e + 1
        k = e + 1; res = None
        while k < min(last, len(ms)):
            q = p[k]
            if side * (q - px) >= BE and stp != px: stp = px
            if side * (q - stp) <= 0: res = side * (stp - px); break
            if side * (q - tgt) >= 0: res = side * (tgt - px); break
            k += 1
        if res is None: res = side * (p[min(k, len(ms) - 1)] - px)
        trades.append((d, res - COST)); open_until = k
        if res < 0: stops[d] = stops.get(d, 0) + 1
    return trades

def st(tr):
    if len(tr) < 2: return f"n {len(tr):4d}"
    x = np.array([t[1] for t in tr]); tt = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std() > 0 else float("nan")
    w = x[x > 0]; l_ = x[x <= 0]
    return (f"n {len(x):4d}  {x.mean():+6.2f} pt ({x.mean() / STOP:+.2f}R, ${x.mean() * PV:+.0f})  t {tt:+5.2f}  win {len(w) / len(x) * 100:4.1f}%  "
            f"avg win {w.mean() if len(w) else 0:+.1f} pt  avg loss {l_.mean() if len(l_) else 0:+.1f} pt")

days = np.unique(nyday); half = days[len(days) // 2]
say(f"choice on the first half (to {dt.date(1970, 1, 1) + dt.timedelta(int(half))}), judged on the second half")
best = None
for B in (20, 30):
    for use_va in (False, True):
        tr = run(B, use_va); f1 = [t for t in tr if t[0] < half]; f2 = [t for t in tr if t[0] >= half]
        say(f"  bubble >= {B}, value-area filter {'on ' if use_va else 'off'}:  first half {st(f1)}")
        x = np.array([t[1] for t in f1]); tt = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else -9
        if best is None or tt > best[0]: best = (tt, B, use_va, f2)
_, B, use_va, f2 = best
say(f"\nchosen: bubble >= {B}, value-area filter {'on' if use_va else 'off'}")
say(f"  JUDGED second half:  {st(f2)}")
ctl = run(B, use_va, control=True, rng=np.random.default_rng(3)); ctl2 = [t for t in ctl if t[0] >= half]
say(f"  control (no big print): {st(ctl2)}")
say("  his claim: win 35-40 %, winners 5-7 R. Gates: t >= 2.0 on the second half, better than the control, and more than a few months of data.")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "o8_results.txt"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
