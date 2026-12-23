"""MIMIC FACTORY - search hundreds of millions of rules for the one closest to Eliav's 21 published trades.
Not "the best strategy": the rule whose signals land on HIS trades (same side, within 3 min of his window, within 12 pts
of his price) with as few other signals as possible (his bot: ~2-3 a day).

Events: every minute 04:00-13:00 New York x long / short on his 12 trading days (1-minute NQ + ES, botnq/*.csv).
Features (side-aware, all known at the minute's close): range breaks (5-90 min, fresh, on 1 / 2-minute bars, recent),
market structure (MSS direction on 1m / 5m / 15m / 1H / 4H), day / week / 09:30 / VWAP side, ES breaks and ES
structure, momentum, big range / volume bars, 1-minute gaps, pullbacks, time windows.
Rule = AND of up to K features (MF_K, default 4 here; 5 overnight). Every rule is scored with one matrix product.
Then the best rules get his selection: first signal per window / max 2 a day / 15-minute cooldown.
Honesty:
  FAKE LISTS  the same factory on 20 fake trade lists (his days and sides, times moved 45-180 min at random, price = that
              minute's close). The real list must beat 95 % of them, or the "match" is what any list would get.
  UNSEEN      the rule is chosen on his trades of 16-20 Nov (11) and then scored on 23 Nov - 2 Dec (10).
    python botnq/mimic_factory.py      -> botnq/mimic_factory.md (+ mimic_top.csv)"""
import os, sys, time, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__))
K = int(os.environ.get("MF_K", 4)); NFAKE = int(os.environ.get("MF_FAKE", 20)); FAKE_K = int(os.environ.get("MF_FAKE_K", min(K, 3)))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def load(prefix=""):
    out = []
    for f in (f"nov_full_1m{prefix}.csv", f"recent_1m{prefix}.csv", f"recent_all_1m{prefix}.csv"):
        D = pd.read_csv(os.path.join(H, f)); h = D.ny.str[:2].astype(int)
        t = pd.to_datetime(D.date) + pd.to_timedelta(h, unit="h") + pd.to_timedelta(D.ny.str[3:].astype(int), unit="m")
        if "full" in f or "_all_" in f: t = t.where(h < 18, t - pd.Timedelta(days=1))
        out.append(D.assign(t=t).set_index("t")[["o", "h", "l", "c", "v"]])
    X = pd.concat(out).sort_index(); return X[~X.index.duplicated()].astype(float)


def mss_series(B):
    """running direction of the last market-structure shift (body close beyond the last 2-bar fractal swing) per bar."""
    h, l, o, c = B.h.values, B.l.values, B.o.values, B.c.values; n = len(B); out = np.zeros(n, np.int8); last = 0; sh = sl = None
    for k in range(4, n):
        j = k - 2
        if h[j] > max(h[j - 2:j]) and h[j] >= max(h[j + 1:j + 3]): sh = h[j]
        if l[j] < min(l[j - 2:j]) and l[j] <= min(l[j + 1:j + 3]): sl = l[j]
        if sh is not None and max(o[k], c[k]) > sh and max(o[k - 1], c[k - 1]) <= sh: last = 1
        if sl is not None and min(o[k], c[k]) < sl and min(o[k - 1], c[k - 1]) >= sl: last = -1
        out[k] = last
    return out


def tf_map(X, rule):
    """MSS of closed bars of timeframe `rule`, mapped to every minute (the last bar that CLOSED by that minute's close)."""
    B = X.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    m = pd.Series(mss_series(B), index=B.index + pd.Timedelta(rule) - pd.Timedelta("1min"))   # bar is known at its last minute
    return m.reindex(X.index, method="ffill").fillna(0).values


