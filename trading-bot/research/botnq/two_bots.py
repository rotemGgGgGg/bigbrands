"""TWO BOTS - he runs two alerts ("BOT NY", "BOT NY 1"), so his 21 trades may come from TWO rules, not one.
Rule = AND of up to 4 features of mimic_factory (+ 2/3/5-minute bar closes, 3m / 5m breaks); it fires on the minute the
condition BECOMES true (a mechanical alert). Every pair of rules is scored together: his trades hit by either one
(right side, +-3 min, +-12 pts), at a total signal rate per day.
Honesty: the same search on 200 fake lists (his days and sides, times moved 45-180 min), for single rules and for pairs;
and a hold-out: the pair is chosen on one half of his trades and scored on the other half, next to the fakes' hold-out.
    python botnq/two_bots.py        -> botnq/two_bots.md         (~20 s)
    python botnq/two_bots.py hard   -> botnq/two_bots_hard.md    harder fakes: moved to ANOTHER fresh 30-min break of the same
                                       day, side and window (morning / after 09:30) - is it HIS break, or any break?
    add  exact   -> trades_exact.csv (25 pixel-exact bars): a hit = the rule fires inside his bar or the minute before, price ignored"""
import os, sys, time, itertools, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import mimic_factory as MF
EXACT = "exact" in sys.argv
if EXACT: os.environ["MF_TRADES"] = "trades_exact.csv"
HARD = "hard" in sys.argv; NF = 200; CAPS = (2, 3, 4); TOP = 2500; OUT = []; t0 = time.time()
def say(x=""): print(x, flush=True); OUT.append(x)
base = MF.features
def more(X, E):
    F = base(X, E); nym = X.index.hour * 60 + X.index.minute
    for w in (2, 3, 5): z = (nym % w) == w - 1; F[f"close{w}m"] = np.stack([z, z], 1)
    for w in (3, 5):
        B = X.resample(f"{w}min").agg({"h": "max", "l": "min", "c": "last"}).dropna(); pos = X.index.get_indexer(B.index + pd.Timedelta(minutes=w - 1)); ok = pos >= 0
        for N in (30, 60):
            hi, lo = B.h.shift(1).rolling(N // w).max(), B.l.shift(1).rolling(N // w).min()
            for nm, u, d in (("brk", B.h > hi, B.l < lo), ("cbrk", B.c > hi, B.c < lo)):
                a = np.zeros((len(X), 2), bool); a[pos[ok], 0] = u.values[ok]; a[pos[ok], 1] = d.values[ok]; F[f"{nm}{w}m{N}"] = a
    return F
MF.features = more
X, T, days, names, Fm, ev = MF.build(); nd = len(days); nt = len(T); n, nf = Fm.shape
new = np.r_[True, (ev.day.values[1:] != ev.day.values[:-1]) | (ev.side.values[1:] != ev.side.values[:-1])]
Fp = np.r_[np.zeros((1, nf), bool), Fm[:-1]]; Fp[new] = False
def pack(A):
    p = np.packbits(A, axis=0, bitorder="little"); p = np.r_[p, np.zeros((-len(p) % 8, A.shape[1]), np.uint8)]
    return np.ascontiguousarray(p.T).view(np.uint64)
PF, PP = pack(Fm), pack(Fp)

# trade lists: real + fakes -> a 21-bit code per event
BRK = Fm[:, names.index("fresh2m30")]; rng = np.random.default_rng(23); pxat = {(d, m): p for d, m, p in zip(ev.day.values, ev.nym.values, ev.px.values)}
if EXACT:
    T["epx"] = 0.0
    def hm(ev, T):
        Z = np.zeros((len(ev), len(T)), np.float32); mn = lambda s: int(s[:2]) * 60 + int(s[3:]) - 420
        for j, t in enumerate(T.itertuples()): Z[:, j] = (ev.day.values == t.date) & (ev.side.values == (1 if t.side == "long" else -1)) & (ev.nym.values >= mn(t.t0) - 1) & (ev.nym.values <= mn(t.t1))
        return Z
    MF.hit_matrix = hm
def fake():
    Q = T.copy(); Q["epx"] = Q.epx.astype(float); mn = lambda s: int(s[:2]) * 60 + int(s[3:]); fm = lambda v: f"{v//60:02d}:{v%60:02d}"
    for i, t in T.iterrows():
        a, dur = mn(t.t0), mn(t.t1) - mn(t.t0)
        while not HARD:
            b = a + int(rng.choice([-1, 1]) * rng.integers(45, 181))
            if (t.date, b - 420) in pxat and 240 <= b - 420 < 780 - dur: break
        if HARD:
            d = 1 if t.side == "long" else -1; w = ev.nym.values < 540; near = np.abs(ev.nym.values - (a - 420))
            z = BRK & (ev.day.values == t.date) & (ev.side.values == d) & (near > 6)
            z2 = z & (w == (a - 420 < 540)); z = z2 if z2.any() else z
            b = int(rng.choice(ev.nym.values[z])) + 420 if z.any() else a
        Q.loc[i, ["t0", "t1", "epx"]] = [fm(b), fm(b + dur), float(pxat[t.date, b - 420])]
    return Q
bits = (1 << np.arange(nt)).astype(np.int64)
code = np.stack([(MF.hit_matrix(ev, q) > 0) @ bits for q in [T] + [fake() for _ in range(NF)]], 1).astype(np.int32)

combos = [np.array(list(itertools.combinations(range(nf), k)), np.int16) for k in (1, 2, 3, 4)]; nr = sum(map(len, combos))
def work(C):
    m, p = PF[C[:, 0]].copy(), PP[C[:, 0]].copy()
    for j in range(1, C.shape[1]): m &= PF[C[:, j]]; p &= PP[C[:, j]]
    m &= ~p; cnt = np.bitwise_count(m).sum(1); ok = np.flatnonzero((cnt >= 3) & (cnt <= CAPS[-1] * nd))
    if not len(ok): return None
    r, e = np.nonzero(np.unpackbits(m[ok].view(np.uint8), axis=1, bitorder="little")); st = np.flatnonzero(np.r_[True, r[1:] != r[:-1]])
    msk = np.bitwise_or.reduceat(code[e], st, axis=0); good = np.bitwise_count(msk).max(1) >= 2
    full = np.full((good.sum(), 4), -1, np.int16); full[:, :C.shape[1]] = C[ok][good]
    return msk[good], cnt[ok][good].astype(np.int32), full
with ThreadPoolExecutor(12) as ex: R = [r for r in ex.map(work, [c[a:a+4000] for c in combos for a in range(0, len(c), 4000)]) if r]
M = np.concatenate([r[0] for r in R]); N = np.concatenate([r[1] for r in R]); C = np.concatenate([r[2] for r in R]); del R
say(f"TWO BOTS | {nt} trades, {nd} days | {nf} features, {nr:,} rules, {len(N):,} fire 3+ times and <= {CAPS[-1]} a day | {NF} fake lists | {time.time()-t0:.0f} s")
pc = np.bitwise_count
half = np.array([i % 2 == 0 for i in range(nt)]); order = (T.date <= "2026-11-20").values
SPL = {"early -> late": order, "late -> early": ~order, "even -> odd": half, "odd -> even": ~half}; S = {k: int(bits[v].sum()) for k, v in SPL.items()}
def one(k):
    m = M[:, k]; o = np.lexsort((N, m)); u = o[np.r_[True, m[o][1:] != m[o][:-1]]]; res = {}
    def pair(sel, cap):
        v = m[u] & sel; s = pc(v) - .05 * N[u]; i = u[np.argsort(-s, kind="stable")[:TOP]]; a = m[i]; U = a[:, None] | a[None]; ok = (N[i][:, None] + N[i][None]) <= cap * nd
        sc = np.where(ok, pc(U & sel).astype(np.int16), -1); b = sc.max(); w = np.argwhere(sc == b); return int(b), i, U, w
    for cap in CAPS:
        z = N <= cap * nd; res["single", cap] = int(pc(m[z]).max()); b, i, U, w = pair(-1, cap); res["pair", cap] = b
        if k == 0:
            w = w[w[:, 0] <= w[:, 1]]; res["ex", cap] = [(tuple(C[i[x]]), tuple(C[i[y]]), int(N[i[x]]), int(N[i[y]])) for x, y in w[:4]]
    for nm, sel in S.items():
        b, i, U, w = pair(sel, 3); res["ho", nm] = (b, float(pc(U[w[:, 0], w[:, 1]] & ~sel & ((1 << nt) - 1)).mean()))
    return res
with ThreadPoolExecutor(8) as ex: Z = list(ex.map(one, range(NF + 1)))
say(f"\n## his trades hit (of {nt}): real list vs fake lists")
for kind in ("single", "pair"):
    for cap in CAPS:
        r = Z[0][kind, cap]; f = np.array([z[kind, cap] for z in Z[1:]])
        say(f"   {kind:6s} <= {cap}/day: real {r:2d} | fakes median {np.median(f):.0f}, 95th {np.percentile(f,95):.0f}, max {f.max()} | fakes >= real {np.mean(f>=r):.1%}")
say("\n## best pairs on all trades")
nm = lambda c: " + ".join(names[x] for x in c if x >= 0)
for cap in CAPS:
    for a, b, x, y in Z[0]["ex", cap]: say(f"   <= {cap}/day | A ({x/nd:.1f}/day): {nm(a)}  ||  B ({y/nd:.1f}/day): {nm(b)}")
say("\n## HOLD-OUT (pair chosen on one part, <= 3/day, mean over all tied best pairs; scored on the other part)")
tot = np.zeros(NF + 1)
for k, sel in SPL.items():
    r = Z[0]["ho", k]; f = np.array([z["ho", k][1] for z in Z[1:]]); tot += [z["ho", k][1] for z in Z]
    say(f"   {k:14s}: chosen {r[0]}/{sel.sum()} | unseen {r[1]:.2f}/{(~sel).sum()} | fakes unseen mean {f.mean():.2f}, 95th {np.percentile(f,95):.2f} | fakes >= real {np.mean(f>=r[1]):.0%}")
say(f"   all four together: real {tot[0]:.2f} | fakes mean {tot[1:].mean():.2f}, 95th {np.percentile(tot[1:],95):.2f} | fakes >= real {np.mean(tot[1:]>=tot[0]):.1%}")
say(f"\ndone in {time.time()-t0:.0f} s"); open(os.path.join(H, "two_bots" + "_exact" * EXACT + "_hard" * HARD + ".md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")
