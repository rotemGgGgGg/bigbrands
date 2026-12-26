"""rr4.py's trade with every way to run the stop: 4 signals x 10 stops (20-40 points) x 24 managements x 6 targets (1:4 and more) x 1-3 tries = 17,280 rules. NQ.
Each rule's day = average of entering at once, 2 and 5 minutes late, so that one lucky minute cannot win. Re-entry as in rr4.py, after any stop exit worth less than +1R.
Chosen on 2020 - Jun 2023 by t averaged with the next stops and targets; judged after; chosen again every year 2019-2026 from the years before.
python manage.py part K (0-3) [SEED: signals moved to other days] ; python manage.py sum [SEED]"""
import sys; from rr4 import signals, swap, SG; from zones import *
STP = (20, 25, 28, 30, 31, 32, 33, 35, 38, 40); TGT = (4, 5, 6, 8, 10, 99); SGI = [i for i, s in enumerate(SG) if s[0] == .9]; DL = (0, 2, 5)
MG = [("fixed",)] + [("entry after", a) for a in (1, 1.5, 2, 3)] + [("half risk after", a) for a in (.75, 1, 1.5)] + [("lock", a, b) for a, b in ((2, 1), (3, 1), (3, 2), (4, 3))] + [("trail", a, b) for a, b in ((0, 1.5), (0, 2), (1, 1), (2, 1), (2, 1.5), (3, 1), (3, 2))] + [("out if under 1R after", a) for a in (30, 60, 120)] + [("entry after 2, out if under 1R after", 60), ("half risk after 1, trail from 3 by", 1.5)]
YR = np.arange(2016, 2028)                                                                # last slot unused; 2023 is split into halves below
def level(mg, pk):
    n = mg[0]; lv = np.full(pk.shape, -1., np.float32)
    if n in ("entry after",) or n.startswith("entry after 2"): lv[pk >= (mg[1] if n == "entry after" else 2)] = 0
    elif n == "half risk after": lv[pk >= mg[1]] = -.5
    elif n == "lock": lv[pk >= mg[1]] = mg[2]
    elif n == "trail": lv = np.where(pk >= mg[1], np.maximum(lv, pk - mg[2]), lv)
    elif n.startswith("half risk after 1,"): lv[pk >= 1] = -.5; lv = np.where(pk >= 3, pk - mg[1], lv)
    return lv
def frame(q, W):
    X = W["X"]; d = q.d.values; g = -q.sn.values[:, None]; h, l, c, o = (X[k][d][:, 900:END].astype(np.float32) for k in "hlco"); return np.where(g > 0, h, -l), np.where(g > 0, l, -h), c * g, o * g, W["u"][d]
def runs(F, e, s_pts, mg, tries=3, keep=False):
    """points per day for every target and number of tries: [target, tries, day]"""
    H, L, C, O, u = F; n = len(e); T = np.arange(H.shape[1])[None]; s = np.minimum(s_pts, .2 * u).astype(np.float32); j = e - 900; r = np.arange(n); p0 = O[r, j]; alive = np.ones((len(TGT), n), bool); act = np.ones(n, bool); acc = np.zeros((len(TGT), n)); out = np.zeros((len(TGT), tries, n)); log = []; c5 = np.repeat(C[:, 4::5], 5, 1); ends = (T % 5 == 4)
    for k in range(tries):
        p = O[r, np.minimum(j, H.shape[1] - 1)]; live = T >= j[:, None]; f = np.where(live, (H - p[:, None]) / s[:, None], -99).astype(np.float32); a = np.where(live, (L - p[:, None]) / s[:, None], 99).astype(np.float32); mx = np.maximum.accumulate(f, 1); pk = np.c_[np.full(n, -99, np.float32), mx[:, :-1]]; pk = np.maximum(pk, 0); lv = level(mg, pk); hit = a <= lv; ia = np.where(hit.any(1), hit.argmax(1), 9999); lvl = lv[r, np.minimum(ia, H.shape[1] - 1)]; op = (O[r, np.minimum(ia, H.shape[1] - 1)] - p) / s; v = np.where(ia > j, np.minimum(lvl, op), lvl)
        if "out if" in mg[0]: t0 = j + mg[1]; bad = (t0 < H.shape[1]) & (ia >= t0) & (mx[r, np.minimum(t0 - 1, H.shape[1] - 1)] < 1); v = np.where(bad, (O[r, np.minimum(t0, H.shape[1] - 1)] - p) / s, v); ia = np.where(bad, t0, ia)
        end = ia > 9000; v = np.where(end, (C[:, -1] - p) / s, v)
        for ti, t in enumerate(TGT):
            ib = (mx < t + .25 / s[:, None]).sum(1) if t < 99 else np.full(n, 99999); ib = np.where(ib >= H.shape[1], 99999, ib); w = ib < np.minimum(ia, 9998); live_t = alive[ti] & act; x = np.where(w, t, v) * s - CO["NQ"]; acc[ti] += np.where(live_t, x, 0); out[ti, k] = acc[ti]; alive[ti] = live_t & ~w
            if keep: log.append((t, k, live_t, np.where(live_t, x, np.nan), np.where(w, 1, np.where(end, 0, -1))))
        ok = act & ~end & (v < 1); b = ends & (T >= np.minimum(ia, 9000)[:, None]) & (C > p0[:, None]) & (T + 1 > ia[:, None] + 1); has = b.any(1); nj = np.where(has, b.argmax(1) + 1, 9999); act = ok & has & (nj < 300); j = np.where(act, nj, j)
    return (out, log) if keep else out
