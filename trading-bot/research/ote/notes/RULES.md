# Rule book - every claim with its source line (all.txt)

Tags: [MECH] can be coded as is | [FUZZY] needs a definition | [DISC] discretion, cannot be coded | [CONTRA] contradicts another line

## V1 (1-86)
- Instrument: NQ, and ES for SMT. Futures prop accounts (50K, leaderboard), L3, L71.
- Draw = the New Day Opening Gap (NDOG). "Really strong draw". L6, L19-20, L55-57. [FUZZY]: is it the 17:00 close to 18:00 open gap?
- Short at all-time highs is "rare"; "I'm really only looking for longs". L7, L35-36. Long bias. [MECH] if ATH = trend.
- Weekday: "Wednesday, we expect distribution mid-week". L8. [FUZZY]
- Sequence for trade 1 (short): manipulate up, sweep highs INTO an SMT (ES fails to make the high), L10-13 -> wait for the first range (the first dump) on the 5m, L15, L19-21 -> price rejects the 5m CISD, L22-23 -> do not enter the first range at ATH; enter the SECONDARY range, L24-25 -> valid range = "it reacted off a PDA", L26-27 -> entry at the 0.705, which was the CE of the 5m order block, L27-28. TP1, then re-entry. L29-30.
  - Summary in his words: "SMT, range gets reacted from, draw below, secondary range, take the entry". L31.
- Timeframes: 15m is NOT used for the OTE; the 5m is. L17-19. [CONTRA candidate: the first video said the 15m/1h FVG]
- Trade 2 (continuation long): "marking continuation ranges"; their lows are usually not swept = protected. L38-40. Entry at the 0.62 because of an EQ (equilibrium?) and a 15m FVG ("semi-mitigated"). In a strong continuation, take the 0.62 (price won't discount to the 0.705/0.79). L40-47. [MECH] candidate: fib choice by context.
  - Re-entry if price sweeps into the 0.705. L47.
- Trade 3 (overnight long): price comes down to the NDOG, taps it, rejects; "the NDOG is the only draw for the bears; once filled, no reason to go lower" -> low of day. L55-60. Range = "use the range that got made, wait for it to get mitigated, take the trade from the 0.705". L63-64. Confluence: a 5m order block and "E there", "E is super important". L65-68. [FUZZY] "E" = equilibrium? or EQ of the PDA?
- Management: does not move to break-even instantly when confident. L68-69.
- Daily context: "if we swept everything (PDH, ATH) and had a bullish NDOG, it gets filled and goes higher". Only mini continuation ranges or wait for NY. L76-78.
- "Dump -> remitigate -> higher, don't look for shorts." L80-81.

## V2 (87-130) - "3 most important things"
1. Ranges must align with the bias. At ATH, no shorts: "the setups might appear, but the win rate goes lower". L91-105. [MECH] bias = ATH/higher highs each day.
   - The example's bearish 1-hour range "gets stopped out"; the easiest level is the 0.705 because "it is a CISD and aligned with a PDA". L96-98. => RANGES ARE ALSO 1-HOUR. [CONTRA with V1 5m]
2. No PDA inside the range = don't take it. An Asia 1-hour range with everything mitigated ("50-minute(15?) we have nothing") -> skip. L107-114. => PDA must be INSIDE the range and unmitigated. [MECH] (that is what ote_lab does)
3. SMT (NQ vs ES) used to take AND to avoid: HTF SMT against the range = skip; SMT with the range = full confidence. L117-126. Bullish SMT definition: "ES didn't sweep and NQ did". L124. [MECH] needs ES data (we have it).

## V3 (131-235) - "the exact model, 300K", one A+ short (an Asia trade)
- Payout claims: 50K Futures, 4 Apex cycles, others; affiliate code for a prop firm. L133-134, L144-145. Conflict of interest (paid by the firm he promotes).
- Step 0: identify the TEMPORARY draw (inducement / liquidity) and the FULL draw. Wait for the temporary draw to be taken, then trade toward the full draw. L156-164. [FUZZY]: what counts as a draw? Asia inducement "creates the high/low of day". L159.
  - "Why would we take a range that hasn't swept inducement?" L160-161 = the valid-range sweep rule (ote_lab has it).
- Higher-TF context: a 1h range; the 0.705 hasn't been tapped; a 4h wick to sweep into ("HTF turtle soup") + a 4h order block = a strong reversal source. L166-175. Bearish reasons: SMT at the highs vs ES, the lows left behind, yesterday was consolidation. L176-180.
- A+ checklist: 1) draw, 2) valid range = rejected off the HTF entry zone (an hourly CISD/order block rejected from the 4h zone), 3) entry range. L190-191. "A little bit of discretion". L193. [DISC]
- Entry: wait for the range low to be made, draw the fib on the 15m. L198-200.
- PDA rules (IMPORTANT, mechanical):
  - Order blocks can be used AGAIN after being filled, from their CE (50%); "order blocks don't cheat". L201-205.
  - FVGs: once filled, do NOT re-enter. L202-203. => my "unmitigated" rule fits FVGs, but is WRONG for order blocks (an OB can be touched and still valid, entry at its CE).
