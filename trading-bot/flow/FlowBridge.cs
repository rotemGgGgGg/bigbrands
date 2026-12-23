// FlowBridge - NinjaTrader 8 indicator. Sends the chart instrument's live trades and order book (DOM) to the Edge Lab
// "Flow" page on the same PC over a local WebSocket (ws://127.0.0.1:8765). Display only: it places no orders.
// Install: NinjaTrader 8 -> New -> NinjaScript Editor -> Indicators -> right-click -> New Indicator -> name it FlowBridge
//          -> replace everything with this file -> F5 (compile). Then: a 1-minute NQ chart -> Indicators -> FlowBridge.
//          For history turn ON "Tick Replay" in the chart's Data Series settings. Only the last "Tick history (hours)"
//          of trades is kept (footprint / bubbles / ladder); older days go as plain 1-minute candles (fast to load).
// Protocol (JSON text frames, one array per send; sent the moment data arrives, or batched over FlushMs if > 0):
//   [<unix ms>,<price>,<size>,1|-1|0]                                      trade (last = aggressor: 1 buy at ask, -1 sell at bid)
//   {"k":"b","t":<minute start ms>,"o":..,"h":..,"l":..,"c":..,"v":..}    1-minute candle (history only, before the trades)
//   {"k":"e"}                                                              end of history for this client
//   {"k":"d","sd":"a"|"b","op":0|1|2,"i":<level>,"p":<price>,"s":<size>}  order book (op 0 add, 1 update, 2 remove)
//   {"k":"i","sym":"NQ 12-26","tick":0.25,"pv":20,"nb":<candles>,"nt":<trades>}  instrument + history size, sent on connect
// 22 Dec 2026 speed rework: trades kept by time (TickHours) instead of a huge count, compact trade arrays (about half the
// bytes), candles for older days, and a new client gets the history and then every live message without a gap.
#region Using declarations
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.Indicators
{
    public class FlowBridge : Indicator
    {
        private TcpListener listener;
        private Thread acceptThread, flushThread;
        private class Client { public NetworkStream Ns; public volatile bool Ready; public long SnapSeq; public readonly List<string> Pend = new List<string>(); public readonly object Lk = new object(); }
        private struct Tk { public long Ts, Seq; public string Msg; }
        private readonly List<Client> clients = new List<Client>();
        private readonly object clientLock = new object();
        private readonly ConcurrentQueue<KeyValuePair<long, string>> queue = new ConcurrentQueue<KeyValuePair<long, string>>();  // key = trade seq (0 = book)
        private readonly List<Tk> backlog = new List<Tk>();                  // trades of the last TickHours (sent to new clients)
        private readonly List<string> candles = new List<string>();          // closed 1-minute candles (sent to new clients first)
        private readonly object backlogLock = new object();
        private long seq;
        private volatile bool running;
        private readonly AutoResetEvent wake = new AutoResetEvent(false);   // set on every new message: send at once, no timer wait
        private static readonly CultureInfo IC = CultureInfo.InvariantCulture;
        private static readonly DateTime Epoch = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc);

        [NinjaScriptProperty, Range(1024, 65535), Display(Name = "Port", Order = 1, GroupName = "FlowBridge")]
        public int Port { get; set; }

        [NinjaScriptProperty, Range(0, 1000), Display(Name = "Batch window (ms, 0 = send at once)", Order = 2, GroupName = "FlowBridge", Description = "0 = every trade is sent the moment it arrives (lowest delay). A few ms groups bursts into fewer frames.")]
        public int FlushMs { get; set; }

        [NinjaScriptProperty, Range(0, 5000000), Display(Name = "Max trades kept for new clients", Order = 3, GroupName = "FlowBridge")]
        public int MaxBacklog { get; set; }

        [NinjaScriptProperty, Range(1, 720), Display(Name = "Tick history (hours)", Order = 5, GroupName = "FlowBridge", Description = "Trades kept for footprint / bubbles / ladder. 24 = about one day. More = slower to load in the browser.")]
        public int TickHours { get; set; }

        [NinjaScriptProperty, Range(0, 365), Display(Name = "Candle history (days)", Order = 6, GroupName = "FlowBridge", Description = "1-minute candles sent for older days (needs a 1-minute chart). 0 = off.")]
        public int CandleDays { get; set; }

        [NinjaScriptProperty, Display(Name = "NinjaTrader time zone (Windows id)", Order = 4, GroupName = "FlowBridge", Description = "Same as Tools > Options > General > Time zone. Eastern Standard Time = New York, Israel Standard Time = Israel, UTC = UTC.")]
        public string TimeZoneId { get; set; }

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Description = "Streams live trades and DOM to the Edge Lab Flow page (ws://127.0.0.1:Port). Display only.";
                Name = "FlowBridge";
                Calculate = Calculate.OnEachTick;
                IsOverlay = true;
                IsSuspendedWhileInactive = false;
                Port = 8765; FlushMs = 0; MaxBacklog = 3000000; TimeZoneId = "Eastern Standard Time"; TickHours = 24; CandleDays = 20;
            }
            else if (State == State.DataLoaded)
            {
                running = true;
                // NinjaTrader often builds the new instance (chart reload, Playback date change) BEFORE it terminates the
                // old one, so the port can still be taken for a moment: keep trying to bind in the background.
                acceptThread = new Thread(AcceptLoop) { IsBackground = true, Name = "FlowBridgeAccept" }; acceptThread.Start();
                flushThread = new Thread(FlushLoop) { IsBackground = true, Name = "FlowBridgeFlush" }; flushThread.Start();
            }
            else if (State == State.Terminated)
            {
                running = false; wake.Set();
                try { if (listener != null) listener.Stop(); } catch { }
                lock (clientLock) { foreach (var c in clients) { try { c.Ns.Close(); } catch { } } clients.Clear(); }
            }
        }

        // closed 1-minute candles for the days before the trade history (NinjaTrader stamps a bar with its END time)
        protected override void OnBarUpdate()
        {
            if (CandleDays <= 0 || CurrentBar < 1 || !IsFirstTickOfBar) return;
            if (BarsPeriod.BarsPeriodType != BarsPeriodType.Minute || BarsPeriod.Value != 1) return;
            string c = string.Format(IC, "{{\"k\":\"b\",\"t\":{0},\"o\":{1},\"h\":{2},\"l\":{3},\"c\":{4},\"v\":{5}}}",
                Ms(Time[1]) - 60000, Open[1], High[1], Low[1], Close[1], Volume[1]);
            lock (backlogLock)
            {
                candles.Add(c); int cap = CandleDays * 1440;
                if (candles.Count > cap + cap / 10) candles.RemoveRange(0, candles.Count - cap);
            }
        }

        private int FirstAtOrAfter(long t)       // backlog is in time order: binary search
        {
            int lo = 0, hi = backlog.Count;
            while (lo < hi) { int m = (lo + hi) >> 1; if (backlog[m].Ts < t) lo = m + 1; else hi = m; }
            return lo;
        }

        // NinjaTrader stamps ticks in ITS time zone (Tools > Options > General > Time zone), not the PC's, so convert from
        // that zone (setting "NinjaTrader time zone"; default New York) instead of ToUniversalTime().
        private TimeZoneInfo ntTz;
        private long Ms(DateTime t)
        {
            if (ntTz == null) { try { ntTz = TimeZoneInfo.FindSystemTimeZoneById(TimeZoneId); } catch { ntTz = TimeZoneInfo.Local; } }
            if (t.Kind == DateTimeKind.Utc) return (long)(t - Epoch).TotalMilliseconds;
            return (long)(TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(t, DateTimeKind.Unspecified), ntTz) - Epoch).TotalMilliseconds;
        }

        protected override void OnMarketData(MarketDataEventArgs e)
        {
            if (e.MarketDataType != MarketDataType.Last) return;
            int a = e.Ask > 0 && e.Price >= e.Ask ? 1 : e.Bid > 0 && e.Price <= e.Bid ? -1 : 0;
            long ts = Ms(e.Time);
            string msg = string.Format(IC, "[{0},{1},{2},{3}]", ts, e.Price, e.Volume, a);
            bool live = State == State.Realtime;
            lock (backlogLock)
            {
                long s = ++seq;
                backlog.Add(new Tk { Ts = ts, Seq = s, Msg = msg });
                // keep only the last TickHours. Trimmed in one big step (30 min over), not one item per trade: RemoveRange
                // shifts the whole list, and doing that on every trade would stall NinjaTrader's data thread
                long cut = ts - (long)TickHours * 3600000L;
                if (backlog[0].Ts < cut - 1800000L) backlog.RemoveRange(0, FirstAtOrAfter(cut));
                if (MaxBacklog > 0 && backlog.Count > MaxBacklog + MaxBacklog / 10) backlog.RemoveRange(0, backlog.Count - MaxBacklog);
                if (live) queue.Enqueue(new KeyValuePair<long, string>(s, msg));
            }
            if (live) wake.Set();
        }

        protected override void OnMarketDepth(MarketDepthEventArgs e)
        {
            if (e.MarketDataType != MarketDataType.Ask && e.MarketDataType != MarketDataType.Bid) return;
            int op = e.Operation == Operation.Add ? 0 : e.Operation == Operation.Update ? 1 : 2;
            queue.Enqueue(new KeyValuePair<long, string>(0, string.Format(IC, "{{\"k\":\"d\",\"sd\":\"{0}\",\"op\":{1},\"i\":{2},\"p\":{3},\"s\":{4}}}",
                e.MarketDataType == MarketDataType.Ask ? "a" : "b", op, e.Position, e.Price, e.Volume)));
            wake.Set();
        }

        // ------------------------------------------------------------------ WebSocket (minimal RFC 6455 server, text frames)
        private void AcceptLoop()
        {
            int tries = 0;
            while (running && listener == null)
            {
                try { var l = new TcpListener(IPAddress.Loopback, Port); l.Start(); listener = l; Print("FlowBridge: listening on ws://127.0.0.1:" + Port); }
                catch (Exception ex) { if (tries++ % 20 == 0) Print("FlowBridge: port " + Port + " busy, retrying (" + ex.Message + ")"); Thread.Sleep(500); }
            }
            while (running)
            {
                Client c = null;
                try
                {
                    TcpClient tc = listener.AcceptTcpClient();
                    tc.NoDelay = true; tc.SendBufferSize = 1 << 20;
                    NetworkStream ns = tc.GetStream();
                    if (!Handshake(ns)) { tc.Close(); continue; }
                    // snapshot + register in one step: live messages after the snapshot are held for this client (Pend) and
                    // sent right after the history, so nothing is missed and nothing is sent twice
                    c = new Client { Ns = ns }; string[] cs, ts;
                    lock (backlogLock)
                    {
                        cs = candles.ToArray(); ts = new string[backlog.Count];
                        for (int i = 0; i < ts.Length; i++) ts[i] = backlog[i].Msg;
                        c.SnapSeq = seq;
                        lock (clientLock) clients.Add(c);
                    }
                    string info = string.Format(IC, "{{\"k\":\"i\",\"sym\":\"{0}\",\"tick\":{1},\"pv\":{2},\"nb\":{3},\"nt\":{4}}}",
                        Instrument.FullName, Instrument.MasterInstrument.TickSize, Instrument.MasterInstrument.PointValue, cs.Length, ts.Length);
                    Send(ns, "[" + info + "]");
                    for (int i = 0; i < cs.Length; i += 20000) Send(ns, "[" + string.Join(",", cs, i, Math.Min(20000, cs.Length - i)) + "]");
                    for (int i = 0; i < ts.Length; i += 50000) Send(ns, "[" + string.Join(",", ts, i, Math.Min(50000, ts.Length - i)) + "]");
                    Send(ns, "[{\"k\":\"e\"}]");
                    while (true)
                    {
                        string[] p;
                        lock (c.Lk) { if (c.Pend.Count == 0) { c.Ready = true; break; } p = c.Pend.ToArray(); c.Pend.Clear(); }
                        foreach (string m in p) Send(ns, m);
                    }
                }
                catch
                {
                    if (c != null) { lock (clientLock) clients.Remove(c); try { c.Ns.Close(); } catch { } }
                    if (!running) return;
                }
            }
        }

        private static bool Handshake(NetworkStream ns)
        {
            var buf = new byte[8192]; int n = ns.Read(buf, 0, buf.Length);
            string req = Encoding.UTF8.GetString(buf, 0, n);
            string key = null;
            foreach (string line in req.Split(new[] { "\r\n" }, StringSplitOptions.None))
                if (line.StartsWith("Sec-WebSocket-Key:", StringComparison.OrdinalIgnoreCase)) key = line.Substring(18).Trim();
            if (key == null) return false;
            string accept;
            using (var sha = SHA1.Create())
                accept = Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")));
            byte[] resp = Encoding.UTF8.GetBytes("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + "\r\n\r\n");
            ns.Write(resp, 0, resp.Length);
            return true;
        }

        private static void Send(NetworkStream ns, string text)
        {
            byte[] p = Encoding.UTF8.GetBytes(text); byte[] h;
            if (p.Length < 126) h = new byte[] { 0x81, (byte)p.Length };
            else if (p.Length <= ushort.MaxValue) h = new byte[] { 0x81, 126, (byte)(p.Length >> 8), (byte)p.Length };
            else { h = new byte[10]; h[0] = 0x81; h[1] = 127; long L = p.Length; for (int i = 0; i < 8; i++) h[9 - i] = (byte)(L >> (8 * i)); }
            ns.Write(h, 0, h.Length); ns.Write(p, 0, p.Length);
        }

        private void FlushLoop()
        {
            var sb = new StringBuilder(); var items = new List<KeyValuePair<long, string>>();
            while (running)
            {
                wake.WaitOne(250);                       // wakes the moment a trade / book change arrives
                if (FlushMs > 0) Thread.Sleep(FlushMs);  // optional batch window
                if (queue.IsEmpty) continue;
                items.Clear(); KeyValuePair<long, string> kv;
                while (queue.TryDequeue(out kv)) items.Add(kv);
                string payload = Join(sb, items, -1);
                lock (clientLock)
                {
                    for (int i = clients.Count - 1; i >= 0; i--)
                    {
                        Client c = clients[i];
                        try
                        {
                            if (c.Ready) { Send(c.Ns, payload); continue; }
                            lock (c.Lk)
                            {
                                if (c.Ready) Send(c.Ns, payload);
                                else { string p = Join(sb, items, c.SnapSeq); if (p != null) c.Pend.Add(p); }   // still loading history
                            }
                        }
                        catch { try { c.Ns.Close(); } catch { } clients.RemoveAt(i); }
                    }
                }
            }
        }

        // "[a,b,...]" of the queued messages; trades already in a client's history snapshot (seq <= after) are left out
        private static string Join(StringBuilder sb, List<KeyValuePair<long, string>> items, long after)
        {
            sb.Clear(); sb.Append('['); bool first = true;
            foreach (var kv in items)
            {
                if (after >= 0 && kv.Key != 0 && kv.Key <= after) continue;
                if (!first) sb.Append(','); sb.Append(kv.Value); first = false;
            }
            if (first) return null;
            sb.Append(']'); return sb.ToString();
        }
    }
}
