"""GEX DAILY - today's Call Wall, Put Wall and Gamma Flip for NQ, from real QQQ open interest, plus a running scoreboard
of whether these levels actually hold. Run it every morning before the New York open (05:00-09:00 NY = 12:00-16:00 IL).

What it does
  1 open interest: QQQ options (OPRA.PILLAR statistics, open interest) for the latest day Databento has (usually the
    morning's publication; if not yet there, yesterday's - the date used is printed)
  2 spot and ratio: the last daily closes of QQQ (XNAS.ITCH) and NQ (front month) -> NQ points per QQQ point
  3 levels (Black-Scholes gamma x open interest x 100 x spot^2, calls +, puts -, IV = latest VXN if known, else 22 %):
      CW / PW / FLIP     call wall, put wall, gamma flip over expiries <= 7 days
      CW0 / PW0 / FLIP0  the same for the nearest expiry only (0DTE)
    printed as ONE line to paste into the TradingView indicator gex/gex_levels.pine, saved to gex/levels/<date>.txt and
    appended to gex/history.csv
  4 scoreboard: every earlier day in history.csv is scored once on NQ 1-minute bars (09:30-16:00 NY): did price touch
    the level, and after the first touch did it go 20 pts back the expected way (a wall above the 09:30 open = resistance,
    below = support; the flip either way) before going 20 pts through? Next to it, the same score for 20 random levels
    per day at the same distance range - a level 'works' only if it holds clearly more often than random ones.
Cost: a few cents to well under $1 a day (printed before every download; the run stops if a day costs more than $2).
Key: DATABENTO_API_KEY in your own environment - never paste it anywhere.
    python gex\\gex_daily.py            -> the paste line + gex\\levels\\<date>.txt + scoreboard
    python gex\\gex_daily.py --score    only re-print the scoreboard (no download)"""
import os, sys, io, re, csv, json, datetime as dt, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "multi"))
sys.argv = [a for a in sys.argv]                                          # databento_nq reads argv for its own flags
import databento_nq as DB
DATA = os.path.join(os.path.expanduser(os.environ.get("EDGE_DATA", "~/edge-data")), "")
HIST, SCORES, LVDIR = os.path.join(H, "history.csv"), os.path.join(H, "scores.csv"), os.path.join(H, "levels")
MAXCOST = 2.0


def cost(q):
    return float(DB.call("metadata.get_cost", q, timeout=120))


def get(q, what):
    try: c = cost(q)
    except SystemExit as e:                                                   # 'end' after what Databento has: use its end
        m = re.search(r"available up to '([^']+)'", str(e))
        if not m: raise
        q = {**q, "end": m.group(1)[:19].replace(" ", "T")}; c = cost(q)
    print(f"   {what}: ${c:.3f}", flush=True)
    if c > MAXCOST: sys.exit(f"{what} would cost ${c:.2f} (> ${MAXCOST}) - stopped, nothing downloaded")
    raw = DB.call("timeseries.get_range", {**q, "encoding": "csv", "pretty_px": "true", "pretty_ts": "false", "map_symbols": "true", "compression": "none"})
    return list(csv.DictReader(io.StringIO(raw.decode())))


