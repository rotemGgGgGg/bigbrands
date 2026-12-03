"""BOT NQ - candidate bot rule + scorer (the loop's workbench). Everything causal, 1-minute NQ, New York time.

Rule (parameters in P):
  windows  - only inside these NY windows (minutes from midnight)
  bias     - direction of the last MSS (body close beyond the last fractal swing) on bias_tf bars, closed before now
  trigger  - the minute breaks the prior-N-minute high (long) / low (short) in the bias direction
  pick     - which qualifying break of the window to take: 1 = first, 2 = second, 0 = every one
  max_win  - trades per window
  entry    - 'level' (stop order at the broken high/low) or 'close' (the minute's close)
Score vs his trades (trades_fixed.csv): HIT = right side, within 3 min of his window, within 12 pts of his price.
EXTRA = signals that match none of his trades. p = random twins (same count per day, random minutes / sides).
    python botnq/bot_rule.py
"""
import os, json, itertools, numpy as np, pandas as pd
from charts import load, agg

H = os.path.dirname(os.path.abspath(__file__))
P0 = dict(windows=((330, 450), (565, 755)), bias_tf="1h", N=30, pick=2, max_win=1, entry="level")


def mss_dir(B):
    h, l, o, c = B.h.values, B.l.values, B.o.values, B.c.values; last = 0
    for k in range(5, len(B)):
        sh = [j for j in range(max(2, k - 40), k - 2) if h[j] > max(h[j - 2:j]) and h[j] >= max(h[j + 1:j + 3])]
        sl = [j for j in range(max(2, k - 40), k - 2) if l[j] < min(l[j - 2:j]) and l[j] <= min(l[j + 1:j + 3])]
        if sh and max(o[k], c[k]) > h[sh[-1]] and max(o[k - 1], c[k - 1]) <= h[sh[-1]]: last = 1
        if sl and min(o[k], c[k]) < l[sl[-1]] and min(o[k - 1], c[k - 1]) >= l[sl[-1]]: last = -1
    return last


_bias = {}
def bias_at(X, t, tf):
    key = (t.floor(tf), tf)                                   # constant inside one bias bar
    if key not in _bias:
        look = {"15min": "2D", "1h": "6D", "4h": "20D"}[tf]
        B = agg(X[(X.index >= key[0] - pd.Timedelta(look)) & (X.index < key[0])], tf, "2h" if tf == "4h" else "0min")
        _bias[key] = mss_dir(B)
    return _bias[key]


def signals(X, day, P):
    """-> list of (Israel minute-of-day, price, side) for one session date."""
    d0 = pd.Timestamp(day); out = []
    hi = X.h.rolling(P["N"]).max().shift(1); lo = X.l.rolling(P["N"]).min().shift(1)
    for a, b in P["windows"]:
        W = X[(X.index >= d0 + pd.Timedelta(minutes=a)) & (X.index < d0 + pd.Timedelta(minutes=b))]
        k = 0; taken = 0; prev = {1: False, -1: False}
        for t, r in W.iterrows():
            for s in (1, -1):
                lvl = hi.get(t) if s == 1 else lo.get(t)
                br = (r.h > lvl) if s == 1 else (r.l < lvl)
                fresh = br and not prev[s]; prev[s] = br
                if not fresh: continue
                if P["bias_tf"] and bias_at(X, t, P["bias_tf"]) != s: continue
                k += 1
                if (P["pick"] and k != P["pick"]) or taken >= P["max_win"]: continue
                if P["entry"] == "fvg":                                  # limit at the newest 1m gap of the breaking leg
                    L = X[(X.index > t - pd.Timedelta("10min")) & (X.index <= t)]
                    hh, ll = L.h.values, L.l.values; g = None
                    for m in range(len(L) - 1, 1, -1):
                        if s == 1 and ll[m] > hh[m - 2]: g = ll[m]; break
                        if s == -1 and hh[m] < ll[m - 2]: g = hh[m]; break
                    if g is None: continue
                    F = X[(X.index > t) & (X.index <= t + pd.Timedelta(minutes=P.get("wait", 10)))]
                    f = F[(F.l <= g)] if s == 1 else F[(F.h >= g)]
                    if not len(f): continue
                    t2 = f.index[0]; px = g
                else:
                    t2 = t; px = (lvl + 0.25 * s) if P["entry"] == "level" else r.c
                il = (t2.hour + 7) * 60 + t2.minute; out.append((il, float(px), s)); taken += 1
    return out


def score(S, T, Xd, reps=300, seed=1):
    def hits(S):
        n = 0; used = 0
        for t in T.itertuples():
            d = 1 if t.side == "long" else -1; a = int(t.t0[:2]) * 60 + int(t.t0[3:]) - 3; b = int(t.t1[:2]) * 60 + int(t.t1[3:]) + 3
            if any(s[2] == d and a <= s[0] <= b and abs(s[1] - t.epx) <= 12 for s in S.get(t.date, [])): n += 1
        return n
    h = hits(S); n = sum(len(v) for v in S.values()); rng = np.random.default_rng(seed); ge = 0
    for _ in range(reps):
        R = {}
        for d, v in S.items():
            if not v: continue
            x = Xd[d]; pick = rng.choice(len(x), size=min(len(v), len(x)), replace=False)
            R[d] = [(int(x.index[j]), float(x.c.values[j]), int(rng.choice([-1, 1]))) for j in pick]
        ge += hits(R) >= h
    return h, n, ge / reps


