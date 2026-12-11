# Download status (Rotem's PC, 2026-12-10)

## Dukascopy: failed, nothing downloaded
`datafeed.dukascopy.com` (CNAME datafeed.66proxymity88.net, 194.8.15.180) times out on TCP 443 from this PC
(urllib `WinError 10060`, curl `(28) Connection timed out after 20015 ms`, Test-NetConnection failed), while
www.dukascopy.com and github.com connect fine. duka.py was stopped after ~15 min with no year finished.
Old leftovers in edge-data/duka: `USATECHIDXUSD_2012/2013/2014.npy`, 128 bytes each (empty, from 2026-12-01);
they would block a future USATECHIDXUSD Dukascopy download until deleted.

## HistData (multi/histdata_fetch.py XAUUSD GBPUSD SPXUSD): OK
npz lines printed by the script:
```
XAUUSD.npz: 6,189,770 minutes, 2009-03-15 .. 2026-11-13
GBPUSD.npz: 5,476,446 minutes, 2012-01-02 .. 2026-11-13
USA500IDXUSD.npz: 4,698,611 minutes, 2010-11-14 .. 2026-11-13
```
- Every year 2012-2025 and every month 2026-01..2026-11 downloaded for all three; no year failed.
- 2026-12: "not available yet" for all three (HistData: "There is no token ..."), expected mid-month.
- All three end 2026-11-13 although the 2026-11 zip downloaded: HistData's November file stops there.
- XAUUSD starts 2009 and SPXUSD 2010 because older HistData zips already on the PC (HISTDATA_COM_ASCII_* names)
  were included in the conversion; fxgold.py / gold_fvg.py start at 2012 since c06ebea.
- Files that were already on the PC are kept alongside the new DAT_ASCII_* downloads; duplicate minutes are dropped
  by the converter.

## Runs (commit c06ebea)
- `fxgold.py` -> fxgold_results.txt, 17 s. F1 DEAD, G1 DEAD, G2 (gold night 18:00 NY -> 08:00 London, long) PASS.
- `gold_fvg.py` -> gold_fvg_results.txt, 2 min 15 s. G3 DEAD.
