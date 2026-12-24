"""The one-account plan: 08:45-10:05, last entry before 12:00, target 10, stop 250, one add; evaluation 5 / 7 / 10 MNQ by the room (under $5,500 / to $7,500 / above), funded 5. Whole period, start weeks followed 24 months, real ticks.   python one_final.py"""
import numpy as np, pandas as pd, more as M, speed as S, one as A, factory as FA
R = S.R["150K"]; C = (10, 250, 1, 20)
def follow(D, pol):                                                                       # one account until it is lost -> lost day or None, payouts, day the evaluation passed
    e1, e2, e3, f1, f0 = pol; bal = hi = best = 0.; fl = -R["ml"]; st = k = 0; pay = []; ps = None
    for t, tr in D:
        room = bal - fl; n = (e1 if room < 5500 else e2 if room < 7500 else e3) if not st else (f0 if room < 3500 else f1); b0 = bal; bal, fl, hi, dead = FA.day(R, tr, n, bal, fl, hi, R["ml"], R["flock"] if st else R["elock"], bool(st)); k += 1
        if dead: return t, pay, ps
        hi = max(hi, bal); fl = max(fl, min(R["flock"] if st else R["elock"], hi - R["ml"]))
        if not st:
            best = max(best, bal - b0)
            if bal >= R["target"] and k >= 2 and best <= .5 * bal: st = 1; ps = t; bal = hi = 0.; fl = -R["ml"]
        elif bal - R["buffer"] >= R["pmin"]: pay.append((t, .9 * (bal - R["buffer"]))); bal = R["buffer"]
    return None, pay, ps
if __name__ == "__main__":
    for nm, w in (("09:00-10:05 to 13:00", (540, 605, 175)), ("08:45-10:05 to 12:00", (525, 605, 115))):
        S.SETS[nm] = ((w,), C, {}); V = S.weeks("raw", nm)[0]; T = M.st("raw", M.window("raw", w, cfg=C)); T = M.st("raw", M.join(M.window("raw", w, cfg=C))); print(f"\n{nm}: {T['n']} trades, {T['los']} losers, win {T['win']:.1%}, longest {T['long']}, average run {T['avg']:.0f}, mean {T['mean']:+.2f}, largest drop {T['dd']:.0f}")
        for pol in ((3, 3, 3, 3, 3), (8, 8, 8, 5, 5), (5, 7, 10, 5, 5), (5, 7, 10, 4, 4)):
            D = [(7 * j + q, t) for j, x in enumerate(V) for q, t in x]; l, p, ps = follow(D, pol); o = []
            for s in range(len(V) - 52): a, b, c = follow([(7 * j + q, t) for j, x in enumerate(V[s:s + 104]) for q, t in x], pol); o.append((a is not None, a is not None and not b, sum(y for _, y in b) - 200, b[0][0] / 30.4 if b else np.nan, sum(y for t, y in b if t <= 365) - 200))
            o = np.array(o, float); print(f"  {pol}: whole period {'lost month %.1f' % (l/30.4) if l else 'never lost'}, passed month {ps/30.4 if ps else 0:.1f}, first payout month {p[0][0]/30.4 if p else 0:.1f}, {len(p)} payouts, net ${sum(y for _, y in p)-200:,.0f} | {len(o)} start weeks, 24 months: lost before a payout {o[:,1].mean():.0%}, lost at any time {o[:,0].mean():.0%}, first payout median {np.nanmedian(o[:,3]):.1f} (from {np.nanmin(o[:,3]):.1f} to {np.nanmax(o[:,3]):.1f}), net median ${np.median(o[:,2]):,.0f}, worst ${o[:,2].min():,.0f}, late half ${np.median(o[len(o)//2:,2]):,.0f}, first year ${np.median(o[:,4]):,.0f}")
    import streak_search as Q, final as F, tick_engine as TT; TT.swap(); Q.WN.append((525, 605, 115)); X = F.run((*C, "not Wednesday", "day direction with"), len(Q.WN) - 1); p = (X.pts - .28 * (X.adds + 1)).values; z = (X.src == "ticks").values; print(f"\nticks: {len(p)} trades, {(p<=0).sum()} losers, mean {p.mean():+.2f}, longest {(np.diff(np.flatnonzero(np.r_[True, p<=0, True]))-1).max()} | last year on ticks {(p[z]<=0).sum()}/{z.sum()} {p[z].mean():+.2f}")
