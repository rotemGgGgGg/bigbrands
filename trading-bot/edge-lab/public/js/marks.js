// Small marks drawn in place: the flags of the two places the book trades, and the instruments it trades there.
// Flags are plain SVG (the Chicago municipal flag and the flag of Japan); the Nasdaq mark is the image the app already ships.
const star6 = (cx, cy, R) => Array.from({ length: 12 }, (_, k) => { const r = k % 2 ? R * 0.366 : R, a = (-90 + k * 30) * Math.PI / 180; return `${(cx + r * Math.cos(a)).toFixed(2)},${(cy + r * Math.sin(a)).toFixed(2)}`; }).join(" ");   // six points, 30 degree tips, as on the flag

const CHICAGO = `<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#fff"/><rect y="3.3" width="30" height="3.4" fill="#b3ddf2"/><rect y="13.3" width="30" height="3.4" fill="#b3ddf2"/><g fill="#f00">${[6, 12, 18, 24].map((x) => `<polygon points="${star6(x, 10, 2.55)}"/>`).join("")}</g></svg>`;
const JAPAN = `<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#fff"/><circle cx="15" cy="10" r="6" fill="#bc002d"/></svg>`;
const YEN = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#f4f4f5"/><path d="M7.6 6.4 12 12.6l4.4-6.2M12 12.6V18M8.3 12.6h7.4M8.3 15.4h7.4" fill="none" stroke="#111114" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

export const flag = (id) => `<span class="fl" title="${id === "chi" ? "Flag of Chicago" : "Flag of Japan"}">${id === "chi" ? CHICAGO : JAPAN}</span>`;
export const instrument = (id) => (id === "chi" ? `<span class="ins" title="Nasdaq"><img src="img/markets/nasdaq.png" alt=""></span>` : `<span class="ins round" title="Japanese yen">${YEN}</span>`);
