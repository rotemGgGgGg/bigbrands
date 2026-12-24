"""The OpenMarket indicator against the research engine, trade by trade, on the same 1-minute NQ bars (bars only, no ticks). Runs range_streak.wrun.ts in node with a small stand-in
for the chart (check_indicator.mjs).      python check_indicator.py"""
import os, json, subprocess, numpy as np, pandas as pd, final as FI; B = FI.B; T = FI.T; TMP = os.environ["BT_TMP"]; T.DAY.clear()
X = B.frame("NQ"); X = X[X.index >= "2023-09-10"]; u = X.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT"); ok = ~u.isna(); X, u = X[ok], u[ok]
np.concatenate([u.tz_convert("UTC").as_unit("s").asi8[:, None].astype(float), X[["o", "h", "l", "c", "v"]].values], 1).astype(np.float64).tofile(os.path.join(TMP, "om_bars.bin"))
days = {str(d.date()) for d in B.DAYS[B.rows(B.SEL0, B.JUD1)]}
for v, (k, cfg) in enumerate(FI.V.items()):
    cfg = cfg if k == "A" else (cfg[0], 300, *cfg[2:]); a = FI.run(cfg); r = subprocess.run(["node", "--experimental-strip-types", "check_indicator.mjs", os.path.join(TMP, "om_bars.bin"), str(v)], capture_output=True, text=True, cwd=FI.S.H)
    if r.returncode: print(r.stderr[-1500:]); break
    j = json.loads(r.stdout); b = pd.DataFrame(j["trades"]); b = b[b.date.isin(days)]; m = a.merge(b, on=["date", "side"], how="outer", suffixes=("", "_om"), indicator=True); both = m[m._merge == "both"]
    print(f"{k}: engine {len(a)} trades, {(a.pts <= 0).sum()} losers, {a.pts.sum():+.0f} | indicator {len(b)} trades, {(b.pts <= 0).sum()} losers, {b.pts.sum():+.0f} | same trade {len(both)}, same minute {(both.minute == both.minute_om).sum()}, same exit minute {(both.exit == both.exit_om).sum()}, same points within 0.05: {(abs(both.pts - both.pts_om) < .05).sum()} | card: {j['card']}")
    d = m[(m._merge != "both") | (abs(m.pts - m.pts_om) >= .05)]; print(d.drop(columns=["src", "level"]).head(12).to_string() if len(d) else "   no differences")
