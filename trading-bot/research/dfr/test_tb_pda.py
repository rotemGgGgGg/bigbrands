"""Hand-built sessions with known answers for tb_pda.py (run: python dfr/test_tb_pda.py)."""
import numpy as np, pandas as pd
import tb_pda as T


def sess(date, o, h, l, c, bars=None, C=10500.0, M=10000.0, Sx=102.0):
    """daily candle (o, h, l, c): open at minute 0, high at minute 100, low at 200, close from 300 on.
    bars={minute: (high, low, close)} adds later minutes; flat elsewhere at the last close."""
    H = np.empty(1380); Lo = np.empty(1380); Cl = np.empty(1380); last = o
    for m in range(1380):
        if m == 100: H[m], Lo[m], Cl[m] = h, min(o, c), h
        elif m == 200: H[m], Lo[m], Cl[m] = max(o, c), l, l
        elif m == 300: H[m], Lo[m], Cl[m] = c, c, c
        elif bars and m in bars: H[m], Lo[m], Cl[m] = bars[m]
        else: H[m] = Lo[m] = Cl[m] = last
        last = Cl[m]
    return dict(d=pd.Timestamp(date), o=np.r_[o, Cl[:-1]], h=H, l=Lo, c=Cl, C=C, M=M, Sx=Sx)


def check(name, got, want, tol=1e-6):
    ok = (got == want) if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}")
    return ok


def build(today_bars, Sx=102.0):
    """Tuesdays Sep 1 / 8 / 15 2026 with known wicks, other weekdays far above (10480-10520); today = Tue Sep 22."""
    S = []
    for d in pd.bdate_range("2026-08-31", "2026-09-21"):
        if d.weekday() == 1:
            lo = {1: 9850.0, 8: 9700.0, 15: 10100.0}[d.day]
            S.append(sess(d, lo + 40, lo + 60, lo, lo + 50))    # upper wick lo+50..lo+60, lower wick lo..lo+40
        else:
            S.append(sess(d, 10500, 10520, 10480, 10500))
    S.append(sess("2026-09-22", 10000, 10000, 10000, 10000, bars=today_bars, Sx=Sx))
    T.prep(S, {})
    return S, len(S) - 1


res = []
print("tb_pda tests")
res.append(check("1 upper wick zone", T.candle_zones(100, 110, 90, 105)[0], (105, 110)))
res.append(check("1 lower 'no wick' -> body + wick", T.candle_zones(100, 110, 99, 105)[1], (99, 105)))

WIN = {1000: (9990, 9905, 9906), 1010: (10105, 9906, 10100)}
S, i = build(WIN)
res.append(check("2 '5c' = the previous Tuesdays", [str(S[k]["d"].date()) for k in T.matching(S, i, "5c", 1)], ["2026-09-15", "2026-09-08", "2026-09-01"]))
res.append(check("2 '200w' = the same 3 here", len(T.matching(S, i, "200w", 1)), 3))
res.append(check("2 Mondays for the other-weekday control", [S[k]["d"].weekday() for k in T.matching(S, i, "5c", 0)], [0, 0, 0, 0]))

# Tuesday zones: Sep 1 up 9900-9910 / dn 9850-9890, Sep 8 up 9750-9760 / dn 9700-9740, Sep 15 up 10150-10160 / dn 10100-10140.
# Open 10000: closest = Sep 1 upper 9900-9910 (90 pt) -> long. AVP '-1' = 10000 - 102 +/- 10.2 = 9887.8-9908.2 -> overlap 9900-9908.2.
P = T.plan(S, i, "200w", 1, "18:00", "avp")
res.append(check("3 long", P["d"], 1))
res.append(check("3 closest zone = Sep 1 upper wick", (P["zone"], str(S[P["src"]]["d"].date())), ((9900.0, 9910.0), "2026-09-01")))
res.append(check("3 AVP zone '-1'", P["avp"], "-1"))
res.append(check("3 entry 'avp' = top of the overlap 9908.2", P["e"], 9908.2))
res.append(check("3 next time-based level above = Sep 15 lower zone 10100", P["nxt"], 10100.0))
res.append(check("4 entry 'zone' = top of the time-based zone 9910", T.plan(S, i, "200w", 1, "18:00", "zone")["e"], 9910.0))

r = T.trade(S[i], P, "candle", "next")
res.append(check("5 candle stop 9899.5 -> risk 8.7", r[1], 8.7))
res.append(check("5 filled at minute 1000", r[2], 1000))
res.append(check("5 target 10100 hit -> (191.8 - 1) / 8.7", r[0], (191.8 - 1) / 8.7))
r = T.trade(S[i], P, "avp", "2R")
res.append(check("6 avp stop 9887.8 - 2 ticks = 9887.3 -> risk 20.9", r[1], 20.9))
res.append(check("6 2R = 9950 hit -> (41.8 - 1) / 20.9", r[0], (41.8 - 1) / 20.9))
res.append(check("7 next1R = 10100 too", T.trade(S[i], P, "candle", "next1R")[0], (191.8 - 1) / 8.7))
r = T.trade(S[i], T.plan(S, i, "200w", 1, "18:00", "zone"), "candle", "15:45")
res.append(check("7b entry 9910, held to 15:45 close 10100? no - 15:45 = no target -> close", r[0], (10100 - 9910 - 1) / 10.5))

S2, i2 = build({1000: (9990, 9908.0, 9909)})
res.append(check("8 less than 2 ticks through is not a fill", T.trade(S2[i2], T.plan(S2, i2, "200w", 1), "candle", "2R"), None))
S3, i3 = build({1000: (9990, 9890, 9895)})
res.append(check("9 stopped in the fill minute", T.trade(S3[i3], T.plan(S3, i3, "200w", 1), "candle", "2R")[0], (9899.5 - 9908.2 - 1) / 8.7))

