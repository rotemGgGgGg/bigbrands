"""The low / high of the NEW YORK SESSION (09:30-16:00). A level counts when price reaches it as a new low of the session (it opened above it). Held = the session's low ends within .1 / .2 sigma beyond it.
Levels: overnight, yesterday, true volume profiles, VWAP bands, implied move from VIX / VXN, opening range, week. Against random levels .07-.35 sigma away, same day and side. Learn 2012-2019 and 2020 - Jun 2023, judge Jul 2023 - 2026.   python rth.py NQ -> events in BT_TMP"""
from zones import *; S0, S1 = 930, 1320; RS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
def vols(m, W):
    d = load1(m); mn = np.asarray((d.index.hour * 60 + d.index.minute - 1080) % 1440); k = mn < M1; d, mn = d[k], mn[k]; q = W["day"].get_indexer((d.index + pd.Timedelta(hours=6)).normalize()); k = q >= 0; V = np.zeros((len(W["day"]), M1), np.float32); V[q[k], mn[k]] = np.nan_to_num(d["v"].values[k]) if m != "GOLD" else 1.; V[V.sum(1) < 100] = 1.; return V
def profile(tp, v, b):
    k = np.floor(tp / b).astype(int); k0 = k.min(); f = np.bincount(k - k0, v); p = a = e = int(f.argmax()); s = f[p]; tot = .7 * f.sum()
    while s < tot:
        x = f[a - 1] if a > 0 else -1; y = f[e + 1] if e < len(f) - 1 else -1
        if x < 0 and y < 0: break
        if x >= y: a -= 1; s += x
        else: e += 1; s += y
    return (k0 + p + .5) * b, (k0 + a) * b, (k0 + e + 1) * b
def implied(m, day):
    if m == "NQ": s = pd.read_csv(HL.DATA + "/vxn.csv"); s = pd.Series(s.CLOSE.values, pd.to_datetime(s.DATE))
    else: s = pd.read_csv(RS + "/loop/fred/VIXCLS.csv"); s = pd.Series(pd.to_numeric(s.VIXCLS, errors="coerce").values, pd.to_datetime(s.observation_date))
    s = s.dropna(); s.index = s.index + pd.Timedelta(days=1); x = s.reindex(s.index.union(day)).ffill(limit=5).reindex(day); return x.values / 100 / np.sqrt(252)   # close of an earlier day only
