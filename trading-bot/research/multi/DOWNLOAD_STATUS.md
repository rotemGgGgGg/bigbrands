# Download status (Rotem's PC, 2026-12-10)

**Failed: no data downloaded.** Dukascopy's datafeed cannot be reached from this PC.

| Symbol | npz | First | Last | Minutes |
|---|---|---|---|---|
| GBPUSD, XAUUSD, XAGUSD, EURUSD, USDJPY, GBPJPY, EURJPY | not created | - | - | 0 |
| USA500IDXUSD | not attempted (same host) | - | - | 0 |

## Evidence
- `datafeed.dukascopy.com` resolves (CNAME to datafeed.66proxymity88.net, 194.8.15.180), but TCP 443 times out:
  - Python urllib: `URLError: [WinError 10060] A connection attempt failed ... connected host has failed to respond`
  - curl: `curl: (28) Connection timed out after 20015 milliseconds`
  - `Test-NetConnection 194.8.15.180 -Port 443`: TCP connect failed, ping timed out
- Same PC reaches `www.dukascopy.com` (Cloudflare) and `github.com` on 443 fine, so the internet works; only the datafeed host is blocked or down from this network.
- duka.py ran ~15 min with no year finished, so I stopped it. A full run would have written empty `<SYM>_<year>.npy` files, and the script skips existing past-year files on resume, so empty files would stick. Nothing new was written.
- Older leftovers in edge-data/duka: `USATECHIDXUSD_2012/2013/2014.npy`, 128 bytes each (empty, from a run on 2026-12-01, ~1.5 h per year). Same failure back then. They will block a future USATECHIDXUSD download until deleted.

## What is on this PC instead (edge-data/histdata, HistData.com 1-minute ASCII zips)
- SPXUSD: 2010-2025 (one per year; 2013 is there twice)
- XAUUSD: 2009-2016 and 2018-2019 (2017 missing, nothing after 2019)
- No GBPUSD / XAGUSD / EURUSD / USDJPY / GBPJPY / EURJPY.

## fxgold.py output (git a1122b9)
```
Pound and gold, pre-registered (fxgold/PLAN.md). Data C:\Users\User/edge-data\duka. Choice 2012-19, judged 2020-end. Returns after costs.

F1 GBPUSD month-end 16:00 London fix, sign = S&P 500 month to date
  skipped: missing C:\Users\User/edge-data\duka\GBPUSD.npz: run python trading-bot/research/multi/duka.py GBPUSD
  skipped: missing C:\Users\User/edge-data\duka\XAUUSD.npz: run python trading-bot/research/multi/duka.py XAUUSD
```
exit 0; fxgold_results.txt holds only these skip lines.