def slot(day): y = day.dt.year.values; return np.where(day < pd.Timestamp("2023-07-01"), y - 2016, y - 2015).astype(int)              # 2016..2023H1 = 0..7, 2023H2.. = 8..11
if __name__ == "__main__":
    seed = int(sys.argv[3]) if sys.argv[1] == "part" and len(sys.argv) > 3 else int(sys.argv[2]) if sys.argv[1] == "sum" and len(sys.argv) > 2 else 0
    if sys.argv[1] == "part":
        K = int(sys.argv[2]); W = world("NQ"); q = signals("NQ")[SGI[K]].reset_index(drop=True); sl = slot(q.day); z = swap(q, W, np.random.default_rng(100 * seed + K)) if seed else q; F = frame(z, W); u = F[4]; Y = np.zeros((len(STP), len(MG), len(TGT), 3, 12, 3))
        for si, s in enumerate(STP):
            for mi, mg in enumerate(MG): x = sum(runs(F, z.e.values + dl, s, mg) for dl in DL) / len(DL) / u; Y[si, mi, ..., 0] = np.bincount(sl, minlength=12)[None, None]; Y[si, mi, ..., 1] = np.stack([[np.bincount(sl, x[a, b], 12) for b in range(3)] for a in range(len(TGT))]); Y[si, mi, ..., 2] = np.stack([[np.bincount(sl, x[a, b] ** 2, 12) for b in range(3)] for a in range(len(TGT))])
        np.save(f"{TMP}/mg{seed}_{K}.npy", Y)
    else:
        Y = np.stack([np.load(f"{TMP}/mg{seed}_{k}.npy") for k in range(4)])                # signal, stop, management, target, tries, half-year slot, (n, sum, squares)
        def tq(sl): z = Y[..., sl, :].sum(-2); n, a, b = z[..., 0], z[..., 1], z[..., 2]; m = a / n; return m / np.sqrt(np.maximum(b / n - m ** 2, 1e-12) / n)
        def smooth(t): o = t.copy(); c = np.ones_like(t); o[:, 1:] += t[:, :-1]; c[:, 1:] += 1; o[:, :-1] += t[:, 1:]; c[:, :-1] += 1; o[:, :, :, 1:] += t[:, :, :, :-1]; c[:, :, :, 1:] += 1; o[:, :, :, :-1] += t[:, :, :, 1:]; c[:, :, :, :-1] += 1; return o / c
        def best(sl): t = smooth(tq(sl)); return np.unravel_index(np.argmax(t), t.shape)
        nm = lambda i: f"{SG[SGI[i[0]]]} stop {STP[i[1]]} | {' '.join(map(str, MG[i[2]]))} | target {'16:45' if TGT[i[3]] == 99 else '1:' + str(TGT[i[3]])} | {i[4] + 1} tries"
        ch, ju, ol = list(range(4, 8)), list(range(8, 12)), list(range(0, 4)); tc, tj, to = tq(ch), tq(ju), tq(ol); i = best(ch); wf = np.zeros(3); pk = []; per = []
        for y in range(2019, 2027): sl = [y - 2016] if y < 2023 else [7, 8] if y == 2023 else [y - 2015]; b = best(list(range(0, sl[0]))); pk.append(b); z = Y[b][sl].sum(0); wf += z; per.append(f"{y} {z[1] / z[0] * 100:+.1f}")
        m = wf[1] / wf[0]; tw = m / np.sqrt((wf[2] / wf[0] - m ** 2) / wf[0])
        if seed: print(f"{tc[i]:.2f} {tj[i]:.2f} {tw:.2f}")
        else:
            print(f"{tc.size} rules, share positive 2016-19 {np.mean(to > 0):.0%}, 2020-23 {np.mean(tc > 0):.0%}, judge {np.mean(tj > 0):.0%}; rank agreement 2020-23 - judge {pd.Series(tc.ravel()).corr(pd.Series(tj.ravel()), method='spearman'):+.2f}, 2016-19 - judge {pd.Series(to.ravel()).corr(pd.Series(tj.ravel()), method='spearman'):+.2f}\nmedian t 2016-19 / 2020-23 / judge")
            for ax, lab, vals in ((1, "stop", STP), (2, "management", MG), (3, "target", TGT), (4, "tries", (1, 2, 3)), (0, "signal", [SG[k] for k in SGI])): print(f" {lab}"); [print(f"   {str(v):52}" + " / ".join(f"{np.median(np.take(t, k, ax)):+.1f}" for t in (to, tc, tj))) for k, v in enumerate(vals)]
            print("\nPICK", nm(i), f"t {to[i]:+.1f} / {tc[i]:+.1f} / {tj[i]:+.1f}"); base = (SGI.index(SG.index((.9, .25, (930, 990)))), 9, 0, 0, 2); print("before", nm(base), f"t {to[base]:+.1f} / {tc[base]:+.1f} / {tj[base]:+.1f}"); print(f"chosen again every year: {m * 100:+.1f} % of sigma a day, t {tw:+.1f} | " + ", ".join(per)); [print("   ", y, nm(b)) for y, b in zip(range(2019, 2027), pk)]; pd.to_pickle(dict(pick=i, base=base), f"{TMP}/mgpick.pkl")
