// Account rules editor on Prop Hunt: each number with its source; a tick confirms it, a changed value replaces it.
// Saved to research/botnq/payout/rules_user.json, which the payout simulation reads.
import { api } from "../api.js";
import { esc } from "../util.js";

const LABEL = {
  size: "Account size $", price: "Evaluation price $", activation: "Activation price $", reset: "Reset price $",
  eval_target: "Evaluation target $", eval_max_loss: "Evaluation max loss $", eval_loss_type: "Evaluation loss type", eval_lock: "Evaluation floor stops at $", eval_min_days: "Minimum days", eval_consistency: "Best day, share of profit", eval_max_micros: "Evaluation max micros",
  fund_max_loss: "Funded max loss $", fund_loss_type: "Funded loss type", fund_lock: "Funded floor stops at $", fund_max_micros: "Funded max micros",
  buffer: "Buffer before a payout $", above_buffer_only: "Only profit above the buffer is paid", payout_every_days: "Days between payouts", payout_min: "Smallest payout $", payout_cap: "Largest payout $", green_days: "Green days needed", green_day_min: "Green day counts from $", split: "Your share of a payout", max_payouts: "Payouts before live", max_accounts: "Funded accounts at once",
};
const STATUS = { official: "MFFU page", conflict: "MFFU pages disagree", third: "Other site", missing: "Not found" };
const TYPES = { eod: "End of day", intraday: "Intraday", static: "Static" };

export function mountRules(el, data) {
  let prof = Object.keys(data.profiles)[0], user = data.user || {};
  const field = (k, r) => {
    const mine = user[prof]?.[k], v = mine ? mine.value : r.value, a = `data-k="${k}" aria-label="${esc(LABEL[k] || k)}"`;
    if (k.endsWith("_loss_type")) return `<select ${a}>${Object.entries(TYPES).map(([x, t]) => `<option value="${x}"${x === v ? " selected" : ""}>${t}</option>`).join("")}</select>`;
    if (k === "above_buffer_only") return `<select ${a}><option value="true"${v ? " selected" : ""}>Yes</option><option value="false"${v ? "" : " selected"}>No</option></select>`;
    return `<input type="number" step="any" min="0" inputmode="decimal" ${a} value="${v ?? ""}" placeholder="none">`;
  };
  const draw = (msg = "") => {
    const p = data.profiles[prof], keys = Object.keys(p).filter((k) => k !== "name"), done = keys.filter((k) => user[prof]?.[k]).length;
    el.innerHTML = `<span class="al-pill">ACCOUNT RULES</span><h2>Check them against MFFU.</h2>
      <div class="seg ph-rules-tabs" role="group" aria-label="Account">${Object.entries(data.profiles).map(([k, q]) => `<button data-prof="${k}" aria-pressed="${k === prof}">${esc(q.name.replace("MFFU ", ""))}</button>`).join("")}</div>
      <div class="al-card"><table class="al-table ph-rules-t"><thead><tr><th>RULE</th><th>VALUE</th><th>SOURCE</th><th>CONFIRMED</th></tr></thead><tbody>
      ${keys.map((k) => { const r = p[k]; return `<tr><td>${esc(LABEL[k] || k)}${r.note ? `<small>${esc(r.note)}</small>` : ""}</td><td>${field(k, r)}</td><td><a href="${esc(r.source)}" target="_blank" rel="noopener noreferrer" class="${r.status === "official" ? "" : "warn"}">${STATUS[r.status]}</a></td><td><input type="checkbox" data-ok="${k}" aria-label="Confirm ${esc(LABEL[k] || k)}"${user[prof]?.[k] ? " checked" : ""}></td></tr>`; }).join("")}
      </tbody></table><div class="ph-rules-foot"><button class="btn primary" data-save>Save</button><span role="status">${esc(msg || `${done} of ${keys.length} confirmed`)}</span></div></div>`;
    el.hidden = false;
  };
  el.addEventListener("click", async (e) => {
    const t = e.target.closest("[data-prof]"); if (t) { prof = t.dataset.prof; return draw(); }
    const b = e.target.closest("[data-save]"); if (!b) return;
    const values = {};
    for (const c of el.querySelectorAll("[data-ok]:checked")) { const k = c.dataset.ok, i = el.querySelector(`[data-k="${k}"]`); values[k] = i.tagName === "SELECT" ? (k === "above_buffer_only" ? i.value === "true" : i.value) : i.value === "" ? null : +i.value; }
    b.disabled = true;
    try { user = (await api.savePropRules(prof, values)).user; draw("Saved"); } catch (err) { b.disabled = false; el.querySelector("[role=status]").textContent = err.message; }
  });
  el.addEventListener("input", (e) => { const k = e.target.dataset?.k; if (k) el.querySelector(`[data-ok="${k}"]`).checked = true; });   // a corrected value is a confirmed one
  draw();
}
