"""PSP (precision swing point) at AVP zones - the user's theory.

PSP candle = a 5-minute candle where NQ and ES close in OPPOSITE colours (one green, one red; a doji is neither).
Setup: price comes DOWN into an AVP zone (blue = prev close +/-0.15%, ladders = VWAP +/- k*S, half-height 0.1*S), the
5-min candle that touches the zone is a PSP and the NEXT candle is a PSP too -> LONG. Mirror: up into a zone -> SHORT.
Direction = where the touching candle opened (above the zone -> long, below -> short; inside -> the close before it).

Variants (fixed before the run):
  signal : '2psp' (the user's rule) | '1psp' (only the touching candle) | '2psp+dir' (2 PSP and the 2nd NQ candle closes
           in the trade direction)
  window : 'rth' touches 09:30-15:15 | 'all' 00:00-15:15
  entry  : 'close' (market at the close of the last signal candle) | 'fib' (limit at 0.618 back into the signal swing)
  stop   : 'swing' (2 ticks beyond the signal candles' extreme) | 'zone' (2 ticks beyond the AVP zone)  - never < 8 pt
  target : 2R / 3R / 5R / 'zone' (the next AVP zone ahead) / 15:45
Engine = ote_core.exit_trade (stop checked in the fill minute, no target in the fill minute, stop before target, flat
15:45, cost 1 pt). One position at a time; several trades a day allowed; t on daily sums.
CONTROLS: 'no PSP' (same touches, the 2 candles need not be PSP - tests PSP) and 'shifted zones' (AVP zones moved
150-600 pt at random each day - tests AVP). Choose on the first half of the ES years (<= 2023), judge 2024-26 once.
ALIVE = 2024-26 daily t >= 3.0 AND better than both controls.

Needs ES 1-minute data next to NQ (databento/ES.npz). Free: the HistData S&P 500 (SPXUSD) zips ->
    python multi\\histdata_npz.py SPXUSD ES       (paid alternative: python multi\\databento_nq.py --symbol ES --from 2020)
    python dfr\\psp.py
"""
import os, sys, itertools, numpy as np, pandas as pd
import ote_core as K
import tb_pda as TB

TICK, COST, MIN_STOP, EOD = 0.25, 1.0, 8.0, 1305
SIGNALS, WINDOWS, ENTRIES, STOPS, TGTS = ("2psp", "1psp", "2psp+dir"), ("rth", "all"), ("close", "fib"), ("swing", "zone"), ("2R", "3R", "5R", "zone", "15:45")
WIN = {"rth": (186, 255), "all": (72, 255)}                # 5-min bar index (0 = 18:00): 09:30 / 00:00 .. 15:15


def five(s):
    """5-minute O, H, L, C (276 bars) of a session."""
    if "_5" not in s:
        s["_5"] = (s["o"][0::5].astype(float), s["h"].reshape(276, 5).max(1).astype(float),
                   s["l"].reshape(276, 5).min(1).astype(float), s["c"][4::5].astype(float))
    return s["_5"]


BODY = 0.0001                                              # a candle has a colour only if its body >= 0.01% of price


def colour(x):
    body = x[3] - x[0]
    return np.where(np.abs(body) >= BODY * np.abs(x[3]), np.sign(body), 0.0)


def psp_mask(nq, es):
    """True where the NQ and ES 5-min candles close in opposite colours (near-flat candles have no colour: with the
    free HistData S&P 500 index as 'ES', a tiny body could flip colour versus the real futures)."""
    return (colour(nq) * colour(es)) < 0


def zones_of(s, off=0.0):
    return [(n, a + off, b + off) for n, a, b in TB.avp_zones(s)]


def signals(s, e, sig, win, Z, any_candle=False):
    """-> [(bar of the touch, d, zone)] in bar order. any_candle: the PSP condition is dropped (control)."""
    O, H, L, C = five(s); P = psp_mask(five(s), five(e)) if not any_candle else np.ones(276, bool)
    w0, w1 = WIN[win]; w0 = max(w0, 1)
    touch = np.zeros(276, int) - 1                                    # first zone (in Z order) each candle touches
    for q, (n, a, b) in enumerate(Z):
        m = (H >= a) & (L <= b) & (touch < 0)
        touch[m] = q
    out = []
    for j in np.flatnonzero(touch >= 0):
        if j < w0 or j >= w1 or not P[j]: continue
        n, a, b = Z[touch[j]]
        ref = O[j] if not (a <= O[j] <= b) else C[j - 1]
        d = 1 if ref > b else -1 if ref < a else 0
        if d == 0: continue
        if sig in ("2psp", "2psp+dir"):
            if j + 1 >= 276 or not P[j + 1]: continue
            if sig == "2psp+dir" and np.sign(C[j + 1] - O[j + 1]) != d: continue
        out.append((int(j), d, (a, b)))
    return out


