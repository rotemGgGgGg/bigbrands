"""ANALOG DAYS ("time machine") - a test we have not run before: does history rhyme?
At a checkpoint (e.g. 10:30 New York), take today's shape so far and find the K most similar days that came BEFORE today
(no look-ahead: only days already finished). Trade the way most of them went next.
  shape = the 5-minute closes since the anchor, in units of the last 20 days' average daily range, plus (by feature set):
    P    path only
    PO   path + overnight (gap, overnight range, yesterday's RTH move)
    PV   path + the volume curve so far (vs the 20-day average)
    PS   path + the sister market's path (NQ <-> ES, GOLD <- NQ)
  checkpoints 03:00 (anchor 18:00), 09:00 (anchor 03:00), 10:00 / 10:30 / 11:00 / 12:00 / 13:30 (anchor 09:30)
  K 10 / 25 / 50 / 100 | trade only when >= 60 % or >= 70 % of the neighbours agree | exits: 60 minutes, 15:55
  = 7 x 4 x 4 x 2 x 2 = 448 variants per market. Cost: one micro round trip (slippage + commission).
Honesty:
  - Placebo factory: the same machine, but each day's "neighbours" are K random earlier days. It keeps the drift and the
    base rate, so it answers "is it the SIMILARITY that helps, or just being long a rising market?".
  - Periods: choose 2019-21, confirm 2022-24 (t >= 2 in both, same sign rules), HOLDOUT 2025-26 seen by no stage.
  - Positive control: AD_PLANT=1 plants a real "the morning continues" pattern on half the days; the machine must find it.
    python pipe\\analog_days.py NQ ES GOLD        -> pipe\\out\\analog_days.md"""
import os, sys, time, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from data import load, MK, hm

CHECK = [("03:00", "18:00"), ("09:00", "03:00"), ("10:00", "09:30"), ("10:30", "09:30"), ("11:00", "09:30"), ("12:00", "09:30"), ("13:30", "09:30")]
FEATS = ["P", "PO", "PV", "PS"]; KS = [10, 25, 50, 100]; AGREE = [0.6, 0.7]; EXITS = [("60min", 60), ("15:55", None)]
SISTER = {"NQ": "ES", "ES": "NQ", "GOLD": "NQ"}
PER = (("choose 2019-21", "2019-01-01", "2021-12-31"), ("confirm 2022-24", "2022-01-01", "2024-12-31"), ("HOLDOUT 2025-26", "2025-01-01", "2099-01-01"))
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def plant(S, rng):
    """positive control: on a random half of the days, the move after 10:00 continues the 09:30-10:00 move"""
    a, b, e = hm("09:30"), hm("10:00"), hm("15:55")
    for s in S:
        if rng.random() < 0.5:
            d = np.sign(s["c"][b] - s["c"][a]) or 1.0; add = np.zeros(len(s["c"])); add[b:e + 1] = np.linspace(0, d * 0.004 * s["c"][b], e + 1 - b); add[e + 1:] = add[e]
            for k in "ohlc": s[k] = s[k] + add