def rlevels(W, m, sn, VV):
    X = W["X"]; g = -sn; H, L = (X["h"], X["l"]) if g == 1 else (-X["l"], -X["h"]); C, O_ = X["c"] * g, X["o"] * g; n = len(H); sh = lambda a: np.r_[np.nan, a[:-1]]; u = W["u"]; op = O_[:, S0]; V = {}; day = W["day"]; rl, rh, rc = L[:, S0:S1].min(1), H[:, S0:S1].max(1), C[:, S1 - 1]; ol, oh = L[:, :S0].min(1), H[:, :S0].max(1); roll = lambda a, k, f: getattr(pd.Series(a).rolling(k), f)().shift().values
    V["overnight far end"] = ol; V["overnight near end"] = oh; V["overnight middle"] = (ol + oh) / 2; V["overnight + half its range"] = ol - .5 * (oh - ol); V["overnight + its range"] = ol - (oh - ol); V["Asia far end"] = L[:, 120:360].min(1); V["London far end"] = L[:, 480:660].min(1); V["08:30-09:30 far end"] = L[:, 870:S0].min(1); V["18:00 open"] = O_[:, 0]; V["midnight open"] = O_[:, 360]; V["08:30 price"] = O_[:, 870]
    V["yesterday NY far end"] = sh(rl); V["yesterday NY near end"] = sh(rh); V["yesterday NY middle"] = sh((rl + rh) / 2); V["yesterday NY close"] = sh(rc); V["yesterday last hour far end"] = sh(L[:, 1260:S1].min(1)); V["2 days NY far end"] = roll(rl, 2, "min"); V["3 days NY far end"] = roll(rl, 3, "min"); V["5 days NY far end"] = roll(rl, 5, "min"); V["20 days NY far end"] = roll(rl, 20, "min")
    wk = pd.Series(np.arange(n), index=day).groupby([day.isocalendar().year.values, day.isocalendar().week.values]).ngroup().values; w = pd.DataFrame(dict(w=wk, l=rl, h=rh, o=O_[:, 0])).groupby("w").agg(l=("l", "min"), h=("h", "max"), o=("o", "first")); V["last week far end"] = w.l.shift().reindex(wk).values; V["last week near end"] = w.h.shift().reindex(wk).values; V["week open"] = w.o.reindex(wk).values
    tp = (H + L + C) / 3; A = np.full((7, n), np.nan)
    for i in range(1, n): A[:3, i] = profile(tp[i - 1, S0:S1], VV[i - 1, S0:S1], .03 * u[i]); A[3:6, i] = profile(tp[i, :S0], VV[i, :S0], .03 * u[i]); A[6, i] = np.average(tp[i - 1, S0:S1], weights=VV[i - 1, S0:S1] + 1e-9)
    for k, nm in enumerate(("yesterday NY busiest price", "yesterday NY value far edge", "yesterday NY value near edge", "overnight busiest price", "overnight value far edge", "overnight value near edge", "yesterday NY VWAP")): V[nm] = A[k]
    a5 = pd.DataFrame(np.c_[(tp * VV).sum(1), VV.sum(1)]).rolling(5).sum().shift().values; V["5 day VWAP"] = a5[:, 0] / a5[:, 1]
    im = implied(m, day) * W["o"]; pc = sh(rc)
    for f in (.5, .75, 1., 1.25): V[f"implied move {f} from yesterday's close"] = pc - f * im; V[f"implied move {f} from 09:30"] = op - f * im
    rr = (op - rl) / u; 
    for p in (50, 64, 80, 88): V[f"our line {p} from 09:30"] = op - pd.Series(rr).rolling(750, min_periods=400).quantile(p / 100).shift().values * u; V[f"map line {p}"] = W["ln"][p, "dn" if sn == -1 else "up"] * g
    st = STEP[m] * 2; V["round number"] = np.floor((op - .1 * u) / st) * st; V = {k: (v, S0) for k, v in V.items()}
    for k in (5, 15, 30, 60):
        a, b = L[:, S0:S0 + k].min(1), H[:, S0:S0 + k].max(1); V[f"first {k} min far end"] = a, S0 + k
        if k >= 15: V[f"first {k} min + half"] = a - .5 * (b - a), S0 + k; V[f"first {k} min + full"] = a - (b - a), S0 + k
    cv = np.cumsum(VV[:, S0:S1] + 1e-6, 1); mu = np.cumsum(tp[:, S0:S1] * (VV[:, S0:S1] + 1e-6), 1) / cv; dv = tp[:, S0:S1] - op[:, None]; sd = np.sqrt(np.maximum(np.cumsum(dv ** 2 * (VV[:, S0:S1] + 1e-6), 1) / cv - (mu - op[:, None]) ** 2, 0))
    for f in (2, 2.5, 3): B = np.full((n, M1), np.nan); B[:, S0 + 1:S1] = (mu - f * sd)[:, :-1]; V[f"VWAP band {f}"] = B, S0 + 15
    return V, H, L, C, O_, op