- Fib choice: the one aligned with a PDA. Here the 0.62 = nothing, the 0.705 = mitigated, the 0.62 = mitigated, so the 0.79 at the CE of the OB, plus a 15m FVG aligned. "We never enter off the 0.5." L209-212. Note: "15-minute is the highest timeframe we can look at" for the entry. L209 ("50inut" = 15-minute). [MECH]
- Stop: "a 20-point stop in this environment, or cover to the high". "A 10-point stop worked but is unrealistic in this volatility." L213. => FIXED-POINT STOP is an option, not only the range extreme. [MECH] grid item.
- Break-even: only after a displacement candle closes that creates an FVG/CISD; then BE at entry. L220-224. [MECH]
- TP at the lows (the full draw) = 17R on that day; "not something you should target all the time". L224-226.
- "This trade is not going to appear every day", "the most A+ setup a human could find". L226-229. => his own frequency is LOW for A+.

## V4 (236-521) - "full overview, 300K in 5 months" (the video first pasted; the Golden OTE 3-step)
- Proof claims: Apex ~100K, Tradeify ~30K, live 20-30K "only via Gmail", Lucid ~12K that week, MFFU 52K, Topstep 70-80K. Uses a year and a half. L241-251, L237. Unverifiable; payouts != edge.
- THE 3 STEPS (stated twice, consistent): 1) HTF bias / draw, 2) a valid range trading toward the draw, 3) an UNMITIGATED PDA inside the range aligned with the 0.62 / 0.705 / 0.79. L256-283, L292-293.
  - Bias claimed 80-90% accurate. L258, L307. [no evidence]
  - Valid range = rejecting off an HTF PDA OR a KEY TIME (NY AM / NY PM reversal). L265-268. [MECH] key-time variant.
- Trade with the flow: if the monthly/weekly/DAILY is dumping, look for continuation in that direction; "the clearest bias is the simplest". L285-291, L463-468. Don't trade reversals unless at a weekly/monthly PDA. L464-467. => bias = HTF trend. [MECH] candidate: daily trend.
- Risk: 3-4 trades a day max; max daily loss ~$800 (= 4 x $200). L269-277. After a WIN, get off the chart. L375.
- News: skip FOMC; CPI/NFP are tradable. L315-323. [MECH] FOMC filter.
- A+ only; B setups lose. L324-329. Evals: larger stop covering the 0.62, 0.705 and 0.79. L330-331.
- Sizing: the 37% win rate is for HIGH leverage, 5-10R winners, with blown accounts. L344-347. Low leverage: 20 Apex accounts copy-traded, $200 risk each, 10 losses to blow. L352-375. Fixed 3R to 5R. L380.
- Execution (the basic model):
  - Fib low to high (bull), high to low (bear); levels 0.62 / 0.705 / 0.79 only. L394-395, L420-421.
  - The valid level = the one with an aligned PDA. Favorite PDAs: hourly and 15m FVGs; 4h order blocks "even nicer". L396-398. Range marked on the 15m. L398. Best: the level at the START of the PDA. L399.
  - ALWAYS enter at the OTE level, never at the PDA. L401-402.
  - Stop: "a comfortable 20-point stop" in high volatility (fixed), or at the range low. L402, L413-414. 30-50 pt stop covering the 0.79 in high volatility. L475.
  - TP: fixed 4R, the range high, or an internal high/low; the equilibrium of a larger range. L414, L419, L430-433, L476. Extreme R not sustainable. L416-418.
  - Optional LTF trigger: wait for the level to tap on the 1m, then a 1m range, fib again, enter at the level aligned with a 1m OB / a wickless candle. L406-413, L452-456.