def trade(s, j, d, z, Z, sig, entry, stop, tgt):
    """-> (R after cost, exit minute, risk) or None."""
    O, H, L, C = five(s)
    last = j + 1 if sig in ("2psp", "2psp+dir") else j               # last signal candle
    m0 = 5 * (last + 1)                                               # first minute after the signal
    if m0 >= EOD: return None
    ext = min(L[j:last + 1]) if d == 1 else max(H[j:last + 1])
    c = C[last]
    if entry == "close":
        e, f = c, m0
    else:
        e = c - d * 0.618 * abs(c - ext)
        hit = np.flatnonzero(s["l"][m0:EOD] <= e - 2 * TICK) if d == 1 else np.flatnonzero(s["h"][m0:EOD] >= e + 2 * TICK)
        if not len(hit): return None
        f = m0 + int(hit[0])
    base = ext if stop == "swing" else (z[0] if d == 1 else z[1])
    st = base - d * 2 * TICK
    if d * (e - st) < MIN_STOP: st = e - d * MIN_STOP
    risk = abs(e - st)
    if tgt == "15:45": tp = None
    elif tgt == "zone":
        ah = [a for _, a, b in Z if a > e] if d == 1 else [b for _, a, b in Z if b < e]
        tp = (min(ah) if d == 1 else max(ah)) if ah else None
    else: tp = e + d * float(tgt[:-1]) * risk
    pts, xm = K.exit_trade(s, f, d, e, st, tp, EOD)
    return (pts - COST) / risk, xm, risk


def run_day(s, sigs, Z, sig, entry, stop, tgt):
    out, free = [], -1
    for j, d, z in sigs:
        if 5 * j <= free: continue                                    # one position at a time
        r = trade(s, j, d, z, Z, sig, entry, stop, tgt)
        if r: out.append(r[0]); free = r[1]
    return out


def st(rows, a, b):
    x = [(d, r) for d, r in rows if a <= d.year <= b]
    if len(x) < 20: return len(x), np.nan, np.nan, np.nan
    r = np.array([v for _, v in x]); df = pd.Series(r).groupby([d for d, _ in x]).sum()
    return len(r), 100 * float((r > 0).mean()), float(r.mean()), float(df.mean() / df.std(ddof=1) * np.sqrt(len(df)))


if __name__ == "__main__":
    import dfr_zones as DZ
    if not os.path.exists(DZ.DATA + "databento/ES.npz"):
        raise SystemExit("ES data missing. Free: download the HistData SPXUSD zips (see multi\\histdata_npz.py), then  python multi\\histdata_npz.py SPXUSD ES")
    S = DZ.load(); TB.prep(S)
    DZ.SYMBOL = "ES"; E = {str(x["d"].date()): x for x in DZ.load()}
    days = [s for s in S if str(s["d"].date()) in E]
    yrs = sorted({s["d"].year for s in days}); a0 = yrs[0]
    print(f"{len(days)} days with NQ and ES, {a0}-{yrs[-1]}. Choose on {a0}-2023, judge 2024-26.\n")
    rng = np.random.default_rng(11); OFF = {str(s["d"].date()): rng.choice([-1, 1]) * rng.uniform(150, 600) for s in days}
    print("                                       |       REAL choose         |       REAL 2024-26        | NO PSP 24-26  | SHIFTED 24-26")
    print(" signal   win entry stop  target        |    n  win%   avgR    t    |    n  win%   avgR    t    |  avgR    t    |  avgR    t")
    best = None
    for sig, win in itertools.product(SIGNALS, WINDOWS):
        cache = []                                                    # signals once per (signal, window): real, no PSP, shifted
        for s in days:
            e = E[str(s["d"].date())]; Zr = zones_of(s); Zs = zones_of(s, OFF[str(s["d"].date())])
            cache.append((s, Zr, Zs, signals(s, e, sig, win, Zr), signals(s, e, sig, win, Zr, True), signals(s, e, sig, win, Zs)))
        for entry, stop, tgt in itertools.product(ENTRIES, STOPS, TGTS):
            R, Np, Sh = [], [], []
            for s, Zr, Zs, g1, g2, g3 in cache:
                D = s["d"]
                R += [(D, r) for r in run_day(s, g1, Zr, sig, entry, stop, tgt)]
                Np += [(D, r) for r in run_day(s, g2, Zr, sig, entry, stop, tgt)]
                Sh += [(D, r) for r in run_day(s, g3, Zs, sig, entry, stop, tgt)]
            a, b, n, sh = st(R, a0, 2023), st(R, 2024, 2026), st(Np, 2024, 2026), st(Sh, 2024, 2026)
            print(f" {sig:8} {win:3} {entry:5} {stop:5} {tgt:6}       | {a[0]:5d} {a[1]:5.1f} {a[2]:+.3f} {a[3]:5.2f} | {b[0]:5d} {b[1]:5.1f} {b[2]:+.3f} {b[3]:5.2f} |"
                  f" {n[2]:+.3f} {n[3]:5.2f} | {sh[2]:+.3f} {sh[3]:5.2f}", flush=True)
            if a[0] >= 100 and not np.isnan(a[3]) and (best is None or a[3] > best[0][3]): best = (a, b, n, sh, (sig, win, entry, stop, tgt))
    if best is None: raise SystemExit("\nno setting has 100 trades in the choose years")
    a, b, n, sh, key = best
    alive = b[3] >= 3.0 and b[2] > n[2] and b[2] > sh[2]
    print(f"\nCHOSEN on {a0}-2023: signal {key[0]}, window {key[1]}, entry {key[2]}, stop {key[3]}, target {key[4]} (t {a[3]:.2f})")
    print(f"JUDGED on 2024-26: {b[0]} trades, win {b[1]:.1f}%, {b[2]:+.3f}R, t {b[3]:.2f} | no PSP {n[2]:+.3f}R | shifted zones {sh[2]:+.3f}R")
    print("VERDICT: " + ("ALIVE - next step paper trading" if alive else "DEAD"))
