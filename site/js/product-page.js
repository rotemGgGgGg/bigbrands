/* Product page: product.html?id=… */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const { esc, ils, card, media, catUrl } = window.BB;
  const WA_PHONE = "972508808076";

  const has3D = (p) => (window.MODELS_3D || []).includes(p.id);
  function pdpMedia(p) {
    if (!has3D(p)) return media(p, true);
    return `
      <model-viewer class="pdp-mv" src="assets/models/${encodeURIComponent(p.id)}.glb"
        alt="${esc(p.name)}" camera-controls auto-rotate auto-rotate-delay="600"
        rotation-per-second="22deg" interaction-prompt="auto" touch-action="pan-y"
        shadow-intensity="1" shadow-softness="0.9" exposure="1.05" camera-orbit="-25deg 75deg auto">
        <div class="mv-poster" slot="poster">${media(p, true)}</div>
      </model-viewer>
      <span class="mv-badge">360° · גררו לסיבוב</span>`;
  }
  function availability(p) {
    if (p.status === "stock") return `<span class="pstock in">● ${esc(p.stock || "במלאי")}</span>`;
    if (p.status === "limited") return `<span class="pstock low">● מלאי מוגבל</span>`;
    if (p.status === "new") return `<span class="pstock in">● חדש במלאי</span>`;
    return `<span class="pstock req">● בהזמנה</span>`;
  }
  function specRows(p) {
    const parts = String(p.specs || "").split("|").map((s) => s.trim()).filter(Boolean);
    if (!parts.length) return "";
    const check = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>`;
    return `<div class="pdp-section-title">מפרט טכני</div><ul class="pdp-specs">${parts.map((s) => `<li>${check}<span>${esc(s)}</span></li>`).join("")}</ul>`;
  }
  function related(p) {
    const rel = Store.getProducts().filter((x) => x.category === p.category && x.id !== p.id).slice(0, 5);
    if (!rel.length) return "";
    return `<section class="pdp-related">
      <div class="sec-head"><h2>עוד ב<span>${esc(p.category)}</span></h2><a class="sec-link" href="${catUrl(p.category)}">לכל הקטגוריה</a></div>
      <div class="product-grid">${rel.map((r) => card(r)).join("")}</div>
    </section>`;
  }

  function render(p) {
    document.title = p.name + " — BIG BRANDS";
    const waMsg = `היי, אני מעוניין/ת בפרטים והזמנה עבור:\n${p.name.startsWith(p.brand) ? "" : p.brand + " "}${p.name}${p.mpn ? " (" + p.mpn + ")" : ""}\nמחיר מוצג: ${ils(p.price)}`;
    const price = p.price ? ils(p.price) : "לבירור מחיר";

    $("#pdp").innerHTML = `
      <nav class="crumbs" aria-label="מסלול ניווט">
        <a href="index.html">דף הבית</a><span>/</span>
        <a href="${catUrl(p.category)}">${esc(p.category)}</a><span>/</span>
        <span class="cur">${esc(p.name)}</span>
      </nav>
      <div class="pdp-grid">
        <div class="pdp-media${has3D(p) ? " is-3d" : ""}">${pdpMedia(p)}</div>
        <div class="pdp-info">
          <div class="pdp-meta">${esc([p.brand, p.mpn].filter(Boolean).join(" · "))}</div>
          <h1 class="pdp-name">${esc(p.name)}</h1>
          ${p.desc ? `<p class="pdp-desc">${esc(p.desc)}</p>` : ""}
          <div class="pdp-availrow">${availability(p)}${p.brand ? `<a class="pdp-brandlink" href="products.html?brand=${encodeURIComponent(p.brand)}">עוד ממותג ${esc(p.brand)}</a>` : ""}</div>
          ${p.bundle ? `<div class="pdp-bundle">${esc(p.bundle)}</div>` : ""}
          <div class="pdp-pricebox">
            <span class="pdp-price${p.wasPrice ? " sale" : ""}">${price}</span>
            ${p.wasPrice ? `<s class="pwas pdp-was">${ils(p.wasPrice)}</s>` : ""}
            ${p.price ? `<span class="pdp-vat">המחיר כולל מע"מ</span>` : ""}
          </div>
          <div class="pdp-cta">
            <button class="btn-cta primary" id="pdpAdd" type="button">הוספה להצעת מחיר</button>
            <a class="btn-cta wa" href="https://wa.me/${WA_PHONE}?text=${encodeURIComponent(waMsg)}" target="_blank" rel="noopener">
              <svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.500 15.200L2 22l4.900-1.500A10 10 0 1 0 12 2Zm5.300 14.200c-.2.600-1.200 1.100-1.700 1.200-.5.100-1 .1-1.700-.1-.4-.1-.9-.3-1.600-.6-2.800-1.200-4.600-4-4.700-4.200-.1-.2-1.100-1.500-1.100-2.800s.7-2 .9-2.200c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 1.900c.1.2.1.4 0 .5l-.4.5c-.1.2-.3.3-.1.6.1.3.6 1 1.300 1.600.9.8 1.600 1 1.900 1.200.2.1.4.1.5-.1l.6-.7c.2-.2.3-.2.6-.1l1.800.9c.3.1.4.2.5.3.1.2.1.7-.1 1.300Z"/></svg>
              בירור והזמנה ב-WhatsApp
            </a>
          </div>
          ${specRows(p)}
          <ul class="pdp-trust"><li>כולל אחריות</li><li>משלוח לכל הארץ</li><li>שירות ותמיכה אנושית</li></ul>
        </div>
      </div>
      ${related(p)}`;

    document.querySelectorAll("body > .m-buybar").forEach((b) => b.remove());
    const bar = document.createElement("div");
    bar.className = "m-buybar";
    bar.innerHTML = `<div class="m-buybar-price">${price}${p.wasPrice ? `<s>${ils(p.wasPrice)}</s>` : ""}</div><button class="m-buybar-btn" type="button">הוספה לעגלה</button>`;
    document.body.appendChild(bar);
    const mainCta = $("#pdpAdd");
    bar.querySelector("button").onclick = () => mainCta.click();
    new IntersectionObserver(([e]) => bar.classList.toggle("show", !e.isIntersecting && e.boundingClientRect.top < 0)).observe(mainCta);
  }

  function boot() {
    const p = Store.getProduct(new URLSearchParams(location.search).get("id"));
    if (p) return render(p);
    document.title = "מוצר לא נמצא — BIG BRANDS";
    $("#pdp").innerHTML = `<div class="pdp-missing"><h1>המוצר לא נמצא</h1><p>ייתכן שהקישור שגוי או שהמוצר הוסר מהקטלוג.</p><a class="btn" href="products.html">לכל המוצרים</a></div>`;
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