- "Wickless candle" (= "devil's mark") is a draw AND an entry point. L412-413, L455, L494-495. [MECH]: a candle with open == high (bull) or open == low (bear)? Needs a definition from another video.
- Recap 1 (short, today): sweep of previous highs, a 0.62 aligned with a 15m OB, TP at the range equilibrium. "Selling at 2801(?), TP 27788(?)", $4,200 per account. L424-439. Garbled price, no date.
- Recap 1b (long, start of Asia): the range reacted off a monthly PDA; the 0.705 aligned with a 15m FVG. L441-452.
- Recap 2: downtrend continuation; 0.705 aligned with a 15m OB; stop 30-50 pts; TP at the first internal low = 4-5R. L461-476.
- Recap 3: "This is an Asia trade. MOST OF MY TRADES ARE IN ASIA." L487. Gap down -> the 0.79 aligned with a PDA; valid because of an SMT at the daily highs + a daily PDA. TP at a devil's mark. L486-495.
  - Asia, Monday: "price in Asia will most likely not go to your fancy draw". L483. [CONTRA with "most trades in Asia" toward the draw]
- Continuation re-entries: each new range, take the 0.79 when the 0.705 and 0.62 have no PDA. L501-505.

=> DATA CHECK ALREADY DONE: ote_lab Asia = 17% win, -0.21R (t -1.7). His "most trades in Asia" is the worst session in the data.

## V5 (522-650) - OT boot camp 5: SESSIONS. V6 (651-779) is a byte-identical copy except one chapter line (diff checked).
- "I do not trade live accounts." L530. [CONTRA with V4 L244 "20-30K paid on live"]. Apex moved him to live; Apex affiliate code. L536-539.
- HIGH leverage accounts (Topstep, TPT, MFFU Pro): trade ONLY NY, from 9:30, not Asia/London; large point moves. L555-568, L594, L617-621.
  - NY example: swept everything out -> bullish; full draw = the unswept Asia highs; temporary draw = all lows swept; "if the temporary draw is taken, the low that made it is protected". L571-575.
  - "Don't expect the full draw to be taken in Asia/London; it is often MADE there." L583-584. => draw = Asia/London high-low, NY takes it. [MECH]
  - Range on the 15m; 0.62 nothing, the 0.705 = the opening of an untouched FVG -> enter the 0.705. Also a CISD below. L586-593.
  - Stop 40 pts in high vol (a 10-pt stop is not ok when 15m candles move 100 pts). L597-601. BE at the protected low after the reaction. L604-605.
  - TP: the range high (= 14K) or the full draw = Asia/London highs. L603, L607-608.
  - 2nd example: the 0.79 is best because the 0.705 sits at the inducement (it will be swept). Stop covering the imbalances; 8R and 11R. L611-614.
- LOW leverage: trade any time; Asia/London slow, controlled setups, lower R. L621-628.
  - Asia: a 5m rejection from a 4h OB; or continuation ranges after the Asia open. L626-634. "Asia is always putting in a big direction", "no reversals until the end of Asia". L631-634, L640-643.
  - Asia setups: right at the Asia open, or a couple of hours in. L639-641.
  - Inducement cycle: Asia sweeps -> London -> NY repeats the highs. L642-644.
