// Opening screen: greeting, the main chatbar and suggested prompts. Submitting starts a real conversation
// with the research agent and moves into the workspace.
import { $, esc, toast } from "../util.js";
import { icon, logo } from "../icons.js";
import { state } from "../state.js";
import { chatbar, sendMessage } from "../chat.js";

const PROMPTS = [
  ["Analyze my latest strategy.", "sparkle"],
  ["Compare all NQ strategies.", "compare"],
  ["Run a Monte Carlo simulation.", "dice"],
  ["Find the best performing entry conditions.", "search"],
  ["Test a volatility filter.", "flask"],
  ["Investigate drawdown behavior.", "strategies"],
];

export default async function welcome(main, _params, { refreshHealth }) {
  const name = state.health?.settings?.userName || "Rotem";
  main.innerHTML = `
    <div class="welcome-screen liquid-welcome">
      <div class="welcome-top"><div class="right"><a class="btn primary sm" href="#home">Open workspace ${icon("arrowRight", 13)}</a></div></div>
      <div class="greeting">
        <div class="welcome-logo"><a href="#home" aria-label="Open workspace" title="Open workspace">${logo(64)}</a></div>
        <h1>Hello, <em>Mr. ${esc(name)}.</em></h1>
        <p>Your research environment is ready.</p>
      </div>
      <div id="bar-host" class="welcome-bar-host"></div>
      <div class="chips">${PROMPTS.map(([p, ic]) => `<button class="chip" type="button" data-p="${esc(p)}">${icon(ic, 13)}${esc(p)}</button>`).join("")}</div>
    </div>`;
  const screen = $(".welcome-screen", main);
  const bar = chatbar({ onSubmit: (t, a) => go(t, a), autofocus: true });
  bar.el.style.width = "100%";
  $("#bar-host", main).append(bar.el);
  main.querySelectorAll(".chip").forEach((c) => c.addEventListener("click", () => go(c.dataset.p)));

  async function go(text, attachment) {
    if (!state.health) await refreshHealth();
    if (!state.health?.agent?.available) { toast("The research agent is offline. Open Settings in the workspace to connect your computer.", "err"); bar.set(text); return; }
    bar.setBusy(true); bar.clear();
    try {
      const r = await sendMessage(text, { attachment });
      screen.classList.add("leaving");
      setTimeout(() => { location.hash = `#research/${r.conversationId}`; }, 380);
    } catch (e) { bar.setBusy(false); bar.set(text); toast(e.message, "err"); }
  }
  return () => state.chatbars.delete(bar);
}