def end_of(dataset):
    try:
        r = json.loads(DB.call("metadata.get_dataset_range", {"dataset": dataset}, timeout=60)); return (r.get("end") or r.get("end_date"))[:19]
    except (SystemExit, Exception): return (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%S")


def osi(sym):
    s = sym.replace(" ", "")
    if len(s) < 15: return None
    try: return int("20" + s[-15:-9]), int(s[-8:]) / 1000.0, 1 if s[-9] == "C" else -1
    except ValueError: return None


def gamma(S, K, T, iv):
    T = np.maximum(T, 0.5 / 365); d1 = (np.log(S / K) + 0.5 * iv ** 2 * T) / (iv * np.sqrt(T))
    return np.exp(-0.5 * d1 ** 2) / np.sqrt(2 * np.pi) / (S * iv * np.sqrt(T))


def levels(df, S, day, iv):
    exp = pd.to_datetime(df.exp.astype(str)); df = df[exp >= day].copy(); exp = pd.to_datetime(df.exp.astype(str))
    df["dte"] = (exp - day).dt.days; df["T"] = (df.dte + 6.5 / 24) / 365; near = df[(df.strike > S * 0.93) & (df.strike < S * 1.07)]
    out = {}
    for tag, sub in (("", near[near.dte <= 7]), ("0", near[near.dte == near.dte.min()] if len(near) else near)):
        if not len(sub): continue
        g = gamma(S, sub.strike.values, sub["T"].values, iv) * sub.oi.values * 100 * S ** 2 * 0.01 * sub.cp.values
        sub = sub.assign(g=g); c = sub[sub.cp == 1].groupby("strike").g.sum(); p = sub[sub.cp == -1].groupby("strike").g.sum()
        grid = np.linspace(S * 0.95, S * 1.05, 601)
        tot = np.array([(gamma(x, sub.strike.values, sub["T"].values, iv) * sub.oi.values * 100 * x ** 2 * 0.01 * sub.cp.values).sum() for x in grid])
        sg = np.flatnonzero(np.diff(np.sign(tot)) != 0); flip = grid[sg[np.argmin(np.abs(grid[sg] - S))]] if len(sg) else np.nan
        out["CW" + tag], out["PW" + tag], out["FLIP" + tag] = float(c.idxmax()), float(p.idxmin()), float(flip)
    return out


def iv_now():
    try:
        V = pd.read_csv(os.path.join(DATA, "vxn.csv")); V.index = pd.to_datetime(V["DATE"], format="%m/%d/%Y")
        if (pd.Timestamp.today() - V.index.max()).days <= 10: return float(V["CLOSE"].iloc[-1]) / 100, f"VXN {V['CLOSE'].iloc[-1]:.1f} ({V.index.max().date()})"
    except Exception: pass
    return 0.22, "22 % (no recent VXN in $EDGE_DATA/vxn.csv)"


def last_close(dataset, sym, stype, start, end):
    rows = get(dict(dataset=dataset, symbols=sym, stype_in=stype, schema="ohlcv-1d", start=start, end=end), f"{sym} daily close")
    rows = [r for r in rows if r.get("close")]
    return (float(rows[-1]["close"]), rows[-1]["ts_event"]) if rows else (None, None)


def nq_minutes(day):
    """NQ 1-minute bars 09:30-16:00 New York of one trading day (Databento, cents)."""
    off = 4 if 3 <= day.month <= 10 else 5                                  # EDT / EST (good enough away from the switch weeks)
    a = (day + pd.Timedelta(hours=9, minutes=30 + off * 60)).strftime("%Y-%m-%dT%H:%M"); b = (day + pd.Timedelta(hours=16 + off)).strftime("%Y-%m-%dT%H:%M")
    rows = get(dict(dataset="GLBX.MDP3", symbols="NQ.v.0", stype_in="continuous", schema="ohlcv-1m", start=a, end=b), f"NQ 1-minute {day.date()}")
    return pd.DataFrame({k: [float(r[k]) for r in rows] for k in ("open", "high", "low", "close")})


def score_level(B, L, side_open):
    """'held' / 'broke' / 'none' / 'untouched'. side_open: +1 level above the open (resistance), -1 below (support)."""
    h, l = B.high.values, B.low.values; touch = np.flatnonzero((l <= L + 3) & (h >= L - 3))
    if not len(touch): return "untouched"
    i = touch[0]; exp_dir = -side_open                                       # resistance -> expect down, support -> up
    for j in range(i, len(h)):
        back = (L - l[j]) if exp_dir == -1 else (h[j] - L); through = (h[j] - L) if exp_dir == -1 else (L - l[j])
        if through >= 20: return "broke"
        if back >= 20: return "held"
    return "none"


def scoreboard(update=True):
    if not os.path.exists(HIST): print("no history yet"); return
    Hh = pd.read_csv(HIST, parse_dates=["day"]); Sc = pd.read_csv(SCORES, parse_dates=["day"]) if os.path.exists(SCORES) else pd.DataFrame(columns=["day", "level", "kind", "result"])
    today = pd.Timestamp(dt.date.today()); rng = np.random.default_rng(1)
    if update:
        for r in Hh[Hh.day < today].itertuples():
            if (Sc.day == r.day).any(): continue
            try: B = nq_minutes(r.day)
            except SystemExit as e: print("  ", e); break
            if len(B) < 300: continue
            o = B.open.values[0]; rows = []
            for k in ("CW", "PW", "FLIP", "CW0", "PW0", "FLIP0"):
                L = getattr(r, k, np.nan)
                if not np.isfinite(L): continue
                rows.append(dict(day=r.day, level=k, kind="real", result=score_level(B, L, 1 if L > o else -1)))
                for _ in range(20):
                    Lr = o + rng.choice([-1, 1]) * rng.uniform(max(10, abs(L - o) * 0.5), max(40, abs(L - o) * 1.5))
                    rows.append(dict(day=r.day, level=k, kind="random", result=score_level(B, Lr, 1 if Lr > o else -1)))
            Sc = pd.concat([Sc, pd.DataFrame(rows)], ignore_index=True)
        Sc.to_csv(SCORES, index=False)
    if not len(Sc): print("\nSCOREBOARD: nothing scored yet (needs at least one finished day)"); return
    print(f"\nSCOREBOARD - {Sc.day.nunique()} days scored. held = went 20 pts back the expected way before 20 pts through")
    print("   level  | touched | held  broke  none | held of touched  | random levels: held of touched")
    for k in ("CW", "PW", "FLIP", "CW0", "PW0", "FLIP0"):
        a = Sc[(Sc.level == k) & (Sc.kind == "real")]; b = Sc[(Sc.level == k) & (Sc.kind == "random")]
        if not len(a): continue
        ta, tb = a[a.result != "untouched"], b[b.result != "untouched"]
        ha = (ta.result == "held").mean() if len(ta) else np.nan; hb = (tb.result == "held").mean() if len(tb) else np.nan
        print(f"   {k:6s} | {len(ta):3d}/{len(a):3d} | {(a.result == 'held').sum():4d} {(a.result == 'broke').sum():6d} {(a.result == 'none').sum():5d} | {ha:15.0%} | {hb:15.0%}")
    print("   A level works only if 'held of touched' is clearly above the random column over many days (20+ touches).")


def main():
    if "--score" in sys.argv: return scoreboard(update=False)
    os.makedirs(LVDIR, exist_ok=True); now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    print(f"GEX DAILY | {now:%Y-%m-%d %H:%M} UTC")
    end = end_of("OPRA.PILLAR"); oi = []
    for back in (26, 74):                                                    # the last day's publication; wider only if empty (weekend)
        start = (dt.datetime.fromisoformat(end) - dt.timedelta(hours=back)).strftime("%Y-%m-%dT%H:%M")
        rows = get(dict(dataset="OPRA.PILLAR", symbols="QQQ.OPT", stype_in="parent", schema="statistics", start=start, end=end), f"QQQ open interest {start} -> {end[:16]}")
        for r in rows:
            if r.get("stat_type") != "9": continue
            o = osi(r.get("symbol", ""))
            if o: oi.append((dt.datetime.fromtimestamp(int(r["ts_event"]) / 1e9, dt.timezone.utc).date(), *o, float(r["quantity"])))
        if oi: break
    if not oi: sys.exit("no open-interest rows in that range - Databento may not have published yet; try again later")
    D = pd.DataFrame(oi, columns=["pub", "exp", "strike", "cp", "oi"]); pub = D.pub.max(); D = D[D.pub == pub]
    D = D.groupby(["exp", "strike", "cp"], as_index=False).oi.max()
    eq_end = end_of("XNAS.ITCH"); gl_end = end_of("GLBX.MDP3"); s0 = (pd.Timestamp(pub) - pd.Timedelta(days=7)).strftime("%Y-%m-%d")
    nq, tn = last_close("GLBX.MDP3", "NQ.v.0", "continuous", s0, gl_end)
    try: qqq, tq = last_close("XNAS.ITCH", "QQQ", "raw_symbol", s0, eq_end)
    except SystemExit as e: qqq = None; print(f"   QQQ close not available ({e}) - using the last known ratio")
    if not nq: sys.exit("could not get the NQ close")
    if qqq: ratio = nq / qqq
    else:
        prev = pd.read_csv(HIST) if os.path.exists(HIST) else None
        ratio = float(prev.ratio.iloc[-1]) if prev is not None and len(prev) else float(os.environ.get("GEX_RATIO", 41.35)); qqq = nq / ratio
    iv, ivtxt = iv_now(); day = pd.Timestamp(dt.date.today())
    lv = levels(D, qqq, day, iv)
    nqlv = {k: round(v * ratio / 0.25) * 0.25 for k, v in lv.items() if np.isfinite(v)}
    line = f"D={day.date()} " + " ".join(f"{k}={v:.2f}" for k, v in nqlv.items())
    print(f"\n   open interest published {pub} | {len(D):,} contracts | QQQ {qqq:.2f} | NQ {nq:.2f} | ratio {ratio:.3f} | IV {ivtxt}")
    print("   QQQ strikes: " + "  ".join(f"{k} {v:.1f}" for k, v in lv.items()))
    print("\n=== PASTE THIS LINE INTO THE TRADINGVIEW INDICATOR (Settings -> 'Paste today's line') ===")
    print(line)
    print("=" * 84)
    open(os.path.join(LVDIR, f"{day.date()}.txt"), "w").write(line + "\n")
    row = dict(day=day.date(), pub=pub, qqq=qqq, nq=nq, ratio=ratio, iv=iv, **{k: nqlv.get(k, np.nan) for k in ("CW", "PW", "FLIP", "CW0", "PW0", "FLIP0")})
    Hh = pd.read_csv(HIST) if os.path.exists(HIST) else pd.DataFrame()
    Hh = pd.concat([Hh[Hh.get("day", pd.Series(dtype=str)).astype(str) != str(day.date())] if len(Hh) else Hh, pd.DataFrame([row])], ignore_index=True)
    Hh.to_csv(HIST, index=False)
    scoreboard(update=True)


if __name__ == "__main__":
    main()