- Ends: "I want you looking at high-leverage setups like New York, that is the best for you." L647. => [CONTRA with V4 L487 "most of my trades are in Asia"] - resolution: Asia = low leverage, lower R; NY = big R. Data: NY ~0, London +0.21R, Asia -0.21R.

## V7 (780-911) - "bias = temporary draw + full draw"
- "OTE without the draw is gambling." L793. Bias = draws; "f the daily bias, focus on draw". L803-804.
- Full draw = the ATH / previous day high in an uptrend ("by ATH I mean the previous day high"). L806-808, L865. [MECH] full draw = PDH (bull) / PDL (bear) in the direction of the HTF trend.
- Temporary draw = an UNFILLED IMBALANCE: 1h, 4h, daily FVG; "the most important is the 4h". L809-811, L824-832. Must be hit before the full draw. [MECH] the nearest unfilled 4h FVG on the opposite side.
  - The TP for a temporary-draw trade = "the line of the 4h opening" (the FVG edge). L848. Trades toward a temporary draw must hit it -> no trailing. L834, L904-905.
  - Trades toward the full draw: BE/trail allowed; the PDH/PDL is often NOT taken. L834-840.
- Two-phase day: (a) trade toward the temporary draw (counter-trend, on evals, "third range", entry at 0.62 for low R or 0.705 for higher R, 10-20 pt stop), (b) after the temp draw is tapped, trade toward the full draw. L843-862, L903-904.
  - Trade (a) "wasn't even having stuff aligned. It was a matter of discretion". L853. => [DISC] he takes trades WITHOUT the PDA rule.
- Trade (b): the 4h range high-to-low; all 3 levels "relatively convincing"; the 0.705 chosen because: the OPENING of a 1h OB (openings play more than CEs) + the CE of a 4h OB + a 15m FVG all aligned = "stacking levels". L870-891. Waited for after the NY open. L876-877.
  - 50-POINT STOP; "lower R for a higher win rate". L894-895, L814-818. BE after the pump; trailed out at +12K. L896-901.
- New rule: "Lower R = higher win rate" is the new approach (on Topstep). L814-816. => Target grid needs 1R-2R too, not only 3R+.
- Reversal: the PDH/PDL is not the bias each day ("big misconception"). L836-838. [CONTRA-ish with "full draw = PDH"]: he means the direction, not the TP.