def table(mk, S, sis):
    """per day: arrays of features at every checkpoint, and outcomes"""
    n = len(S); rng_d = np.array([s["h"][hm("09:30"):hm("16:00")].max() - s["l"][hm("09:30"):hm("16:00")].min() for s in S])
    adr = np.array([rng_d[max(0, i - 20):i].mean() if i >= 5 else np.nan for i in range(n)])
    vol = np.stack([s["v"] for s in S]); vavg = np.array([vol[max(0, i - 20):i].mean(0) if i >= 5 else np.full(vol.shape[1], np.nan) for i in range(n)])
    sd = {s["d"]: s for s in sis} if sis is not None else {}
    T = {}
    for cp, an in CHECK:
        m, a = hm(cp), hm(an); idx = np.arange(a, m + 1, 5)
        path = np.stack([(s["c"][idx] - s["c"][a]) for s in S]) / adr[:, None]
        on = np.stack([[(s["o"][hm("09:30")] - S[i - 1]["c"][hm("16:00")]) if i else 0.0,
                        (s["h"][:min(m, hm("09:30"))].max() - s["l"][:min(m, hm("09:30"))].min()),
                        (S[i - 1]["c"][hm("16:00")] - S[i - 1]["o"][hm("09:30")]) if i else 0.0] for i, s in enumerate(S)]) / adr[:, None]
        if m < hm("09:30"): on[:, 0] = 0.0                                   # the gap is not known before the open
        vc = np.stack([np.cumsum(vol[i, a:m + 1])[idx - a] / max(1.0, np.nansum(vavg[i, a:m + 1])) for i in range(n)]) if n else None
        sp = np.full_like(path, np.nan)
        for i, s in enumerate(S):
            q = sd.get(s["d"])
            if q is not None: sp[i] = (q["c"][idx] - q["c"][a]) / max(1e-9, q["c"][a]) * s["c"][a] / max(1e-9, adr[i])
        F = {"P": path, "PO": np.hstack([path, on]), "PV": np.hstack([path, vc]), "PS": np.hstack([path, sp])}
        out = {}
        for en, em in EXITS:
            j = min(m + em, hm("16:55")) if em else hm("15:55")
            out[en] = np.array([s["c"][j] - s["c"][m] for s in S])
        T[cp] = (F, out)
    return T, adr


def stats(x):
    x = np.asarray(x, float)
    if len(x) < 15 or x.std() < 1e-9: return len(x), 0.0, 0.0
    return len(x), x.mean(), x.mean() / x.std() * np.sqrt(len(x))


def run_market(mk):
    m_ = MK[mk]; S = load(mk, since="2018-01-01"); rng = np.random.default_rng(7)
    if os.environ.get("AD_PLANT"): plant(S, rng)
    sis = None
    try: sis = load(SISTER[mk], since="2018-01-01")
    except Exception as e: say(f"   ({mk}: no sister market {SISTER[mk]}: {e})")
    dates = np.array([s["d"] for s in S]); cost = m_["slip"] * m_["pv"] + m_["comm"]
    T, adr = table(mk, S, sis); n = len(S); pid = np.full(n, -1)
    for k, (_, a, b) in enumerate(PER): pid[(dates >= pd.Timestamp(a)) & (dates <= pd.Timestamp(b))] = k
    ok0 = (np.arange(n) >= 20) & np.isfinite(adr)
    rand_nb = {K: [rng.choice(i, K, replace=False) if i >= K else None for i in range(n)] for K in KS}   # placebo neighbours, fixed
    res = []
    for cp, _ in CHECK:
        F, out = T[cp]
        for fs in FEATS:
            X = F[fs]; good = np.isfinite(X).all(1) & ok0
            if good.sum() < 200: continue
            Xg = np.where(np.isfinite(X), X, 0.0); sq = (Xg ** 2).sum(1); Dm = sq[:, None] + sq[None, :] - 2 * Xg @ Xg.T
            Dm[:, ~np.isfinite(X).all(1)] = np.inf
            order = [None] * n
            for i in np.where(good)[0]:
                d = Dm[i, :i].copy(); d[~good[:i]] = np.inf; order[i] = np.argsort(d)[:max(KS)]
            for en, _ in EXITS:
                y = out[en]
                for K in KS:
                    for ag in AGREE:
                        pnl = {"real": {0: [], 1: [], 2: []}, "placebo": {0: [], 1: [], 2: []}}
                        for i in np.where(good & (pid >= 0))[0]:
                            nr = order[i][:K]
                            if len(nr) < K or not np.isfinite(Dm[i, nr]).all(): continue          # not enough memory yet: both skip
                            for kind, nb in (("real", nr), ("placebo", rand_nb[K][i])):
                                up = (y[nb] > 0).mean()
                                side = 1 if up >= ag else -1 if up <= 1 - ag else 0
                                if side: pnl[kind][pid[i]].append(side * y[i] * m_["pv"] - cost)
                        for kind in ("real", "placebo"):
                            st = [stats(pnl[kind][k]) for k in range(3)]
                            res.append(dict(cp=cp, fs=fs, ex=en, K=K, ag=ag, kind=kind, st=st))
    return res