S4, i4 = build(WIN, Sx=40.0)          # ladders 9956-9964 / 9916-9924 / 9876-9884: none overlaps 9900-9910
res.append(check("10 no AVP overlap -> no setup", T.plan(S4, i4, "200w", 1), None))
res.append(check("10 NO AVP control -> entry 9910", T.plan(S4, i4, "200w", 1, use_avp=False)["e"], 9910.0))
S5, i5 = build({929: (9906, 9905, 9905), **WIN})
res.append(check("11 start 09:30, price 9905 inside Sep 1 upper -> skipped; Sep 1 LOWER wick not allowed for a long; Sep 8 upper 9750-9760 has no AVP -> no setup", T.plan(S5, i5, "200w", 1, "09:30"), None))
res.append(check("11b ... without the AVP condition the long comes from Sep 8 upper wick 9750-9760", T.plan(S5, i5, "200w", 1, "09:30", use_avp=False)["zone"], (9750.0, 9760.0)))
res.append(check("11 start 18:00 the same day still has the setup", T.plan(S5, i5, "200w", 1, "18:00") is not None, True))
res.append(check("12 Monday candles (above) -> short", T.plan(S, i, "200w", 0, use_avp=False)["d"], -1))
res.append(check("13 1c = only the last Tuesday", T.matching(S, i, "1c", 1), [S.index(next(s for s in S if str(s["d"].date()) == "2026-09-15"))]))
# 14. back-adjustment: a roll on Mon 2026-09-14 with a +300 gap (old contract closes 10000, new opens 10300).
#     A Tuesday candle before the roll (Sep 8, lower wick 9700-9740 raw) must appear 300 higher on Sep 22 = 10000-10040.
R = []
for d in pd.bdate_range("2026-09-01", "2026-09-22"):
    base = 10000.0 if d < pd.Timestamp("2026-09-14") else 10300.0
    if str(d.date()) == "2026-09-08": R.append(sess(d, 9740, 9760, 9700, 9750))
    else: R.append(sess(d, base, base + 5, base - 5, base))
R[0]["o"][0] = R[0]["c"][-1]
k14 = next(k for k, s in enumerate(R) if str(s["d"].date()) == "2026-09-14")
T.prep(R, {k14: 300.0})
k8 = next(k for k, s in enumerate(R) if str(s["d"].date()) == "2026-09-08"); k22 = len(R) - 1
res.append(check("14 AVP inputs moved by the gap on the roll day", R[k14]["C"], 10500.0 + 300.0))
res.append(check("14 Sep 8 lower wick seen from Sep 22 = 10000-10040", T.zones_of(R, k8, k22)[1], (10000.0, 10040.0)))
res.append(check("14 a candle after the roll is not shifted", T.zones_of(R, k14 + 1, k22)[0], R[k14 + 1]["zones"][0]))
# 15. cluster pick: near edges (tops of zones below price) Sep 1 9910, Sep 8 9760, Sep 15 (above) ... add a Tuesday whose
#     upper zone top is 9765 -> Sep 8 (9760) and it (9765) form a cluster; 'near' still takes Sep 1 (9910, closest).
C = []
for d in pd.bdate_range("2026-08-24", "2026-09-22"):
    if d.weekday() == 1 and d < pd.Timestamp("2026-09-22"):
        lo = {25: 9705.0, 1: 9850.0, 8: 9700.0, 15: 10100.0}[d.day]
        C.append(sess(d, lo + 40, lo + 60, lo, lo + 50))
    else: C.append(sess(d, 10500, 10520, 10480, 10500))
C.append(sess("2026-09-22", 10000, 10000, 10000, 10000, bars=WIN, Sx=102.0)); T.prep(C, {}); ic = len(C) - 1
Zc = [(k, z, kind) for k in T.matching(C, ic, "200w", 1) for z, kind in zip(T.zones_of(C, k, ic), ("up", "dn"))]
res.append(check("15 near = Sep 1 upper 9900-9910", T.pick_zone(Zc, 10000.0, "near")[1], (9900.0, 9910.0)))
res.append(check("15 cluster = Aug 25 upper 9755-9765 (Sep 8 top 9760 within 10 pt; the closer of the two)", T.pick_zone(Zc, 10000.0, "cluster")[1], (9755.0, 9765.0)))
res.append(check("15 no cluster when the other edge is 11 pt away", T.pick_zone([(0, (9750.0, 9760.0), "up"), (1, (9760.0, 9771.0), "up")], 10000.0, "cluster"), None))
res.append(check("15 a zone that contains price is never picked", T.pick_zone([(0, (9990.0, 10010.0), "up"), (1, (9900.0, 9910.0), "up")], 10000.0, "near")[1], (9900.0, 9910.0)))
# 16. the user's wick rule: a lower wick below price is never a long; an upper wick above price is never a short
res.append(check("16 lower wick below price -> no long", T.pick_zone([(0, (9900.0, 9910.0), "dn")], 10000.0, "near"), None))
res.append(check("16 upper wick above price -> no short", T.pick_zone([(0, (10090.0, 10100.0), "up")], 10000.0, "near"), None))
res.append(check("16 lower wick above price -> short", T.pick_zone([(0, (10090.0, 10100.0), "dn")], 10000.0, "near")[1], (10090.0, 10100.0)))
P16 = T.plan(S, i, "200w", 1)
res.append(check("16 long target = next LOWER wick above (Sep 15 lower 10100)", P16["nxt"], 10100.0))
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
