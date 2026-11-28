"""Hand-built sessions with known answers for ote_core (run: python dfr/test_ote_core.py). Price 10,000 -> leg threshold 25 pt."""
import numpy as np
import ote_core as K


def session(bars, C=10000.0, base=10000.0):
    """bars: {minute: (high, low, close)}; every other minute is flat at the previous close."""
    h = np.full(1380, base); l = np.full(1380, base); c = np.full(1380, base); last = base
    for m in range(1380):
        if m in bars: h[m], l[m], c[m] = bars[m]; last = c[m]
        else: h[m] = l[m] = c[m] = last
    return dict(h=h, l=l, c=c, o=c.copy(), C=C)


def check(name, got, want, tol=1e-6):
    ok = (got == want) if not isinstance(want, float) else abs(got - want) < tol
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}")
    return ok


UP = {940: (10030, 10000, 10030), 941: (10040, 10030, 10040)}       # leg A 10000 (minute 360) -> B 10040 (minute 941)
E_L = 10040 - 0.705 * 40                                              # 10011.8
ST_L, TP_L = 10000 - 0.5, 10040 + 0.27 * 40                          # 9999.5, 10050.8

results = []
print("ote_core tests")
# 1. basic long winner
s = session({**UP, 942: (10040, 10011, 10012), 943: (10052, 10012, 10050)})
ev = [x for x in K.scan(s) if x["d"] == 1]; results.append(check("1 one long fill (the 10011->10040 drop also makes a legit short leg)", len(ev), 1))
pts, R, xm = K.base_trade(s, ev[0]); results.append(check("1 entry price", round(ev[0]["e"], 6), round(E_L, 6)))
results.append(check("1 target hit -> points", round(pts, 6), round(TP_L - E_L, 6))); results.append(check("1 exit minute", xm, 943))
results.append(check("1 R = entry - stop", round(R, 6), round(E_L - ST_L, 6)))
# 2. fill minute also runs through the stop -> loss in that minute (rule 2 + 3)
s = session({**UP, 942: (10040, 9999, 10005)})
ev = K.scan(s); results.append(check("2 fill counted although the bar passes A", len(ev), 1))
pts, R, xm = K.base_trade(s, ev[0]); results.append(check("2 stopped in the fill minute", round(pts, 6), round(ST_L - E_L, 6)))
results.append(check("2 exit minute = fill minute", xm, 942))
# 3. bar passes A but not the stop: fill, not stopped, later target
s = session({**UP, 942: (10040, 9999.8, 10010), 943: (10055, 10010, 10055)})
ev = K.scan(s); pts, R, xm = K.base_trade(s, ev[0]); results.append(check("3 survives (A passed, stop not), target later", round(pts, 6), round(TP_L - E_L, 6)))
# 4. A and B in the same minute -> never traded (rule 1)
s = session({940: (10030, 9990, 10030), 941: (10030, 10001, 10005)})
results.append(check("4 same-minute leg not traded", len(K.scan(s)), 0))
# 5. target inside the fill minute is NOT taken; flat to the close
s = session({**UP, 942: (10060, 10011, 10020)})
ev = K.scan(s); pts, R, xm = K.base_trade(s, ev[0])
results.append(check("5 no target in the fill minute -> close at 15:44", round(pts, 6), round(10020 - E_L, 6))); results.append(check("5 exit minute 1304", xm, 1304))
# 6. stop and target in the same later minute -> stop first
s = session({**UP, 942: (10040, 10011, 10012), 943: (10052, 9999, 10000)})
ev = K.scan(s); pts, R, xm = K.base_trade(s, ev[0]); results.append(check("6 stop first inside a minute", round(pts, 6), round(ST_L - E_L, 6)))
# 7. only 1 tick through the limit -> no fill with thru=2
s = session({**UP, 942: (10040, E_L - 0.25, 10012)})
results.append(check("7 one tick through is not a fill", len(K.scan(s)), 0))
# 8. fill before 09:30 is outside the window
s = session({600: (10030, 10000, 10030), 601: (10040, 10030, 10040), 602: (10040, 10011, 10012)})
results.append(check("8 fill at 04:02 not counted", len(K.scan(s)), 0))
# 9. short mirror of test 1
DN = {940: (10000, 9970, 9970), 941: (9970, 9960, 9960)}
s = session({**DN, 942: (9989, 9960, 9988), 943: (9988, 9948, 9950)})
ev = [x for x in K.scan(s) if x["d"] == -1]; results.append(check("9 one short fill", len(ev), 1))
pts, R, xm = K.base_trade(s, ev[0]); e_s = 9960 + 0.705 * 40
results.append(check("9 short target points", round(pts, 6), round(e_s - (9960 - 0.27 * 40), 6)))
# 10. a used leg is not traded twice
s = session({**UP, 942: (10040, 10011, 10012), 943: (10052, 10012, 10050), 944: (10050, 10011, 10012)})
results.append(check("10 the leg 10000->10040 is traded once", len([x for x in K.scan(s) if x["A"] == 10000 and x["B"] == 10040]), 1))
ev = K.scan(s); results.append(check("10 later fills are other, newer legs", sorted({(x["A"], x["B"]) for x in ev}), sorted({(10000.0, 10040.0), (10040.0, 10011.0), (10011.0, 10052.0)})))
# 11. one position at a time
rows = [dict(j=5, xm=10), dict(j=8, xm=9), dict(j=10, xm=12), dict(j=11, xm=20)]
results.append(check("11 one at a time keeps j 5 and 11", [r["j"] for r in K.one_at_a_time(rows)], [5, 11]))
# 12. leg below the threshold is ignored (20 pt < 25 pt)
s = session({940: (10015, 10000, 10015), 941: (10020, 10015, 10020), 942: (10020, 10005, 10006)})
results.append(check("12 leg smaller than 0.25% ignored", len(K.scan(s)), 0))
# 13. rule 6: the minute that makes B closes already below the entry -> no resting limit, no trade
s = session({940: (10030, 10000, 10030), 941: (10040, 10005, 10006), 942: (10010, 9999.8, 10001)})
results.append(check("13 leg to 10040 closed through its entry -> no long on it", len([x for x in K.scan(s) if x["d"] == 1 and x["B"] == 10040]), 0))
results.append(check("13b the older leg to 10030 was resting -> its fill counts", len([x for x in K.scan(s) if x["d"] == 1 and x["B"] == 10030]), 1))
# 14. rule 6 mirror for a short
s = session({940: (10000, 9970, 9970), 941: (9995, 9960, 9994), 942: (10000.2, 9990, 9999)})
results.append(check("14 leg to 9960 closed through its entry -> no short on it", len([x for x in K.scan(s) if x["d"] == -1 and x["B"] == 9960]), 0))
print(f"\n{sum(results)} of {len(results)} checks passed")
raise SystemExit(0 if all(results) else 1)