def rev(m, seed=8, npl=4):
    W = world(m); VV = vols(m, W); g0 = np.random.default_rng(seed); u = W["u"]; out = []; im = implied(m, W["day"]); vr = pd.Series(im * W["o"] / u)
    for sn in (-1, 1):
        V, H, L, C, O_, op = rlevels(W, m, sn, VV); n = len(L); NL = np.stack([v for v, vf in V.values() if v.ndim == 1 and vf == S0], 1); run = np.minimum.accumulate(L[:, S0:S1], 1); prv = np.full((n, M1), np.nan); prv[:, S0] = op; prv[:, S0 + 1:S1] = run[:, :-1]; hi = np.maximum.accumulate(H, 1); rhi = np.full((n, M1), np.nan); rhi[:, S0] = op; rhi[:, S0 + 1:S1] = np.maximum.accumulate(H[:, S0:S1], 1)[:, :-1]; fin = run[:, -1]; J = np.arange(M1)[None]; ol = L[:, :S0].min(1); cvd = np.cumsum(VV, 1); a20 = pd.DataFrame(cvd).rolling(20).mean().shift().values
        for nm, (P, vf) in V.items():
            for j in range(npl + 1):
                off = np.zeros(n) if j == 0 else g0.uniform(.07, .35, n) * g0.choice([-1, 1], n); Q = P + (off * u if P.ndim == 1 else (off * u)[:, None]); q = Q if Q.ndim == 2 else Q[:, None]; k = (L <= q) & (prv > q) & (J >= max(vf, S0 + 1)) & (J < 1290); t = first(k); d = np.flatnonzero((t < 99999) & (W["day"] >= pd.Timestamp("2012-07-01"))); t = t[d]; lv = np.minimum(Q[d, t] if Q.ndim == 2 else Q[d], O_[d, t]); U = u[d]; l = last(t); pc = C[d, t - 1]; rm = np.sqrt(np.clip((W["den"][d, l] / U) ** 2 - (W["den"][d, S1 // 5 - 1] / U) ** 2, 1e-4, 1)); w = W["w"][d, l]; f = {}
                for z in (.1, .2): f[f"p{z}"] = LV.prob(W["th"], z / rm, w)
                f.update(rem=rm, wild=w, min=t, k=(op[d] - lv) / U, k18=(O_[d, 0] - lv) / U, oth=(rhi[d, t] - lv) / U, onl=(ol[d] - lv) / U, gap=(op[d] - C[np.maximum(d - 1, 0), S1 - 1]) / U, on=(op[d] - O_[d, 0]) / U, age=t - np.array([S0 + L[a, S0:b].argmin() for a, b in zip(d, t)]), over=(prv[d, t] - lv) / U, sig=W["sg"][d], imp=vr.values[d], relv=cvd[d, t - 1] / a20[d, t - 1], v10=(cvd[d, t - 1] - cvd[d, t - 11]) / np.maximum(a20[d, t - 1] - a20[d, t - 11], 1), dow=W["day"].weekday.values[d], side=np.full(len(d), sn), conf=(np.abs(NL[d] - lv[:, None]) < .05 * U[:, None]).sum(1), y5=(C[np.maximum(d - 5, 0), S1 - 1] - op[d]) / U)
                for x in (2, 5, 15, 30, 60): f[f"v{x}"] = (C[d, t - x] - lv) / U
                deep = (lv - fin[d]) / U; j2 = np.arange(S1)[None]; HH, LL = H[d][:, :S1], L[d][:, :S1]; D = {}
                for z in (.1, .2):
                    a = first((j2 >= t[:, None]) & (LL <= (lv - z * U)[:, None])); cl = (C[d, S1 - 1] - lv) / U; f[f"y{z}"] = deep <= z
                    for R in (1, 2, 3): b = first((j2 > t[:, None]) & (HH >= (lv + R * z * U)[:, None])); D[f"g{z}_{R}"] = np.where((a <= b) & (a < 99999), -z, np.where(b < 99999, R * z, cl))
                    D[f"g{z}_9"] = np.where(a < 99999, -z, cl)
                out.append(pd.DataFrame({**f, **D, "name": nm, "plc": j, "d": d, "day": W["day"][d], "u": U, "deep": deep}))
    E = pd.concat(out, ignore_index=True); E.to_pickle(f"{TMP}/rth_{m}.pkl"); return len(E)
if __name__ == "__main__": print(sys.argv[1], rev(sys.argv[1]))