def features(X, E):
    """-> dict name -> (n_minutes, 2) bool [long, short] on the minute grid of X."""
    o, h, l, c, v = (X[k].values for k in "ohlcv"); n = len(X); F = {}
    idx = X.index; nym = idx.hour * 60 + idx.minute; sess = (idx + pd.Timedelta(hours=6)).normalize()
    def both(up, dn): return np.stack([up, dn], 1)
    def rmax(a, w): return pd.Series(a).shift(1).rolling(w, min_periods=w).max().values
    def rmin(a, w): return pd.Series(a).shift(1).rolling(w, min_periods=w).min().values
    for N in (5, 10, 15, 30, 60, 90):
        hi, lo = rmax(h, N), rmin(l, N); up, dn = h > hi, l < lo
        F[f"brk{N}"] = both(up, dn); F[f"fresh{N}"] = both(up & ~np.r_[False, up[:-1]], dn & ~np.r_[False, dn[:-1]])
        F[f"cbrk{N}"] = both(c > hi, c < lo)
        rec_u = pd.Series(F[f"fresh{N}"][:, 0]).rolling(15, min_periods=1).max().values > 0
        rec_d = pd.Series(F[f"fresh{N}"][:, 1]).rolling(15, min_periods=1).max().values > 0
        F[f"rec{N}_15m"] = both(rec_u, rec_d)
    # 2-minute bars: a fresh break of the prior 30 / 60 minutes, true only on the 2-minute bar's closing minute
    B2 = X.resample("2min", label="left", closed="left").agg({"h": "max", "l": "min", "c": "last"}).dropna()
    for N in (30, 60):
        w = N // 2; hi, lo = B2.h.shift(1).rolling(w).max(), B2.l.shift(1).rolling(w).min()
        up, dn = (B2.h > hi).values, (B2.l < lo).values; fu = up & ~np.r_[False, up[:-1]]; fd = dn & ~np.r_[False, dn[:-1]]
        at = pd.Index(B2.index + pd.Timedelta("1min")); pos = X.index.get_indexer(at); ok = pos >= 0
        a = np.zeros((n, 2), bool); a[pos[ok], 0] = fu[ok]; a[pos[ok], 1] = fd[ok]; F[f"fresh2m{N}"] = a
    for nm, rule in (("mss1m", None), ("mss5m", "5min"), ("mss15m", "15min"), ("mss1h", "1h"), ("mss4h", "4h")):
        s = mss_series(X) if rule is None else tf_map(X, rule); F[nm] = both(s == 1, s == -1)
    o18 = pd.Series(o).groupby(sess).transform("first").values; F["day"] = both(c > o18, c < o18)
    cl = pd.Series(c).groupby(sess).transform("last"); dclose = pd.Series(cl.groupby(sess).first()); prevw = dclose.shift(5).reindex(sess).values
    F["week"] = both(c > prevw, c < prevw)
    prevd = dclose.shift(1).reindex(sess).values; F["yclose"] = both(c > prevd, c < prevd)
    o930 = pd.Series(np.where(nym == 570, o, np.nan)).groupby(sess).transform(lambda s: s.ffill()).values
    F["o930"] = both(c > o930, c < o930)
    tp = (h + l + c) / 3; vw = (pd.Series(tp * v).groupby(sess).cumsum() / pd.Series(v).groupby(sess).cumsum().replace(0, np.nan)).values
    F["vwap"] = both(c > vw, c < vw); sl_ = vw - pd.Series(vw).shift(30).values; F["vwslope"] = both(sl_ > 0, sl_ < 0)
    r10 = c - pd.Series(c).shift(10).values; F["mom10"] = both(r10 > 0, r10 < 0)
    atr = pd.Series(h - l).rolling(20).mean().values; F["mom10big"] = both(r10 > 2 * atr, r10 < -2 * atr)
    F["candle"] = both(c > o, c < o); F["bigbar"] = both((h - l > 2 * atr) & (c > o), (h - l > 2 * atr) & (c < o))
    va = pd.Series(v).rolling(20).mean().values; F["bigvol"] = both((v > 2 * va) & (c > o), (v > 2 * va) & (c < o))
    hp2, lp2 = np.r_[np.nan, np.nan, h[:-2]], np.r_[np.nan, np.nan, l[:-2]]
    gu, gd = l > hp2, h < lp2; F["gap1m"] = both(pd.Series(gu).rolling(3, min_periods=1).max().values > 0, pd.Series(gd).rolling(3, min_periods=1).max().values > 0)
    F["pullback"] = both(F["rec30_15m"][:, 0] & (c < o), F["rec30_15m"][:, 1] & (c > o))
    near = np.abs(c / 100 - np.round(c / 100)) * 100 <= 10; F["round100"] = both(near, near)
    for nm, (a, b) in (("winA", (345, 430)), ("winB", (570, 750)), ("ny_am", (570, 690)), ("pre", (240, 570))):
        w = (nym >= a) & (nym < b); F[nm] = both(w, w)
    for hh in range(4, 13): w = (nym >= hh * 60) & (nym < hh * 60 + 60); F[f"h{hh:02d}"] = both(w, w)
    # ES
    Ee = E.reindex(X.index).ffill(); eh, el = Ee.h.values, Ee.l.values
    for N in (15, 30):
        up, dn = eh > rmax(eh, N), el < rmin(el, N)
        F[f"es_brk{N}"] = both(pd.Series(up).rolling(3, min_periods=1).max().values > 0, pd.Series(dn).rolling(3, min_periods=1).max().values > 0)
    s = tf_map(E, "15min"); s = pd.Series(s, index=E.index).reindex(X.index, method="ffill").fillna(0).values; F["es_mss15"] = both(s == 1, s == -1)
    eo18 = pd.Series(Ee.o.values).groupby(sess).transform("first").values; nqr = c / o18 - 1; esr = Ee.c.values / eo18 - 1
    F["nq_leads"] = both(nqr > esr, nqr < esr)
    return {k: np.nan_to_num(a.astype(bool)) for k, a in F.items()}


