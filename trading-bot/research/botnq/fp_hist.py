"""BOT NQ fingerprint bot on the full history - does the STYLE have an edge, whatever his exact code is?
Rule fixed in advance from the 21 trades (no tuning on history):
  windows  05:45-07:10 and 09:30-12:30 New York, max 1 trade per window (his ~2 a day)
  trigger  a 2-minute bar breaks the prior-N-minute high (long) / low (short) - fresh (the bar before did not)
  filters  'trend' = 1H last MSS + session (vs 18:00 open) + week (vs close 5 sessions back) all point the trade's way
  entry    the 2m bar's close;  exit  +TP before -SL (1m bars, both in one bar = loss), else close after 60 min
TP / SL scale with price (TP 15 pts at NQ 27,000 = 0.0556%), cost 0.5 pt per trade.
Placebo: the same windows and trade count, random entry minute and random side -> how often luck matches the result.
    python botnq\\fp_hist.py          (~3-6 min)   -> botnq\\fp_hist_results.txt   then git add / commit / push
"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dfr"))
H = os.path.dirname(os.path.abspath(__file__))
WIN = ((5 * 60 + 45, 7 * 60 + 10), (9 * 60 + 30, 12 * 60 + 30))
j_of = lambda ny: ny + 360                                   # session minute (18:00 = 0)
COST, REF = 0.5, 27000.0
PLACEBO_P = 1.0


def bias_1h(S):
    """1H last-MSS state per session per hour (state after the last COMPLETED hour), 23 hours per session."""
    h = np.concatenate([s["h"].reshape(23, 60).max(1) for s in S]); l = np.concatenate([s["l"].reshape(23, 60).min(1) for s in S])
    o = np.concatenate([s["o"].reshape(23, 60)[:, 0] for s in S]); c = np.concatenate([s["c"].reshape(23, 60)[:, -1] for s in S])
    bt, bb = np.maximum(o, c), np.minimum(o, c); st = np.zeros(len(h), np.int8); last, sh, sl = 0, -1, -1
    for k in range(len(h)):
        j = k - 3
        if j >= 2:
            if h[j] > h[j - 2:j].max() and h[j] >= h[j + 1:j + 3].max(): sh = j
            if l[j] < l[j - 2:j].min() and l[j] <= l[j + 1:j + 3].min(): sl = j
        if k >= 1:
            if sh >= 0 and k - sh <= 40 and bt[k] > h[sh] and bt[k - 1] <= h[sh]: last = 1
            if sl >= 0 and k - sl <= 40 and bb[k] < l[sl] and bb[k - 1] >= l[sl]: last = -1
        st[k] = last
    return st.reshape(len(S), 23)                            # st[i, q] = state after hour q of session i closed


def run(S, B, N=30, trend=True, slm=2.0, rng=None):
    out = []
    for i, s in enumerate(S):
        if i < 5: continue
        h, l, c, o = s["h"], s["l"], s["c"], s["o"]; so = o[0]; c5 = S[i - 5]["c"][-1]
        tp = 15.0 * c[700] / REF; sl = slm * tp
        for a, b in WIN:
            ja, jb = j_of(a), j_of(b)
            if rng is not None:                              # placebo: one random minute and side per window
                if rng.random() > PLACEBO_P: continue
                k = int(rng.integers(ja, jb)) ; sd = int(rng.choice([-1, 1])); e = c[k]; cand = [(k, sd, e)]
            else:
                cand = []; prev = {1: False, -1: False}
                for k in range(ja + 1 if (ja + 1) % 2 else ja + 2, jb, 2):          # k = last minute of a 2m bar
                    bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k])
                    rh, rl = h[k - 1 - N:k - 1].max(), l[k - 1 - N:k - 1].min()
                    for sd in (1, -1):
                        br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                        if not fr: continue
                        if trend:
                            q = (k + 1) // 60 - 1
                            if q < 0 or B[i, q] != sd or np.sign(c[k] - so) != sd or np.sign(c[k] - c5) != sd: continue
                        cand.append((k, sd, c[k]))
                    if cand: break
            for k, sd, e in cand[:1]:
                r = None
                for m in range(k + 1, min(k + 61, 1380)):
                    up, dn = ((h[m] - e), (e - l[m])) if sd == 1 else ((e - l[m]), (h[m] - e))
                    if dn >= sl: r = -sl; break
                    if up >= tp: r = tp; break
                if r is None: r = (c[min(k + 60, 1379)] - e) * sd
                out.append((s["d"], sd, (r - COST) / tp))                  # result in units of TP (1.0 = a full win)
    return pd.DataFrame(out, columns=["d", "side", "R"])


def summ(D):
    if not len(D): return "no trades"
    r = D.R.values; t = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 1 else 0
    return f"{len(r):5d} trades | win {np.mean(r > 0):5.1%} | avg {r.mean():+.3f} TP | t {t:+5.2f}"


if __name__ == "__main__":
    from dfr_zones import load, SYMBOL
    S = load(); B = bias_1h(S); L = [f"BOT NQ fingerprint bot - {SYMBOL}, {S[0]['d'].date()} -> {S[-1]['d'].date()}, {len(S)} sessions", ""]
    best = None
    for N in (30, 60):
        for trend in (True, False):
            for slm in (1.0, 2.0, 4.0):
                D = run(S, B, N, trend, slm); line = f"N{N} trend={'on ' if trend else 'off'} SL={slm:.0f}xTP: {summ(D)}"
                L.append(line); print(line)
                if trend and N == 30 and slm == 2.0: best = (D, N, trend, slm)
    k0 = len(L); D, N, trend, slm = best; D["y"] = pd.to_datetime(D.d).dt.year
    L += ["", f"by year (N{N} trend on SL 2xTP):"] + [f"  {y}: {summ(g)}" for y, g in D.groupby("y")]
    frac = len(D) / (len(S) * 2); globals()["PLACEBO_P"] = frac; rng = np.random.default_rng(7); ge = 0; means = []
    for _ in range(200):
        P = run(S, B, N, False, slm, rng); means.append(P.R.mean()); ge += P.R.mean() >= D.R.mean()
    L += ["", f"placebo (random minute + side, same windows, ~same count, 200 runs): mean {np.mean(means):+.3f} TP, "
              f"p(luck >= real) = {ge / 200:.3f}"]
    open(os.path.join(H, "fp_hist_results.txt" if SYMBOL == "NQ" else f"fp_hist_results_{SYMBOL}.txt"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[k0:]))
