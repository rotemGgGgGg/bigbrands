"""RDM (reversal-day momentum, creative/rdm.py - passed every gate 2012-26) as the bot's daily trade in Lucid Pro 25K.
RDM: at 09:45 NY, today = sign(09:45 open - 09:00 open), yesterday = sign(yesterday 15:59 close - 09:30 open);
if they disagree -> trade today's way. ATR = mean RTH range of the previous 14 days; high vol = ATR > its 60-day median.
Ways (own coin per account; on non-RDM days the bot takes the 09:31 coin trade, 4 MNQ +80/-160, unless 'only'):
  coin          coin every day (baseline)
  rdm_shape     RDM side at 09:45 with the prop shape +80/-160 4 MNQ, 60-min hold
  rdm_own       RDM's own exit: stop 0.5 ATR, hold to 15:55, MNQ sized so the stop is ~$640 (1..20)
  rdm_own_hv    rdm_own on high-vol days only
  rdm_only      rdm_own and NO trade on other days
  placebo       rdm_own exit, but a coin side on RDM days (20 runs): rdm_own must beat most of them
First: trade-level check that this port matches rdm.py (R per trade by period).
    python prop\\rdm_prop.py     (~15-30 min)  -> prop\\rdm_prop_results.txt
"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "dfr")); sys.path.insert(0, H)
import accounts
from accounts import ACC, run_eval
from audit import trade, table, Acct, funded_timed, BASE, J, USD
PRO = ACC["Pro"]; NACC = 20; RISK = 640.0; COST = BASE["cost"]
K9, K945, K930, K16, K1555 = J(9, 0), J(9, 45), J(9, 30), J(16, 0), J(15, 55)
OUT = []
def say(x=""): print(x, flush=True); OUT.append(x)


def own(s, k, side, sl):
    """enter at the 09:45 open (= close of 09:44), stop sl pts, hold to 15:55 -> (pts after cost, worst open pts)"""
    h, l, c = s["h"], s["l"], s["c"]; e = c[k - 1]; worst = 0.0
    for m in range(k, K1555):
        adv = (e - l[m]) if side == 1 else (h[m] - e); worst = max(worst, min(adv, sl))
        if adv >= sl: return -sl - COST, -sl
    return (c[K1555 - 1] - e) * side - COST, -worst


def signals(S):
    rng = np.array([s["h"][K930:K16].max() - s["l"][K930:K16].min() for s in S])
    atr = np.full(len(S), np.nan); atrm = np.full(len(S), np.nan)
    for i in range(14, len(S)): atr[i] = rng[i - 14:i].mean()
    for i in range(74, len(S)): atrm[i] = np.nanmedian(atr[i - 60:i])
    sig = {}
    for i in range(1, len(S)):
        if np.isnan(atr[i]): continue
        s, p = S[i], S[i - 1]
        yd = np.sign(p["c"][K16 - 1] - p["o"][K930]); td = np.sign(s["o"][K945] - s["o"][K9])
        if yd == 0 or td == 0 or yd == td: continue
        sig[i] = (int(td), atr[i], bool(atr[i] > atrm[i]) if not np.isnan(atrm[i]) else False)
    return sig


class Masked(Acct):
    """no trade on days where mask is False"""
    def __init__(self, T, sides, mask): super().__init__(T, sides); self.m = mask
    def __getitem__(self, i): return super().__getitem__(i) if self.m[i] else []


def study(T, starts, months, rng, side_fn, mask=None, n=NACC):
    if not starts: return dict(net=np.nan, lo=np.nan, hi=np.nan, funded=np.nan, payout=np.nan, back=np.nan)
    per = []; fund = []; pays = []
    for i in starts:
        tot = 0.0
        for _ in range(n):
            sd = side_fn(rng); a = Masked(T, sd, mask) if mask is not None else Acct(T, sd); f0 = run_eval(a, i, PRO)
            p = sum(x[1] for x in funded_timed(a, f0, PRO)) if f0 is not None else 0.0
            fund.append(f0 is not None); pays.append(p); tot += p
        per.append(tot / n - PRO["price"])
    per = np.array(per); m = np.array(months); um = np.unique(m); g = {u: per[m == u] for u in um}
    bs = [np.concatenate([g[u] for u in rng.choice(um, len(um))]).mean() for _ in range(1000)]; pays = np.array(pays)
    return dict(net=per.mean(), lo=np.percentile(bs, 5), hi=np.percentile(bs, 95), funded=np.mean(fund), payout=np.mean(pays > 0), back=pays.mean() / PRO["price"])


def row(name, r):
    return (f"{name:28} net {r['net']:+6.0f}  90% CI [{r['lo']:+5.0f}, {r['hi']:+5.0f}]  funded {r['funded']:4.0%}  "
            f"payout {r['payout']:4.0%}  $ back per $1 {r['back']:4.2f}")


if __name__ == "__main__":
    from dfr_zones import load
    S = load(); N = len(S); d = [s["d"] for s in S]; yr = np.array([x.year for x in d]); mo = np.array([x.year * 12 + x.month for x in d])
    rng = np.random.default_rng(41); sig = signals(S)
    say(f"RDM in Lucid Pro 25K. Data {d[0]:%Y-%m-%d} .. {d[-1]:%Y-%m-%d}. RDM days: {len(sig)} of {N} ({len(sig) / N:.0%}).")

    coinT = table(S, BASE)
    shapeT = coinT.copy(); ownT = coinT.copy(); hv = np.zeros(N, bool); isig = np.zeros(N, bool); fixed = np.full(N, -1)
    Rr = {}
    for i, (side, atr, hvi) in sig.items():
        s = S[i]; sl = 0.5 * atr; n = int(np.clip(round(RISK / (sl * USD)), 1, 20)); isig[i] = True; hv[i] = hvi; fixed[i] = 0 if side == 1 else 1
        for j, sd in enumerate((1, -1)):
            p, w = trade(s, K945, sd, 80, 160, COST, 0.0); shapeT[i, j] = (p * 4 * USD, w * 4 * USD)
            p, w = own(s, K945, sd, sl); ownT[i, j] = (p * n * USD, w * n * USD)
            if sd == side: Rr[i] = p / sl

    say("\n0. PORT CHECK - RDM own exit (0.5 ATR stop, hold to 15:55), R per trade, all days / high-vol days")
    for y0, y1 in ((2012, 2019), (2020, 2022), (2023, 2024), (2025, 2026)):
        for lab, sel in (("all", lambda i: True), ("high vol", lambda i: hv[i])):
            r = np.array([Rr[i] for i in Rr if y0 <= yr[i] <= y1 and sel(i)])
            if len(r) > 10: say(f"   {y0}-{y1} {lab:8} n {len(r):4d}  avg R {r.mean():+.3f}  t {r.mean() / (r.std(ddof=1) / np.sqrt(len(r))):+5.2f}  win {np.mean(r > 0):5.1%}")
    say("   (rdm.py: 0.5 ATR / high vol, 2012-19 +0.15 R, 2020-26 +0.14 R)")

    full = lambda y0, y1: [i for i in range(N) if y0 <= yr[i] <= y1 and i + 60 + accounts.HZ <= N]
    parts = {"2023-24": full(2023, 2024), "2025": full(2025, 2025), "2019-22": full(2019, 2022)}
    coin = lambda r: r.integers(0, 2, N)
    sigside = lambda r: np.where(fixed >= 0, fixed, r.integers(0, 2, N))
    hvT = coinT.copy(); hvT[hv] = ownT[hv]; hvfixed = np.where(hv, fixed, -1)
    ways = [("coin", coinT, coin, None), ("rdm_shape", shapeT, sigside, None), ("rdm_own", ownT, sigside, None),
            ("rdm_own_hv", hvT, lambda r: np.where(hvfixed >= 0, hvfixed, r.integers(0, 2, N)), None),
            ("rdm_only", ownT, sigside, isig)]
    say("\n1. LUCID PRO ACCOUNTS (net per account bought, 20 accounts per start day)")
    nets = {}
    for part, st in parts.items():
        say(f"   starts {part} (n {len(st)})")
        for nm, T, fn, mask in ways:
            r = study(T, st, mo[st], rng, fn, mask); nets[(nm, part)] = r["net"]; say(row(f"      {nm}", r))
    say("\n2. PLACEBO - rdm_own exit with a coin side on RDM days, 20 runs (2023-24 and 2025 starts)")
    for part in ("2023-24", "2025"):
        st = parts[part]
        if not st: continue
        pl = [study(ownT, st, mo[st], np.random.default_rng(500 + k), coin, n=5)["net"] for k in range(20)]
        say(f"   {part}: placebo mean {np.mean(pl):+.0f}, 90th pct {np.percentile(pl, 90):+.0f}; rdm_own {nets[('rdm_own', part)]:+.0f} beats {np.mean(nets[('rdm_own', part)] > np.array(pl)):.0%}")
    say("\nRead: RDM helps the prop only if rdm_own (or rdm_shape) beats coin in every period AND beats >= 95% of the placebo.")
    open(os.path.join(H, "rdm_prop_results.txt"), "w").write("\n".join(OUT) + "\n")