def build():
    X, E = load(), load("_ES"); T = pd.read_csv(os.path.join(H, os.environ.get("MF_TRADES", "trades_fixed.csv")))
    days = sorted(T.date.unique()); F = features(X, E); names = sorted(F)
    idx = X.index; nym = idx.hour * 60 + idx.minute; dd = idx.normalize().strftime("%Y-%m-%d")
    keep = np.flatnonzero(np.isin(dd, days) & (nym >= 240) & (nym < 780))
    ev_t = np.r_[keep, keep]; ev_side = np.r_[np.ones(len(keep), int), -np.ones(len(keep), int)]
    Fm = np.stack([np.r_[F[k][keep, 0], F[k][keep, 1]] for k in names], 1)              # events x features
    ev = pd.DataFrame({"day": dd[ev_t], "nym": nym[ev_t], "side": ev_side, "px": X.c.values[ev_t]})
    return X, T, days, names, Fm, ev


def hit_matrix(ev, T):
    Hm = np.zeros((len(ev), len(T)), np.float32)
    for j, t in enumerate(T.itertuples()):
        a = (int(t.t0[:2]) * 60 + int(t.t0[3:]) - 420) - 3; b = (int(t.t1[:2]) * 60 + int(t.t1[3:]) - 420) + 3; d = 1 if t.side == "long" else -1
        Hm[:, j] = ((ev.day.values == t.date) & (ev.side.values == d) & (ev.nym.values >= a) & (ev.nym.values <= b) & (np.abs(ev.px.values - t.epx) <= 12))
    return Hm


