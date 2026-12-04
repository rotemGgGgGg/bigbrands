"""Lucid Pro 25K - the whole business, per $81 spent (user's rules, 04.12.2026; change RULES if Lucid changes them):
  EVAL   : $81, target +$1,250, max loss $1,000 (EOD trailing), max 2 minis = 20 micros. Plan: ONE trade, all in
           (20 MNQ = $40/pt): +31.25 pts before -25 pts -> passed, else lost the $81.
  FUNDED : max loss $1,000 EOD trailing (stops trailing at +$100), DLL $600 (on), consistency 40% (best day <= 40% of the
           cycle's profit), >= 3 trading days and >= $250 profit per cycle; withdraw what is above the buffer
           (>= $500 request, first <= $1,000, later <= $1,500; confirmed by Lucid support 06.12.2026), 90% to you. The account keeps trading after each payout.
Value of one $81 purchase = P(eval) x E[all payouts until the funded account dies or the horizon ends] - $81."""
import numpy as np

RULES = dict(fee=81.0, ev_tgt=1250.0, ev_mll=1000.0, ev_micros=20, mll=1000.0, lock=100.0, dll=600.0, cons=0.40,
              min_days=3, min_cycle=250.0, buffer=1100.0, min_req=500.0, first_cap=1000.0, cap=1500.0, split=0.90, horizon=120)
USD = 2.0                                                          # $ per point per MNQ


def funded(days, start, R=RULES):
    """days[i] = list of (pnl $, worst open $ during that trade) in order. -> (total paid to you $, n payouts, blown)"""
    bal = peak = 0.0; floor = -R["mll"]; paid = 0.0; npay = 0; cyc = []; i = start
    while i < min(len(days), start + R["horizon"]):
        d = 0.0
        for pnl, w in days[i]:
            if bal + d + w <= floor: return paid, npay, True
            if d + w <= -R["dll"]: d = -R["dll"]; break               # DLL: flattened, day over
            d += pnl
            if d <= -R["dll"]: break
        bal += d; i += 1
        if days[i - 1]: cyc.append(d)
        if bal <= floor: return paid, npay, True
        peak = max(peak, bal); floor = min(peak - R["mll"], R["lock"])
        prof = sum(cyc)
        if len(cyc) >= R["min_days"] and prof >= R["min_cycle"] and max(cyc) <= R["cons"] * prof:
            req = bal - R["buffer"]
            req = min(req, R["first_cap"] if npay == 0 else R.get("cap", 1e9))
            if req >= R["min_req"]: paid += req * R["split"]; bal -= req; npay += 1; cyc = []
    return paid, npay, False
