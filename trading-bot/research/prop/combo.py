"""Combo - the only two things that held: the squeeze + ES break (brk_lab) as the ENTRY, and the prop-rules policy
(policy2: big target, stop 1-1.5x, several trades a day) as the MANAGEMENT. Lucid Pro 25K business sim, $ per $81.
Entries: fresh 2-min break of the prior 30-min range, 05:45-07:10 / 09:30-12:30 NY, the 30-min range < 60% of its usual
size at that hour (last 5 days), ES breaking its own 30-min level the same way within 2 min. Trades one after another.
Next to it, two placebos with the same management: (a) the same signal minutes with a coin-flip side (does the
DIRECTION add anything?), (b) policy.py's random entries at fixed times. Chosen on 2023-24, judged on 2025-26.
Eval: the first signal of the day as the one-trade eval (20 MNQ, +31.25 / -25) vs the coin-flip side.
    python prop\\combo.py     (~10-20 min; loads NQ and ES)  -> prop\\combo_results.txt
"""
import os, sys, itertools, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
from lucid import RULES, USD, funded
from policy import one, day_list
from brk_lab import es_breaks, WINS, Y0
GRID = dict(mnq=(4, 6), tp=(40, 60, 80), L=(1, 1.5), per_day=(2, 3, 4))


def signals(S, ESB):
    ev = {}
    for i in range(5, len(S)):
        s = S[i]
        if s["d"].year < Y0: continue
        h, l = s["h"], s["l"]; eb = ESB.get(s["d"].normalize())
        if eb is None: continue
        for wa, wb in WINS:
            prev = {1: False, -1: False}
            for k in range(wa + 1 if (wa + 1) % 2 else wa + 2, wb, 2):
                bh, bl = max(h[k - 1], h[k]), min(l[k - 1], l[k]); rh, rl = h[k - 31:k - 1].max(), l[k - 31:k - 1].min()
                for sd in (1, -1):
                    br = bh > rh if sd == 1 else bl < rl; fr = br and not prev[sd]; prev[sd] = br
                    if not fr: continue
                    past = [S[i - q]["h"][k - 31:k - 1].max() - S[i - q]["l"][k - 31:k - 1].min() for q in range(1, 6)]
                    if (rh - rl) < 0.6 * np.median(past) and (eb[0] if sd == 1 else eb[1])[max(k - 2, 0):k + 3].any():
                        ev.setdefault(i, []).append((k, sd))
    return ev


def days_from(S, ev, P, rng=None):
    days = [[] for _ in S]
    for i, sig in ev.items():
        s = S[i]; t_free = 0; out = []
        for k, sd in sig:
            if k < t_free or len(out) >= P["per_day"]: continue
            if rng is not None: sd = int(rng.choice([-1, 1]))
            pts, w, x = one(s, k + 1, sd, P["tp"], P["L"] * P["tp"]); t_free = x + 1
            out.append((pts * P["mnq"] * USD, w * P["mnq"] * USD))
        days[i] = out
    return days


if __name__ == "__main__":
    import dfr_zones
    S = dfr_zones.load(); dates = {s["d"].normalize() for s in S if s["d"].year >= Y0}
    dfr_zones.SYMBOL = "ES"; ESB = es_breaks(dfr_zones.load(), dates); dfr_zones.SYMBOL = "NQ"
    yr = np.array([s["d"].year for s in S]); ev = signals(S, ESB); idx = [i for i in range(len(S)) if yr[i] >= Y0]
    st = {p: [i for i in idx if ((yr[i] <= 2024) if p == "IS" else (yr[i] >= 2025)) and i + RULES["horizon"] < len(S)][::2] for p in ("IS", "OOS")}
    ev_tp, ev_sl = RULES["ev_tgt"] / (RULES["ev_micros"] * USD), RULES["ev_mll"] / (RULES["ev_micros"] * USD); rng = np.random.default_rng(0)
    pe, pe_r = {}, {}
    for p in st:
        first = [(i, sig[0]) for i, sig in ev.items() if (yr[i] <= 2024) == (p == "IS")]
        pe[p] = np.mean([one(S[i], k + 1, sd, ev_tp, ev_sl)[0] > 0 for i, (k, sd) in first])
        pe_r[p] = np.mean([one(S[i], k + 1, int(rng.choice([-1, 1])), ev_tp, ev_sl)[0] > 0 for i, (k, sd) in first for _ in range(5)])
    val = lambda days, p, e: e * np.mean([funded(days, i)[0] for i in st[p]]) - RULES["fee"]
    rows = []
    for vals in itertools.product(*GRID.values()):
        P = dict(zip(GRID, vals)); dz = days_from(S, ev, P)
        r = {p: val(dz, p, pe[p]) for p in st}
        rs = {p: np.mean([val(days_from(S, ev, P, np.random.default_rng(sd)), p, pe_r[p]) for sd in range(1, 6)]) for p in st}
        rp = {p: np.mean([val(day_list(S, idx, dict(P, stop_on_win=False), np.random.default_rng(sd)), p, pe_r[p]) for sd in range(1, 4)]) for p in st}
        rows.append(dict(**P, sig_is=r["IS"], sig_oos=r["OOS"], coin_side_is=rs["IS"], coin_side_oos=rs["OOS"], random_is=rp["IS"], random_oos=rp["OOS"]))
    D = pd.DataFrame(rows).sort_values("sig_is", ascending=False); D.to_csv(os.path.join(H, "combo_grid.csv"), index=False)
    nsig = {p: sum(len(v) for i, v in ev.items() if (yr[i] <= 2024) == (p == "IS")) for p in st}
    L_ = [f"Combo: squeeze+ES entries x prop policy - NQ 2023-26. Signals: 2023-24 {nsig['IS']}, 2025-26 {nsig['OOS']} ({len(ev)} days with one)",
          f"Eval pass (first signal, 20 MNQ +31.25/-25): 2023-24 {pe['IS']:.0%} vs coin-flip side {pe_r['IS']:.0%} | 2025-26 {pe['OOS']:.0%} vs {pe_r['OOS']:.0%}", "",
          "$ per $81 (after the $81)            signal side       | same minutes, coin-flip side | random fixed-time entries",
          f"{'policy':34} {'23-24':>7} {'25-26':>7} | {'23-24':>7} {'25-26':>7}          | {'23-24':>7} {'25-26':>7}"]
    for _, r in D.head(10).iterrows():
        L_.append(f"{int(r.mnq)} MNQ, +{int(r.tp)} / -{r.L * r.tp:.0f}, {int(r.per_day)}/day{'':12} {r.sig_is:+7.0f} {r.sig_oos:+7.0f} | {r.coin_side_is:+7.0f} {r.coin_side_oos:+7.0f}          | {r.random_is:+7.0f} {r.random_oos:+7.0f}")
    L_ += ["", f"All {len(D)} policies, mean 2025-26: signal {D.sig_oos.mean():+.0f} | coin-flip side {D.coin_side_oos.mean():+.0f} | random entries {D.random_oos.mean():+.0f}",
           "The signal matters only if 'signal side' beats both placebos on 2025-26."]
    open(os.path.join(H, "combo_results.txt"), "w").write("\n".join(L_) + "\n"); print("\n".join(L_))
