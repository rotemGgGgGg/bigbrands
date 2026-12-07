// FlowBridge - NinjaTrader 8 indicator. Sends the chart instrument's live trades and order book (DOM) to the Edge Lab
// "Flow" page on the same PC over a local WebSocket (ws://127.0.0.1:8765). Display only: it places no orders.
// Install: NinjaTrader 8 -> New -> NinjaScript Editor -> Indicators -> right-click -> New Indicator -> name it FlowBridge
//          -> replace everything with this file -> F5 (compile). Then: a 1-minute NQ chart -> Indicators -> FlowBridge.
//          For history (bubbles / profile of the last days) turn ON "Tick Replay" in the chart's Data Series settings.
// Protocol (JSON text frames, one array per send; sent the moment data arrives, or batched over FlushMs if > 0):
//   {"k":"t","ts":<unix ms>,"p":<price>,"s":<size>,"a":1|-1|0,"h":0|1}   trade (a = aggressor: 1 buy at ask, -1 sell at bid)
//   {"k":"d","sd":"a"|"b","op":0|1|2,"i":<level>,"p":<price>,"s":<size>}  order book (op 0 add, 1 update, 2 remove)
//   {"k":"i","sym":"NQ 12-26","tick":0.25,"pv":20}                          instrument, sent on connect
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
        private readonly List<NetworkStream> clients = new List<NetworkStream>();
        private readonly object clientLock = new object();
        private readonly ConcurrentQueue<string> queue = new ConcurrentQueue<string>();
        private readonly List<string> backlog = new List<string>();          // trades since the chart loaded (sent to new clients)
        private readonly object backlogLock = new object();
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
                Port = 8765; FlushMs = 0; MaxBacklog = 1500000; TimeZoneId = "Eastern Standard Time";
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
                lock (clientLock) { foreach (var c in clients) { try { c.Close(); } catch { } } clients.Clear(); }
            }
        }

        protected override void OnBarUpdate() { }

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
            string msg = string.Format(IC, "{{\"k\":\"t\",\"ts\":{0},\"p\":{1},\"s\":{2},\"a\":{3},\"h\":{4}}}",
                Ms(e.Time), e.Price, e.Volume, a, State == State.Historical ? 1 : 0);
            lock (backlogLock)
            {
                backlog.Add(msg);
                // trim in one big step (10 % over the cap), not one item per trade: RemoveRange shifts the whole list,
                // and doing that on every trade once the cap is reached would stall NinjaTrader's data thread
                if (MaxBacklog > 0 && backlog.Count > MaxBacklog + MaxBacklog / 10) backlog.RemoveRange(0, backlog.Count - MaxBacklog);
            }
            if (State == State.Realtime) { queue.Enqueue(msg); wake.Set(); }
        }

        protected override void OnMarketDepth(MarketDepthEventArgs e)
        {
            if (e.MarketDataType != MarketDataType.Ask && e.MarketDataType != MarketDataType.Bid) return;
            int op = e.Operation == Operation.Add ? 0 : e.Operation == Operation.Update ? 1 : 2;
            queue.Enqueue(string.Format(IC, "{{\"k\":\"d\",\"sd\":\"{0}\",\"op\":{1},\"i\":{2},\"p\":{3},\"s\":{4}}}",
                e.MarketDataType == MarketDataType.Ask ? "a" : "b", op, e.Position, e.Price, e.Volume));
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
                try
                {
                    TcpClient tc = listener.AcceptTcpClient();
                    tc.NoDelay = true;
                    NetworkStream ns = tc.GetStream();
                    if (!Handshake(ns)) { tc.Close(); continue; }
                    string info = string.Format(IC, "{{\"k\":\"i\",\"sym\":\"{0}\",\"tick\":{1},\"pv\":{2}}}",
                        Instrument.FullName, Instrument.MasterInstrument.TickSize, Instrument.MasterInstrument.PointValue);
                    Send(ns, "[" + info + "]");
                    string[] snap; lock (backlogLock) snap = backlog.ToArray();
                    for (int i = 0; i < snap.Length; i += 20000)
                        Send(ns, "[" + string.Join(",", snap, i, Math.Min(20000, snap.Length - i)) + "]");
                    lock (clientLock) clients.Add(ns);
                }
                catch { if (!running) return; }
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
            var sb = new StringBuilder();
            while (running)
            {
                wake.WaitOne(250);                       // wakes the moment a trade / book change arrives
                if (FlushMs > 0) Thread.Sleep(FlushMs);  // optional batch window
                if (queue.IsEmpty) continue;
                sb.Clear(); sb.Append('['); string m; bool first = true;
                while (queue.TryDequeue(out m)) { if (!first) sb.Append(','); sb.Append(m); first = false; }
                sb.Append(']');
                string payload = sb.ToString();
                lock (clientLock)
                {
                    for (int i = clients.Count - 1; i >= 0; i--)
                    {
                        try { Send(clients[i], payload); }
                        catch { try { clients[i].Close(); } catch { } clients.RemoveAt(i); }
                    }
                }
            }
        }
    }
}