## V8 (912-1053) - "300K in 5 months: model, psychology, checklist, the secret"
- THE KEY ADMISSION: "If you think I'm reading the markets perfectly, that's a complete lie. I'm no better at trading than you." L1040. His money comes from prop-firm ROI: "flip coins on 1:1s... these prop firms are so underpriced I'll still make money." L1031-1039. Banned from ~5 firms. L1041-1042. => Even he says the edge is the prop economics, not the model.
- Max 4 ideas a day; 4 losses in a row = the bias is wrong. L928-931.
- Example 1 (student): a 0.62 aligned with the START of a 5m PDA; a stop wide enough to survive the 0.705/0.79; TP at the internal lows. L937-943. "Somewhat discretional and mechanical at the same time." L942.
- Example 2 (student Lucas, 12 Nov, year not given): a 4h PDA rejection -> a 5m range low to high; "pretty much every level could be valid"; the 0.705 nearest the 5m OB; a 1m inducement low swept. L945-964. Advice: don't move to BE until a key high is run through. L970-972.
- CHECKLIST, in his order of importance:
  1. Draw valid (confident bias; if conflicted, no trading that day). L982-986.
  2. Range valid: what is it rejecting from? swept liquidity? tapped an HTF PDA? L986-989.
     - Continuation range valid if (a) the fib anchor high rejected from a PDA and (b) the range low CLOSED beneath the previous low. L1012-1016. [MECH]
  3. PDA alignment = "honestly probably the LEAST important", only precision of the entry; "as long as at least a PDA/OB is inside the range, good enough". L989-995. [CONTRA with V4 L279-283 "this is the most important part" and V2 #2]
     - DATA SAYS: step 3 is the ONLY step with a measured effect (-0.16R -> +0.04R). His ranking is backwards.
- Bias: "follow the trend, you will get a higher win rate". L1009-1010.
- Example 3 (student Zen): short continuation; the 0.705 valid = LTF + HTF FVGs + a 5m inducement high swept into the 0.705. L1018-1020.

## V9 (1054-2528) - a 3h07 COMPILATION. Segments as read:
- 1054-1332 = V4 again (same words, same recaps; read, no new content).
- 1333-1386 = BOOT CAMP LESSON 1 "what makes a range valid" (NEW):
  - Bias for the day: previously bearish, each dump reacts back into ranges; some ranges act as inducement for the 0.79. L1338-1342.
  - Valid range on ANY timeframe = bias + draw aligned with the range direction. L1343-1344.
  - Draw example: a low that NEITHER ES nor NQ swept = still a valid target. L1345. [MECH]
  - 9:30 open: tapped the 0.705, which landed at a 1h OB + a 4h FVG (+ maybe SMT). L1346-1347.
  - Invalid range examples: against the SMT; tapped the 0.705 of the HIGHER range ("the HTF OTE directs all the LTF OTEs"); the draw already touched. L1352-1360. [MECH]: nested fib - a LTF range entering against the HTF fib is invalid.
  - Pattern: "range plays, range plays, inducement, range plays..." L1363-1366.
  - "0.79 or the 0.882" mentioned. L1368. (0.882 = deeper level; not in his 3.)
  - SMT check on screen: lows 2045 vs 2245 -> no SMT. L1370-1375.
  - BIAS METHOD stated plainly: "go on the DAILY chart: we're bearish, we fill the daily PDA, we dump. Therefore this range is valid." L1377-1380. [MECH]: daily trend + daily PDA reaction.
  - Range high = the previous hourly range high that swept up before. L1381.
- 1387-1447 = "THE SECRET OF OTE" (NEW):
  - Most retracements do NOT reach the 0.705-0.79; OTE = fewer setups, higher R. L1396-1401.
  - Alternative "just long and cover the whole stop at 1:1" = lower ROI. L1402-1407.
  - Ideal: price taps an HTF PDA (e.g. a 1h FVG), rejects, makes a range; enter at the 0.62/0.705/0.79 aligned with a LTF PDA (15m to 5m). L1413-1427. PDA can be an OB, FVG, INVERSE FVG, or a wick. L1428-1429.
  - Stop: 10-30 pts depending on volatility, "currently 20". L1421-1422. [MECH grid: 20 pt fixed]
  - Timeframe alignment: a higher-TF PDA beats a lower one. L1430-1431. Choose ONE level - don't enter every level (two losses before the 0.79 plays). L1431-1433.
  - Inducement rule: if the 0.705/0.79 sits near the previous range's liquidity (inducement), prefer the 0.62 (just below/at it); "the 0.79 shouldn't play, it's so close to the liquidity". L1437-1443. [CONTRA with V5 L613: there the 0.705 was AT the inducement so the 0.79 was chosen]. Resolution: the level must be BEYOND the inducement (after the sweep), not at it.
  - Summary: range created from a PDA, heading toward a draw, PDA aligned with the OTE. L1446-1447.
- 1448-1572 = V7 again (bias temporary/full; read, no new content).
- 1572-... = V5 again (sessions).
- 1572-1678 = V5 again (sessions; read, identical content incl. the 8R/11R examples and Asia part).
- 1679-1765 = "WHY YOUR TRADES GET STOPPED: BIAS, INDUCEMENT, TIME" (NEW):
  - Payout claims: 6-7K Lucid, 5K Topstep. L1680-1681.
  - Bias wrong = gambling. Bias example: "we invalidated the DAILY RANGE 0.79 and kept dumping", untaken draws, DATA lows/highs (news-candle extremes). L1685-1694. [MECH]: daily-range OTE as bias.
  - Inducement: before big moves at key times (Asia open, London, NY AM) a high/low is used as inducement; "if we opened Asia rejecting off a PDA and haven't swept the inducement, we will retrace into and sweep it". L1696-1705. => the FIRST range after an open is usually inducement, not the entry. [MECH candidate: skip the first range of a session]
  - TIME "probably the most important bit": no trades at the Monday Asia open (zero volatility), "an A+ cannot be in a bad time"; "why enter for a 150-pt TP when price moves 3 pts a candle". L1708-1722.
  - Example 1: a technically valid range (1h inverse filled, 1h OB/CISD, devil's mark at the 0.79, 15m inverses) fails because of an UNFILLED NWOG/NDOG on the other side: "NWOG and NDOG are the most important draws, they always get re-entered". L1726-1737. [MECH]: NDOG/NWOG unfilled = draw; a trade AWAY from an unfilled gap is invalid.
  - After the full draw is touched: get off the market. L1742-1744.
  - Example 2: a range with no PDA inside gets swept as inducement. L1745-1752. (Lines jump 27:38 -> 29:11 at L1752-1753: ~90 s missing in his transcript, not my skip.)
  - Example 3: after NY PM / near the close: chop; "we shouldn't be looking for ANY range". L1754-1762. [MECH]: no entries after ~NY PM (14:00-15:00?) - ote_lab allows until 16:55.
  - Homework: "look at the date and time of your losses, all of them are in bad times". L1764-1765.
- 1766-... = "BIAS AND SETUP IDENTIFICATION" (NEW):
  - In a sell-off "almost every bearish range plays, the 0.62, 0.705, 0.79, even internals" -> "if confident on the draw I can take any range" (then: don't take every range; max 3 ideas). L1769-1786. => with correct bias, PDA alignment barely matters [consistent with V8 L990].
  - Bias inputs: HTF structure (4h/daily selling off), inducement (daily high swept into a daily PDA then dump). L1789-1798.
  - "MOST OF MY DAYS: the last three daily candles are bearish -> be bearish." Exception: a daily bullish SMT or apocalyptic news. L1801-1805. [MECH!!] bias = sign of the last 3 daily candles.
  - Draws list: devil's mark (wickless HTF candle = "a candle closed without a wick"), equal highs/lows (HTF fail-to-sweeps, e.g. 15m), news (8:30) data highs/lows, NWOG (Sunday open gap -> draw for Monday/Tuesday). L1808-1816. [MECH]
  - Example: daily PDA tapped, the high above it = inducement; sweep it on the 15m, make a range, trade into it -> "plays to the tick". L1821-1843.
- 1844-1898 (continuation of "bias and setup identification"):
  - NDOG example "Tuesday the 17th/18th": a huge NDOG; wait for the inducement to be taken, then price goes back to fill the NDOG; once the draw is filled it works as an entry. L1854-1863.
  - Midnight / daily-open rule (old ICT): mentioned only as "people used to"; not his rule. L1865-1867.
  - 4h example: "the last 16 hours (four 4h candles) bearish, a rejection wick from a 4h PDA -> the next 4h is bearish". L1881-1886. [MECH]: short-term bias = recent 4h candles.
  - Too early to short before the inducement is swept; the second range after the inducement = the trade. L1889-1891.
  - "You will be correct 60%+ of the time if you keep it simple: what were the previous 3 days like? Are we trading into an HTF PDA?" L1903-1905. [NOTE: 60% here vs 80-90% in V4 L258]
  - Affiliate codes again (Apex, a betting/"best markets" site). L1901-1902.
- 1906-1996 = V3 again (the 300K one-trade video; read, no new content).
- 1997-~2080 = V8 again (proof/checklist; read so far, identical).
- 1997-2128 = V8 again (checklist, Zen example, prop "secret"; read, identical).
- 2128-2241 = "THE NEWS STRATEGY - 100K in a month on Apex" (NEW, AND THE MOST MECHANICAL PART OF ALL VIDEOS):
  - Indicator for valid ranges released with "Booker" (product). L2133-2134.
  - "Topstep 70K, most from late 2026(?)", Lucid "40K in August-September". L2137-2139.
  - MODEL: "8:30 news, data highs and lows swept, then a valid OTE range". L2147. Mainly NFP; CPI "more discretion". L2148-2150, L2157-2158.
  - Data high/low = the high and low of the 8:30 ONE-MINUTE candle ("not 15, not 1 hour, 1 minute"). L2158-2161. [MECH]
  - Wait for ONE side to be swept: either immediately, or at the NY open (9:30 = "an hour after news"). L2162-2168. If not immediate, "disregard all trades until New York". L2198.
  - After the sweep: the FIRST valid range (on the 1m) that forms; no external HTF PDA needed. L2169-2174, L2202-2203.
  - Fib on that range; the level aligned with a 1m order block (0.705 in example 1, 0.79 in example 2 with an OB/used IFVG, 0.62 in example 3 "because so low TF, take the 0.62"). L2175-2178, L2207-2209, L2230-2233.
  - Stop: at the range extreme, or 20-30 pts; ex2 16 pts at the low. L2179-2180, L2209-2210.
  - TP: ALWAYS the opposing data high/low, "no fixed R". L2180-2181, L2211-2212. 11R in example 2. L2219.
  - Claim: "once one gets swept, 80% of the time the other is the target". L2183-2184. [TESTABLE DIRECTLY]
  - If the first range fails: wait for the inducement, take the second range. L2204-2205, L2229-2238.
  - Example 1: "15th of October, last month", NFP(?) day; data lows swept exactly at 9:30; long to the data high. L2155-2182.
  - Example 3: immediate sweep (not NY AM); first 1m range +40 pts then BE/stop; second range from the 0.62 wins. L2222-2238.
  - "When trading news, your bias is led automatically: which side gets swept first, target the opposite." L2240-2241.
- 2242-2300 = high-leverage ROI ("6R at 30-40% win rate"; the 52K MFFU account was built risking 10-20K a trade; lost 80K->60K). L2259-2278. Bias "based on market experience". L2288-2289.
- 2301-2372 = HIGH-LEVERAGE EXAMPLES (NEW):
  - CPI day: weekly ATH swept with an SMT, sell-off into a weekly PDA -> "temporary bullish"; a big unfilled 4h PDA being filled on CPI; CPI data lows swept -> target the data highs. L2308-2321. ("With CPI I tend to avoid data highs/lows, but the bias agreed.") L2317-2318. [CONTRA-lite with the NFP rule]
  - Prefer NY AM over the immediate post-news range. "When NY AM OPENS LOW, most likely we CLOSE HIGH" (bull day). L2328-2333. [MECH: open-drive/manipulation rule]
  - Entry: a 1m/5m range low-to-high after the 9:30 manipulation; the 0.62 aligned with an OB, with INDUCEMENT just below; stop 40-50 pts covering the inducement sweep; 6.5R. L2335-2341. (The 0.705 sat at the inducement.)
  - Student example: bearish 4h range 0.79 + OB; at the NY open 1m sweep into the level; 1m range, 0.62 aligned with a 1m FVG, 20-pt stop, TP the internal low. L2347-2365.
- 2373-2450 = LIMIT ENTRY vs LTF CONFIRMATION (NEW):
  - Limit directly when: 15m-5m ranges with ONE clearly aligned PDA, stop covers the zone, conviction the deeper level won't be reached. L2376-2385, L2443-2450.
  - Wait for a smaller-TF range when: not sure which of the 0.62/0.705/0.79 will play (HTF range, e.g. 4h/daily). Then drop to 5m/1m and take the new range's aligned level. L2386-2396.
  - Mondays distribute / take lows ("because it's a Monday"). L2383, L2388. [MECH candidate: Monday filter]
  - Student David: a DAILY FVG range where all 3 levels have an FVG CE -> mark the 0.62, drop to the 1m, wait for the tap + a CISD, first 1m range, 0.705 with an OB, 10-20 pt stop. Optional: wait for a break of structure. L2403-2435.
  - Pew: the 0.62 aligned with an NWOG = entry ("NWOGs are draws but also entry points"), 15m inducement just above the 0.62. L2446-2450.
- 2451-2525 = PROP ROI again + one NEW statistical claim:
  - "STATISTICALLY, 10 A+ SETUPS HAVE NEVER FAILED IN A ROW in the past 3 years", 4-5R each. L2470-2475, L2511. [TESTABLE / CONTRA]: with a 37% win rate (L345, L2261 "30-40%"), the chance of a 10-loss run is (0.63)^10 = 1% per start; over a few hundred trades ~1 such run is EXPECTED. The two claims don't fit unless A+ win rate is much higher than 37%.
  - Apex: 20 accounts ~ $2,000, "200K estimated with 2,000 investment". L2477-2482. High leverage "is kind of gambling". L2517.

## V10 (2529-2698) - "OTEX = OTE + GAMMA EXPOSURE (GEX)" - "the model I haven't shown for about a year"
- [CONTRA, BIG]: earlier videos present the Golden OTE 3-step as "the exact model" for 300K (V3, V4, V8); here the 300K model is "OTE + GEX", "not shown for about a year". L2529-2531, L2694. Banned across 5 firms "because I took too many payouts". L2530.
- GEX levels used: call wall (= selling pressure, shorts on touch), put wall (= buying), gamma flip (regime line, works both ways, "the best"). L2546, L2571-2579, L2609-2611. Source: a third-party indicator "updated daily by Jordan". L2647. [NOT TESTABLE: no historical GEX in our data]
- Checklist: 1) HTF bias (basic ICT, HTF PDAs/SMTs) + put/call wall for overextension; 2) valid range = rejects from a PDA (OB, HTF FVG, HTF wick) OR from a put/call wall OR after sweeping liquidity; 3) align the OTE level with a PDA AND a GEX level. L2586-2602.
- Best PDAs: FVGs 5m+ (1h, 4h amazing), 4h OBs, rejection wicks; "any PDA, even MSNR". L2605-2608.
- Entry at the OTE level nearest the gamma flip, or AT the gamma flip (higher R). L2552-2560, L2664-2667.
- Bias example: "each bullish range fails to sweep its lows -> bullish; overexpanded; past the premium of the bearish range". L2624-2631. [MECH: ranges' lows protected]
- "Engineered liquidity" (an obvious 1h-close high/low just before the level) = confluence. L2663, L2675, L2690.
- A 4th level: the 0.882, ONLY when aligned with GEX. L2677-2683.
- "If price rejects from the put wall, that's the protected low of the day." L2683-2684.
- Two-sided: the same gamma flip gave a long then a short (0.79 on the bearish range, stop at the flip's high, 7R). L2640-2643.

## V11 (2699-2734) - GEX explainer (short)
- Market makers hedge -> GEX levels = support/resistance known in advance; OTE refines the entry. L2699-2709.
- Yesterday: long from the 0.62/0.705 at the gamma flip, TP at the next gamma flip above, then short the 0.79 at that flip, 20-pt stop. L2710-2721.
- Bias from walls: trading below the put wall -> longs; above the call wall -> shorts. L2727-2730.
- Affiliate code for the GEX indicator. L2722-2724.
- A gamma-flip + 0.79 trade "that should not be taken" (it worked but discretion said no). L2731-2734. [DISC]

## V12 (2735-2821) - "how to master A+ setups"
- Payouts again: Apex "60K in a month", Lucid "40K in 40 days", Tradeify 30K + "15-20K on live". L2741-2743. [numbers drift between videos: Lucid 36K/40K, live 12K/15-20K/20-30K/25K]
- A+ = 1) bias (the most important; "easier on a bullish index"), 2) valid range, 3) align a PDA and/or GEX ("advanced"). L2754-2764.
- Bias method: "go to the 4h, look at the past 1-2 weeks; if nothing significant on the other side, continue the trend"; 4h PDAs respected on the way down = bearish; flips if a 4h PDA is swept. L2776-2789. [MECH]
- Every recent range "played" (0.62, 0.705, discount, even the 0.882) = confirmation of bias. L2792-2797.
- Trade: the 0.705 chosen because the CALL WALL sat there; 50-pt stop. L2805-2811. [GEX - not testable]