def main(mks):
    t0 = time.time(); say(f"ANALOG DAYS | {len(CHECK)} checkpoints x {len(FEATS)} shapes x {len(KS)} K x {len(AGREE)} agreement x {len(EXITS)} exits = "
                          f"{len(CHECK) * len(FEATS) * len(KS) * len(AGREE) * len(EXITS)} variants per market, each against a random-neighbour placebo"
                          + (" | AD_PLANT positive control ON" if os.environ.get("AD_PLANT") else ""))
    for mk in mks:
        try: res = run_market(mk)
        except FileNotFoundError as e: say(f"\n## {mk}: no data ({e})"); continue
        say(f"\n## {mk}  ({time.time() - t0:.0f} s)")
        cnt = {}
        for kind in ("real", "placebo"):
            R = [r for r in res if r["kind"] == kind]
            a = [r for r in R if r["st"][0][2] >= 2]; b = [r for r in a if r["st"][1][2] >= 2]
            cnt[kind] = (len(R), len(a), b)
        say(f"   choose t >= 2           : real {cnt['real'][1]:4d} | placebo {cnt['placebo'][1]:4d}   (of {cnt['real'][0]} each; chance ~{cnt['real'][0] * 0.023:.0f})")
        say(f"   + confirm 2022-24 t >= 2: real {len(cnt['real'][2]):4d} | placebo {len(cnt['placebo'][2]):4d}")
        surv = sorted(cnt["real"][2], key=lambda r: -(r["st"][0][2] + r["st"][1][2]))
        if surv:
            hp = [r["st"][2] for r in surv]; pos = np.mean([h[1] > 0 for h in hp]); t2 = np.mean([h[2] >= 2 for h in hp])
            say(f"   HOLDOUT 2025-26 for the {len(surv)} survivors: positive {pos:.0%} | t >= 2 {t2:.0%}   (coin: ~50 % / ~2 %)")
        say("   top (by choose + confirm t)  - $ per micro per trade, after costs:")
        for r in surv[:15]:
            say(f"   {r['cp']} {r['fs']:2s} K{r['K']:<3d} agree {r['ag']:.0%} exit {r['ex']:5s} | " +
                " | ".join(f"{p[0].split()[0]} n {s[0]:4d} ${s[1]:+7.1f} t {s[2]:+5.2f}" for p, s in zip(PER, r["st"])))
        best_p = sorted(cnt["placebo"][2], key=lambda r: -(r["st"][0][2] + r["st"][1][2]))[:3]
        for r in best_p: say(f"   (placebo best) {r['cp']} {r['fs']} K{r['K']} {r['ag']:.0%} {r['ex']} | holdout t {r['st'][2][2]:+.2f}")
        # the map: mean holdout t of real minus placebo per checkpoint - where in the day does history rhyme?
        say("   where does history rhyme? mean t over all variants, real - placebo, per checkpoint (choose | confirm | holdout):")
        for cp, _ in CHECK:
            d = [np.mean([r["st"][k][2] for r in res if r["cp"] == cp and r["kind"] == "real"]) - np.mean([r["st"][k][2] for r in res if r["cp"] == cp and r["kind"] == "placebo"]) for k in range(3)]
            say(f"     {cp}: {d[0]:+5.2f} | {d[1]:+5.2f} | {d[2]:+5.2f}")
    say(f"\ndone in {(time.time() - t0) / 60:.0f} min")
    os.makedirs(os.path.join(H, "out"), exist_ok=True)
    open(os.path.join(H, "out", "analog_days.md" if not os.environ.get("AD_PLANT") else "analog_days_plant.md"), "w", encoding="utf-8").write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main([a.upper() for a in sys.argv[1:]] or ["NQ", "ES", "GOLD"])
