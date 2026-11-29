"""Known-answer tests for lookback.py (run: python dfr/test_lookback.py)."""
import numpy as np, pandas as pd
import lookback as LB, tb_pda as TB

res = []
def check(name, got, want):
    ok = got == want if not isinstance(want, float) else (got is not None and abs(got - want) < 1e-6)
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: got {got}, want {want}"); res.append(ok)

def sess(date, base=10000.0, bars=None, C=10000.0, M=10000.0, Sx=100.0):
    """flat session at base; bars = {minute: (high, low, close)} (open of a minute = previous close)."""
    h = np.full(1380, base); l = np.full(1380, base); c = np.full(1380, base); last = base
    for m in range(1380):
        if bars and m in bars: h[m], l[m], c[m] = bars[m]
        else: h[m] = l[m] = c[m] = last
        last = c[m]
    return dict(d=pd.Timestamp(date), o=np.r_[base, c[:-1]], h=h, l=l, c=c, C=C, M=M, Sx=Sx)

print("lookback tests")
check("1 offsets 24h/3d", LB.offsets("24h", 4320), [1440, 2880, 4320])
check("1 offsets all/24h", LB.offsets("all", 1440), [90, 180, 270, 360, 450, 540, 630, 720, 810, 900, 990, 1080, 1170, 1260, 1350, 1440])
# sessions Fri 2026-10-16, Mon 19, Tue 20. On Mon the 24h mark (Sun 09:30) does not exist; on Tue it is Mon 09:30.
S = [sess("2026-10-16"), sess("2026-10-19"), sess("2026-10-20")]
TB.prep(S, {}); ix = LB.index_bars(S)
check("2 Tue 24h mark = Mon 09:30 (session 1, bar 186)", LB.marks(S, ix, 2, [1440]), [(1, 186)])
check("2 Mon 24h mark (Sun 09:30) does not exist", LB.marks(S, ix, 1, [1440]), [])
check("2 Mon 72h mark = Fri 09:30", LB.marks(S, ix, 1, [4320]), [(0, 186)])
check("2 Tue 12h mark = Mon 21:30 = session 2 bar 42", LB.marks(S, ix, 2, [720]), [(2, 42)])
check("2 a mark in the 17:00-18:00 break does not exist (Tue 09:30 - 16h30 = Mon 17:00)", LB.marks(S, ix, 2, [990]), [])
# 3. wick rule + ranking: Mon 09:30 candle (minutes 930-934 of session 1): O 10000 H 10020 L 9990 C 10010 -> upper 10010-10020, lower 9990-10000
S[1] = sess("2026-10-19", bars={930: (10020, 9990, 10010), 931: (10010, 10010, 10010), 932: (10010, 10010, 10010), 933: (10010, 10010, 10010), 934: (10010, 10010, 10010)}); TB.prep(S, {})
Z = LB.zones(S, 2, [(1, 186)])
check("3 zones of the marked candle", Z, [((10010.0, 10020.0), "up"), ((9990.0, 10000.0), "dn")])
check("3 price 10050: long from the UPPER wick only", [(z, d) for _, z, d in LB.ranked(Z, 10050.0)], [((10010.0, 10020.0), 1)])
check("3 price 9950: short from the LOWER wick only", [(z, d) for _, z, d in LB.ranked(Z, 9950.0)], [((9990.0, 10000.0), -1)])
# 4. back-adjustment: a roll of +300 on Tue moves Mon's candle up 300 when seen from Tue
S2 = [dict(x) for x in S]; TB.prep(S2, {2: 300.0})
check("4 Mon upper wick seen from Tue after a +300 roll", LB.zones(S2, 2, [(1, 186)])[0][0], (10310.0, 10320.0))
# 5. entry role on Tue: price 10050 at 09:29, Mon upper wick 10010-10020 -> long limit 10020, stop 10009.5 -> risk 10.5
S[2] = sess("2026-10-20", base=10050.0, bars={1000: (10050, 10015, 10016), 1010: (10080, 10016, 10075)}); TB.prep(S, {}); ix = LB.index_bars(S)
P = LB.plan(S, ix, 2, "entry", "24h", "24h", 1)
check("5 long", P["d"], 1); check("5 limit at the near edge 10020", P["e"], 10020.0); check("5 far edge 10010", P["far"], 10010.0)
r = TB.trade(S[2], P, "candle", "2R")
check("5 risk 10.5", r[1], 10.5); check("5 2R hit -> (21 - 1) / 10.5", r[0], 20 / 10.5)
# 6. entry+avp needs an AVP zone overlapping 10010-10020: ladder -1 = M - Sx = 9950 +/- 3 (Sx 30) -> none; Sx 35 -> -1 = 9965+-3.5 none; use M 10050, Sx 35: -1 = 10015 +/- 3.5 -> overlap 10011.5-10018.5
S[2]["C"] = 9000.0                                         # move the blue zone away (10000 +/- 15 overlapped the wick)
check("6 no AVP overlap -> no trade", LB.plan(S, ix, 2, "entry+avp", "24h", "24h", 1), None)
S[2]["M"], S[2]["Sx"] = 10050.0, 35.0
P = LB.plan(S, ix, 2, "entry+avp", "24h", "24h", 1)
check("6 AVP '-1' overlaps -> limit at the top of the overlap 10018.5", (P["avp"], P["e"]), ("-1", 10018.5))
# 7. stop role: AVP entry at the nearest AVP zone below price (-1 top 10018.5), stop beyond the lookback zone behind it
P = LB.plan(S, ix, 2, "stop", "24h", "24h", 1)
check("7 stop role: entry 10018.5, stop base = bottom of Mon's upper wick zone 10010", (P["e"], P["far"]), (10018.5, 10010.0))
# 8. shifted control moves the marks (no Mon 09:30 candle when shifted by 30 min)
check("8 shifted mark lands on another candle", LB.marks(S, ix, 2, [1440], shift=[30])[0] != (1, 186), True)
print(f"\n{sum(res)} of {len(res)} checks passed")
raise SystemExit(0 if all(res) else 1)