def factory(Fm, Hm, kmax, ndays, keep_top=4000, tag=""):
    """-> best hits at signals/day <= 2, 3, 5, 10, 20 and the top rules (by hits - 0.15 x extras/day)."""
    nf = Fm.shape[1]; F32 = Fm.astype(np.float32); caps = (2, 3, 5, 10, 20); best = {c: (0, None) for c in caps}; top = []
    combos = [()] + [cs for k in range(1, kmax + 1) for cs in itertools.combinations(range(nf), k)]
    t0 = time.time(); B = 3000
    for a in range(0, len(combos), B):
        part = combos[a:a + B]; M = np.ones((len(part), Fm.shape[0]), bool)
        for j, cs in enumerate(part):
            if cs: M[j] = np.logical_and.reduce(Fm[:, list(cs)], axis=1)
        Mf = M.astype(np.float32); nsig = Mf.sum(1); hits = ((Mf @ Hm) > 0).sum(1); rate = nsig / ndays
        for cap in caps:
            ok = np.flatnonzero(rate <= cap)
            if len(ok):
                j = ok[np.argmax(hits[ok])]
                if hits[j] > best[cap][0]: best[cap] = (int(hits[j]), part[j], float(rate[j]))
        sc = hits - 0.15 * np.maximum(rate - 2, 0)
        for j in np.argsort(-sc)[:50]: top.append((float(sc[j]), int(hits[j]), float(rate[j]), part[j]))
        if len(top) > keep_top * 3: top = sorted(top, reverse=True)[:keep_top]
        if tag and (a // B) % 50 == 0: print(f"   {tag} {a + len(part):,}/{len(combos):,} rules, {time.time() - t0:.0f} s", flush=True)
    return best, sorted(top, reverse=True)[:keep_top], len(combos)


def select(Fm, ev, cs, mode):
    """apply his selection to a rule's signals: 'first' per window / 'two' a day / 'cool15' (15-min cooldown)."""
    m = np.logical_and.reduce(Fm[:, list(cs)], axis=1) if cs else np.ones(len(ev), bool)
    s = ev[m].sort_values(["day", "nym"]); keep = []
    for d, g in s.groupby("day"):
        last = -999; n = 0; seen = set()
        for i, r in g.iterrows():
            w = "A" if r.nym < 450 else "B"
            if mode == "first" and w in seen: continue
            if mode == "two" and n >= 2: continue
            if mode == "cool15" and r.nym - last < 15: continue
            keep.append(i); seen.add(w); n += 1; last = r.nym
    out = np.zeros(len(ev), bool); out[keep] = True; return out


def main():
    t0 = time.time(); X, T, days, names, Fm, ev = build(); Hm = hit_matrix(ev, T); nd = len(days)
    say(f"MIMIC FACTORY | {len(T)} trades on {nd} days | {Fm.shape[0]:,} events (minute x side) | {len(names)} features | rules = AND of up to {K}")
    say(f"   ceiling: events that can hit each trade (any rule): {int((Hm.sum(0) > 0).sum())}/{len(T)}")
    best, top, nr = factory(Fm, Hm, K, nd, tag="real")
    say(f"\n## REAL - {nr:,} rules | best hits at each signal rate (his bot ~2-3 a day)")
    for cap, b in best.items():
        say(f"   <= {cap:2d}/day: {b[0]:2d}/21  " + (f"{' + '.join(names[i] for i in b[1]) or '(every minute)'}  ({b[2]:.1f}/day)" if b[1] is not None else ""))
    # his selection on the top rules
    say("\n## TOP RULES with his selection (first per window / two a day / 15-min cooldown)")
    rows = []
    for sc, hcount, rate, cs in top[:1500]:
        for mode in ("first", "two", "cool15"):
            m = select(Fm, ev, cs, mode); hh = int(((m.astype(np.float32) @ Hm) > 0).sum()); rows.append((hh, m.sum() / nd, mode, cs))
    rows.sort(key=lambda r: (-r[0], r[1]))
    for hh, rate, mode, cs in rows[:15]: say(f"   {hh:2d}/21 at {rate:4.1f}/day | {mode:6s} | {' + '.join(names[i] for i in cs) or '(every minute)'}")
    pd.DataFrame([dict(hits=r[0], per_day=r[1], select=r[2], rule=" + ".join(names[i] for i in r[3])) for r in rows[:300]]).to_csv(os.path.join(H, "mimic_top.csv"), index=False)
    # unseen trades
    tr = (T.date <= "2026-11-20").values; Htr, Hte = Hm[:, tr], Hm[:, ~tr]
    _, top_tr, _ = factory(Fm, Htr, min(K, 4), len(set(T.date[tr])), keep_top=500)
    say(f"\n## UNSEEN - chosen on 16-20 Nov ({tr.sum()} trades), scored on 23 Nov - 2 Dec ({(~tr).sum()} trades)")
    for sc, hcount, rate, cs in top_tr[:5]:
        m = np.logical_and.reduce(Fm[:, list(cs)], axis=1) if cs else np.ones(len(ev), bool)
        say(f"   train {hcount:2d}/{tr.sum()} | unseen {int(((m.astype(np.float32) @ Hte) > 0).sum()):2d}/{(~tr).sum()} | {' + '.join(names[i] for i in cs)}")
    # fake lists
    say(f"\n## FAKE LISTS - the same factory (AND of up to {FAKE_K}) on {NFAKE} fake trade lists (his days and sides, times moved 45-180 min)")
    rng = np.random.default_rng(16); fb = {c: [] for c in best}
    real_small, _, _ = factory(Fm, Hm, FAKE_K, nd, keep_top=10)
    for k in range(NFAKE):
        Tf = T.copy(); Tf["epx"] = Tf.epx.astype(float)
        for i, t in Tf.iterrows():
            for _ in range(50):
                sh = int(rng.choice([-1, 1]) * rng.integers(45, 181)); a = int(t.t0[:2]) * 60 + int(t.t0[3:]) + sh; dur = (int(t.t1[:2]) * 60 + int(t.t1[3:])) - (int(t.t0[:2]) * 60 + int(t.t0[3:]))
                nyc = a - 420
                if 240 <= nyc < 780 - dur: break
            m = (ev.day.values == t.date) & (ev.nym.values == nyc)
            if not m.any(): continue
            Tf.loc[i, "t0"] = f"{a // 60:02d}:{a % 60:02d}"; Tf.loc[i, "t1"] = f"{(a + dur) // 60:02d}:{(a + dur) % 60:02d}"; Tf.loc[i, "epx"] = float(ev.px.values[np.flatnonzero(m)[0]])
        bf, _, _ = factory(Fm, hit_matrix(ev, Tf), FAKE_K, nd, keep_top=10)
        for c in bf: fb[c].append(bf[c][0])
        print(f"   fake {k + 1}/{NFAKE} done, {time.time() - t0:.0f} s", flush=True)
    for c in (best if NFAKE else []):
        f = np.array(fb[c]); r = real_small[c][0]
        say(f"   <= {c:2d}/day: real {r:2d}/21 | fakes median {np.median(f):.0f}, 95th pct {np.percentile(f, 95):.0f}, max {f.max()} | real beats {np.mean(f < r):.0%}")
    say("   A match means something only where the real list clearly beats the fakes (>= 95 %).")
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    open(os.path.join(H, "mimic_factory.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