def day_frames(X, days):
    """per day: Israel minute -> close, 04:00-16:00 NY (the twins' universe)."""
    out = {}
    for d in days:
        d0 = pd.Timestamp(d); x = X[(X.index >= d0 + pd.Timedelta("4h")) & (X.index < d0 + pd.Timedelta("16h"))]
        out[d] = pd.DataFrame({"c": x.c.values}, index=[(t.hour + 7) * 60 + t.minute for t in x.index])
    return out


if __name__ == "__main__":
    X = load(); T = pd.read_csv(os.path.join(H, "trades_fixed.csv")); days = sorted(T.date.unique()); Xd = day_frames(X, days)
    S = {d: signals(X, d, P0) for d in days}; h, n, p = score(S, T, Xd)
    print(f"P0 {P0}\n  hits {h}/{len(T)} | signals {n} on {len(days)} days ({n / len(days):.1f}/day) | extras {n - h} | p {p:.3f}")


def signals_pb(X, day, P):
    """Loop #3: break, then the FIRST 1m (or P['tf']) FVG that forms after it within P['form'] min; limit at its
    near edge ('near') or middle ('mid'); filled within P['wait'] min of the gap's 3rd bar."""
    d0 = pd.Timestamp(day); out = []; tf = P.get("tf", 1)
    hi = X.h.rolling(P["N"]).max().shift(1); lo = X.l.rolling(P["N"]).min().shift(1)
    for a, b in P["windows"]:
        W = X[(X.index >= d0 + pd.Timedelta(minutes=a)) & (X.index < d0 + pd.Timedelta(minutes=b))]
        prev = {1: False, -1: False}; busy = W.index[0] if len(W) else None; taken = 0; k = 0
        for t, r in W.iterrows():
            for s in (1, -1):
                br = (r.h > hi.get(t)) if s == 1 else (r.l < lo.get(t)); fresh = br and not prev[s]; prev[s] = br
                if not fresh or t < busy: continue
                if P["bias_tf"] and bias_at(X, t, P["bias_tf"]) != s: continue
                k += 1
                if (P["pick"] and k != P["pick"]) or taken >= P["max_win"]: continue
                Y = X[(X.index > t - pd.Timedelta(minutes=3 * tf)) & (X.index <= t + pd.Timedelta(minutes=P["form"]))]
                if tf > 1: Y = agg(Y, f"{tf}min")
                hh, ll, ix = Y.h.values, Y.l.values, Y.index
                g = None
                for m in range(2, len(Y)):
                    if ix[m] < t - pd.Timedelta(minutes=tf): continue
                    if s == 1 and ll[m] > hh[m - 2]: g = (ix[m] + pd.Timedelta(minutes=tf - 1), hh[m - 2], ll[m]); break
                    if s == -1 and hh[m] < ll[m - 2]: g = (ix[m] + pd.Timedelta(minutes=tf - 1), hh[m], ll[m - 2]); break
                if g is None: continue
                e = (g[2] if s == 1 else g[1]) if P["edge"] == "near" else (g[1] + g[2]) / 2
                F = X[(X.index > g[0]) & (X.index <= g[0] + pd.Timedelta(minutes=P["wait"]))]
                f = F[F.l <= e] if s == 1 else F[F.h >= e]
                if not len(f): continue
                t2 = f.index[0]; out.append(((t2.hour + 7) * 60 + t2.minute, float(e), s)); taken += 1; busy = t2
    return out


def signals_gap(X, day, P):
    """Loop #4: every fresh 1m FVG (gap >= P['G'] pts) whose first touch comes within P['W'] min -> entry at its near
    edge, the gap's direction. Filters: bias (P['bias_tf']), a fresh P['N']-min range break the same way in the last
    P['K'] min (P['K'] = 0 -> no break filter)."""
    d0 = pd.Timestamp(day); out = []
    hi = X.h.rolling(P["N"]).max().shift(1); lo = X.l.rolling(P["N"]).min().shift(1)
    for a, b in P["windows"]:
        W = X[(X.index >= d0 + pd.Timedelta(minutes=a - 3)) & (X.index < d0 + pd.Timedelta(minutes=b))]
        h, l, ix = W.h.values, W.l.values, W.index; ub = (W.h > hi.reindex(ix)).values; db = (W.l < lo.reindex(ix)).values
        for m in range(2, len(W)):
            for s in (1, -1):
                if s == 1 and l[m] - h[m - 2] >= P["G"]: e = l[m]
                elif s == -1 and l[m - 2] - h[m] >= P["G"]: e = h[m]
                else: continue
                if P["K"]:
                    br = ub if s == 1 else db
                    if not br[max(0, m - P["K"]):m + 1].any(): continue
                if P["bias_tf"] and bias_at(X, ix[m], P["bias_tf"]) != s: continue
                F = W.iloc[m + 1:m + 1 + P["W"]]
                f = F[F.l <= e] if s == 1 else F[F.h >= e]
                if len(f): t2 = f.index[0]; out.append(((t2.hour + 7) * 60 + t2.minute, float(e), s))
    return out
