/* =============================================================
   SupplyGuard front end
   Fetches the analysis from the Python server and draws it.
   ============================================================= */

const COLORS = { Low: "#0F8B8D", Medium: "#E0B000", High: "#E2711D", Critical: "#C8102E" };
const LEVELS = ["Low", "Medium", "High", "Critical"];
const INK = "#4F46E5", MUTED = "#6B7685", TEAL = "#0F8B8D", RED = "#C8102E", SIGNAL = "#F2B705";
const AREAS = ["operational", "geopolitical", "financial", "environmental", "structural"];

let R = null;              // all results from /api/results
const rendered = {};        // which pages have been drawn already

/* ---------------- small helpers ---------------- */
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v, d = 2) => (v == null ? "–" : Number(v).toLocaleString("en-US",
  { minimumFractionDigits: d, maximumFractionDigits: d }));
const smart = (v) => {                       // pick decimals by size of the number
  const a = Math.abs(v);
  return fmt(v, a >= 100 ? 0 : a >= 1 ? 2 : 4);
};
const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
const money = (v) => "$" + (v / 1e6).toFixed(1) + "M";
const pval = (p) => (p < 0.001 ? "< 0.001" : p.toFixed(3));
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const levelChip = (l) => `<span class="level ${l}">${l}</span>`;
const levelOf = (v) => (v < 25 ? "Low" : v < 45 ? "Medium" : v < 65 ? "High" : "Critical");
const label = (k) => (R.unit2.labels[k] || k.replace(/_/g, " "));

/* ---------------- Plotly defaults ---------------- */
const BASE = {
  font: { family: "Archivo, Helvetica Neue, Arial, sans-serif", color: "#1C2533", size: 12 },
  paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  margin: { l: 56, r: 18, t: 12, b: 48 },
  xaxis: { gridcolor: "#F0F2F5", zerolinecolor: "#E6E9EE", linecolor: "#E6E9EE", automargin: true },
  yaxis: { gridcolor: "#F0F2F5", zerolinecolor: "#E6E9EE", linecolor: "#E6E9EE", automargin: true },
  legend: { orientation: "h", y: -0.18 },
  hoverlabel: { font: { family: "Archivo, sans-serif" } },
  colorway: [INK, SIGNAL, TEAL, "#E2711D", RED, "#7A8CA3"],
};
function merge(a, b) {
  for (const k in b) {
    if (b[k] && typeof b[k] === "object" && !Array.isArray(b[k]) && a[k] && typeof a[k] === "object") merge(a[k], b[k]);
    else a[k] = b[k];
  }
  return a;
}
function plot(id, data, layout = {}) {
  Plotly.react(id, data, merge(structuredClone(BASE), layout), { displayModeBar: false, responsive: true, topojsonURL: "/topojson/" });
}

/* ---------------- routing ---------------- */
const PAGES = {
  overview: renderOverview, suppliers: renderSuppliers, whatif: renderWhatif,
  unit1: renderUnit1, unit2: renderUnit2, unit3: renderUnit3, unit4: renderUnit4, unit5: renderUnit5,
};
function show(page) {
  if (!PAGES[page]) page = "overview";
  document.querySelectorAll(".page").forEach((p) => p.classList.toggle("active", p.id === page));
  document.querySelectorAll(".nav a").forEach((a) => a.classList.toggle("active", a.dataset.page === page));
  if (!rendered[page]) { PAGES[page](); rendered[page] = true; }
  else document.querySelectorAll(".page.active .js-plotly-plot").forEach((el) => Plotly.Plots.resize(el));
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", () => show(location.hash.slice(1)));

fetch("/api/results")
  .then((r) => { if (!r.ok) throw new Error("server replied " + r.status); return r.json(); })
  .then((data) => {
    R = data;
    $("#loading").remove();
    $("#navFoot").textContent = `Data up to ${R.month}. ${R.suppliers.length} suppliers, 5 sources.`;
    show(location.hash.slice(1) || "overview");
  })
  .catch((e) => {
    const box = $("#loading");
    box.classList.add("error");
    box.innerHTML = `<p>The analysis could not be loaded (${esc(e.message)}). Start the server with
      <b>python server.py</b> and open <b>http://127.0.0.1:5000</b>. Opening index.html directly will not work.</p>`;
  });

/* =============================================================
   OVERVIEW
   ============================================================= */
function renderOverview() {
  const o = R.overview;
  $("#heroTitle").textContent = `${o.likely} of ${o.n} suppliers are on high alert for ${R.next_month}`;
  $("#heroLede").textContent =
    `Each has at least a ${pct(o.alert)} predicted chance of a disruption next month, covering ` +
    `${money(o.spend_at_risk)} of annual spend. Built from five data sources up to ${R.month}.`;

  $("#figures").innerHTML = [
    ["Average risk score", `${fmt(o.avg_score, 1)} / 100`],
    ["High or critical risk", o.high],
    ["On high alert", o.likely],
    ["Annual spend on alert", money(o.spend_at_risk)],
  ].map(([t, v]) => `<div><dt>${t}</dt><dd>${v}</dd></div>`).join("");

  const traces = LEVELS.map((l) => {
    const s = R.suppliers.filter((x) => x.level === l);
    return {
      type: "scattergeo", name: l, lat: s.map((x) => x.lat), lon: s.map((x) => x.lon),
      customdata: s.map((x) => x.id), hoverinfo: "text",
      text: s.map((x) => `<b>${esc(x.name)}</b><br>${x.country}, ${x.category}<br>` +
        `Risk ${x.score.toFixed(0)} (${l}), ${pct(x.prob)} chance of disruption<br><i>Click for details</i>`),
      marker: { size: s.map((x) => 7 + Math.sqrt(x.spend) / 110), color: COLORS[l], opacity: 0.88,
        line: { color: "#fff", width: 1 } },
    };
  });
  plot("map", traces, {
    margin: { l: 0, r: 0, t: 0, b: 0 }, showlegend: false,
    geo: { projection: { type: "natural earth" }, showframe: false, bgcolor: "rgba(0,0,0,0)",
      showland: true, landcolor: "#D5DAF5", showocean: true, oceancolor: "rgba(224, 240, 248, 0.7)",
      showcountries: true, countrycolor: "#FFFFFF", coastlinecolor: "#FFFFFF", lataxis: { range: [-45, 68] } },
  });
  $("#map").on("plotly_click", (e) => openSupplier(e.points[0].customdata));

  const counts = LEVELS.map((l) => R.suppliers.filter((x) => x.level === l).length);
  $("#mapLegend").innerHTML = LEVELS.map((l, i) =>
    `<span><i class="dot" style="background:${COLORS[l]}"></i>${l} (${counts[i]})</span>`).join("") +
    `<span>Circle size shows annual spend</span>`;

  plot("trendChart", [
    { type: "bar", name: "Disruption rate (%)", x: o.trend.month, y: o.trend.dis, marker: { color: "#C9D3DD" } },
    { type: "scatter", mode: "lines+markers", name: "Average risk score", x: o.trend.month, y: o.trend.risk, yaxis: "y2",
      line: { color: INK, width: 3 } },
  ], { yaxis: { title: "Disruption %" }, yaxis2: { title: "Risk score", overlaying: "y", side: "right",
    showgrid: false }, margin: { r: 50 }, legend: { y: -0.3 } });

  plot("heatChart", [{
    type: "heatmap", z: o.heat.values, x: o.heat.areas, y: o.heat.regions, zmin: 0, zmax: 80,
    colorscale: [[0, "#F3F6F9"], [0.5, SIGNAL], [1, RED]], texttemplate: "%{z:.0f}",
    hovertemplate: "%{y}, %{x}: %{z:.1f}<extra></extra>", showscale: false,
  }], { margin: { l: 80, b: 40 } });
}

function openSupplier(id) {
  pendingSupplier = id;
  if (location.hash === "#suppliers") selectSupplier(id);
  else location.hash = "suppliers";
}

/* =============================================================
   SUPPLIERS
   ============================================================= */
let pendingSupplier = null;
const supFilter = { levels: new Set(LEVELS), text: "" };

function renderSuppliers() {
  $("#levelFilter").innerHTML = LEVELS.map((l) => `<button type="button" class="on" data-l="${l}">${l}</button>`).join("");
  $("#levelFilter").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    b.classList.toggle("on");
    supFilter.levels.has(b.dataset.l) ? supFilter.levels.delete(b.dataset.l) : supFilter.levels.add(b.dataset.l);
    drawSupTable();
  });
  $("#supSearch").addEventListener("input", (e) => { supFilter.text = e.target.value.toLowerCase(); drawSupTable(); });
  $("#supTable tbody").addEventListener("click", (e) => {
    const tr = e.target.closest("tr"); if (tr) selectSupplier(tr.dataset.id);
  });
  $("#supTable tbody").addEventListener("keydown", (e) => {
    const tr = e.target.closest("tr"); if (tr && e.key === "Enter") selectSupplier(tr.dataset.id);
  });
  drawSupTable();
  selectSupplier(pendingSupplier || R.suppliers[0].id);
}
// when coming from the map after the page already exists
window.addEventListener("hashchange", () => {
  if (location.hash === "#suppliers" && rendered.suppliers && pendingSupplier) selectSupplier(pendingSupplier);
});

function drawSupTable() {
  const t = supFilter.text;
  const rows = R.suppliers.filter((s) => supFilter.levels.has(s.level) &&
    (!t || `${s.name} ${s.country} ${s.id} ${s.category}`.toLowerCase().includes(t)));
  $("#supTable tbody").innerHTML = rows.length ? rows.map((s) => `
    <tr class="clickable" tabindex="0" data-id="${s.id}">
      <td><b>${esc(s.name)}</b><div class="sub">${s.id}, ${s.category}</div></td>
      <td>${s.country}</td>
      <td>${levelChip(s.level)}</td>
      <td class="num">${s.score.toFixed(0)}</td>
      <td class="num"><div class="prob-bar ${s.prob >= R.overview.alert ? "alert" : ""}">
        ${pct(s.prob)}<span><i style="width:${s.prob * 100}%"></i></span></div></td>
    </tr>`).join("") : `<tr><td colspan="5" class="empty">No suppliers match. Clear the search or turn a risk level back on.</td></tr>`;
}

function barsHTML(sub, ghost) {
  return `<div class="bars">${AREAS.map((a) => {
    const v = sub[a];
    const g = ghost ? `<span class="bar-ghost" style="left:${ghost[a]}%" title="Before: ${ghost[a].toFixed(0)}"></span>` : "";
    return `<div class="bar-row"><span>${cap(a)} <span class="sub">${Math.round(R.weights[a] * 100)}%</span></span>
      <span class="bar-track"><span class="bar-fill" style="width:${v}%;background:${COLORS[levelOf(v)]}"></span>${g}</span>
      <b>${v.toFixed(0)}</b></div>`;
  }).join("")}</div>`;
}
function recsHTML(recs) {
  return `<ul class="recs">${recs.map((r) =>
    `<li class="${r.startsWith("URGENT") ? "urgent" : ""}">${esc(r)}</li>`).join("")}</ul>`;
}

async function selectSupplier(id) {
  pendingSupplier = null;
  const s = R.suppliers.find((x) => x.id === id);
  if (!s) return;
  document.querySelectorAll("#supTable tbody tr").forEach((tr) => tr.classList.toggle("selected", tr.dataset.id === id));
  const res = await fetch(`/api/supplier/${id}`).then((r) => r.json());
  $("#supDetail").innerHTML = `
    <div class="detail-head">
      <h2>${esc(s.name)}</h2>
      <p class="detail-meta">${s.id}, ${s.country} (${s.region}), ${s.category}, tier ${s.tier}${s.single_source ? ", only source for its parts" : ""}</p>
    </div>
    <dl class="duo">
      <div><dt>Risk score</dt><dd>${s.score.toFixed(0)} ${levelChip(s.level)}</dd></div>
      <div><dt>Chance of disruption next month</dt><dd>${pct(s.prob)}</dd></div>
    </dl>
    <h4>Risk breakdown <span class="sub">(weight in overall score)</span></h4>
    ${barsHTML(s.sub)}
    <h4>Last 24 months</h4>
    <div id="supHist" class="chart chart-sm"></div>
    <h4>Recommended actions</h4>
    ${recsHTML(res.recs)}`;
  const ev = res.month.map((m, i) => (res.events[i] ? i : -1)).filter((i) => i >= 0);
  plot("supHist", [
    { type: "bar", name: "Delay (days)", x: res.month, y: res.delay, marker: { color: "#D3DCE5" } },
    { type: "scatter", mode: "lines", name: "Risk score", x: res.month, y: res.score, yaxis: "y2", line: { color: INK, width: 2.5 } },
    { type: "scatter", mode: "markers", name: "Disruption", x: ev.map((i) => res.month[i]), y: ev.map((i) => res.score[i]),
      yaxis: "y2", marker: { color: RED, size: 10, symbol: "x" } },
  ], { yaxis: { title: "Delay (days)" }, yaxis2: { overlaying: "y", side: "right", showgrid: false, title: "Risk score" },
    margin: { r: 46, b: 30 }, legend: { y: -0.25 } });
}

/* =============================================================
   WHAT-IF
   ============================================================= */
const SLIDERS = [
  { group: "Operations" },
  { key: "delay_days", label: "Average delay (days)", min: 0, max: 20, step: 0.5, show: (v) => fmt(v, 1) },
  { key: "on_time_rate", label: "On-time rate", min: 0.3, max: 1, step: 0.01, show: (v) => pct(v) },
  { key: "defect_rate", label: "Defect rate", min: 0, max: 0.08, step: 0.001, show: (v) => pct(v, 1) },
  { key: "order_fill_rate", label: "Order fill rate", min: 0.5, max: 1, step: 0.01, show: (v) => pct(v) },
  { group: "Geopolitics and environment" },
  { key: "political_stability", label: "Political stability", min: -2.5, max: 2.5, step: 0.1, show: (v) => fmt(v, 1) },
  { key: "news_sentiment", label: "News sentiment", min: -1, max: 1, step: 0.05, show: (v) => fmt(v, 2) },
  { key: "extreme_weather_index", label: "Extreme weather index", min: 0, max: 10, step: 0.5, show: (v) => fmt(v, 1) },
  { key: "trade_restriction", label: "Trade restriction in force", toggle: true },
  { key: "natural_disaster", label: "Natural disaster this month", toggle: true },
  { group: "Finance and structure" },
  { key: "credit_score", label: "Credit score", min: 400, max: 850, step: 5, show: (v) => fmt(v, 0) },
  { key: "debt_ratio", label: "Debt ratio", min: 0.05, max: 1, step: 0.01, show: (v) => fmt(v, 2) },
  { key: "revenue_growth", label: "Revenue growth", min: -0.3, max: 0.3, step: 0.01, show: (v) => pct(v) },
  { key: "single_source", label: "Only source for this part", toggle: true },
];
let wiTimer = null, wiBase = null;

function renderWhatif() {
  $("#wiSupplier").innerHTML = R.suppliers.map((s) =>
    `<option value="${s.id}">${s.id}: ${esc(s.name)} (${s.level})</option>`).join("");
  $("#wiSupplier").addEventListener("change", loadWhatifBase);
  $("#wiReset").addEventListener("click", loadWhatifBase);
  $("#wiSliders").addEventListener("input", () => { updateOutputs(); clearTimeout(wiTimer); wiTimer = setTimeout(runWhatif, 160); });
  loadWhatifBase();
}

function loadWhatifBase() {
  const s = R.suppliers.find((x) => x.id === $("#wiSupplier").value);
  $("#wiSliders").innerHTML = SLIDERS.map((c) => {
    if (c.group) return `<div class="slider-group">${c.group}</div>`;
    const v = s.values[c.key];
    if (c.toggle) return `<label class="toggle"><input type="checkbox" data-key="${c.key}" ${v ? "checked" : ""}>${c.label}</label>`;
    const val = Math.min(c.max, Math.max(c.min, v));
    return `<div class="slider"><label for="wi_${c.key}">${c.label}<output id="out_${c.key}"></output></label>
      <input type="range" id="wi_${c.key}" data-key="${c.key}" min="${c.min}" max="${c.max}" step="${c.step}" value="${val}"></div>`;
  }).join("");
  wiBase = null;
  updateOutputs();
  runWhatif();
}

function updateOutputs() {
  SLIDERS.filter((c) => c.key && !c.toggle).forEach((c) => {
    $(`#out_${c.key}`).textContent = c.show(+$(`#wi_${c.key}`).value);
  });
}

async function runWhatif() {
  const s = R.suppliers.find((x) => x.id === $("#wiSupplier").value);
  const values = {};
  document.querySelectorAll("#wiSliders [data-key]").forEach((el) => {
    values[el.dataset.key] = el.type === "checkbox" ? (el.checked ? 1 : 0) : +el.value;
  });
  const r = await fetch("/api/whatif", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: s.id, values }) }).then((x) => x.json());
  if (!wiBase) wiBase = r;                      // first run = the supplier's actual values
  const dScore = r.score - wiBase.score, dProb = (r.prob - wiBase.prob) * 100;
  const delta = (d, unit) => Math.abs(d) < 0.05 ? "" :
    `<span class="delta ${d > 0 ? "up" : "down"}">${d > 0 ? "+" : "−"}${Math.abs(d).toFixed(1)}${unit}</span>`;
  $("#wiResult").innerHTML = `
    <h3>Result for this scenario</h3>
    <p class="note">Changes are compared with ${esc(s.name)}'s actual values. The black tick on each bar marks the starting point.</p>
    <dl class="duo">
      <div><dt>Risk score</dt><dd>${r.score.toFixed(0)}${delta(dScore, "")}</dd>${levelChip(r.level)}</div>
      <div><dt>Chance of disruption</dt><dd>${pct(r.prob)}${delta(dProb, " pts")}</dd>
        ${r.prob >= R.overview.alert ? `<span class="level Critical">High alert</span>` : ""}</div>
    </dl>
    ${barsHTML(r.sub, wiBase.sub)}
    <h4>Recommended actions</h4>
    ${recsHTML(r.recs)}`;
}

/* =============================================================
   UNIT 1: cleaning
   ============================================================= */
function renderUnit1() {
  const u = R.unit1;
  const grain = { suppliers: "one row per supplier", operations: "supplier × month", environment: "country × month",
    geopolitics: "country × month", financials: "supplier × quarter" };
  $("#u1Sources").innerHTML = Object.entries(u.shape_raw).map(([n, s]) =>
    `<div><b>${cap(n)}</b><span>${s[0].toLocaleString()} rows, ${s[1]} columns<br>${grain[n]}</span></div>`).join("");

  $("#u1Types").innerHTML = `<thead><tr><th>Column</th><th>Example value</th><th>Type</th><th>Kind</th></tr></thead><tbody>` +
    u.types.map((t) => `<tr><td><b>${t.column}</b></td><td>${esc(t.example)}</td><td>${t.type}</td><td>${t.subtype}</td></tr>`).join("") + "</tbody>";

  $("#u1Problems").innerHTML = `<thead><tr><th>Problem</th><th class="num">Rows</th><th>How it was fixed</th></tr></thead><tbody>` +
    u.problems.map((p) => `<tr><td><b>${p.problem}</b><div class="sub">${p.where}</div></td><td class="num">${p.count}</td><td>${p.fix}</td></tr>`).join("") + "</tbody>";

  plot("u1Missing", [{ type: "bar", orientation: "h", y: u.missing.map((m) => m.column), x: u.missing.map((m) => m.missing),
    text: u.missing.map((m) => `${m.missing} (${m.percent}%)`), textposition: "outside", marker: { color: INK },
    hovertemplate: "%{y}: %{x}<extra></extra>", cliponaxis: false }],
    { xaxis: { title: "Missing values" }, margin: { l: 10, r: 70 } });

  const best = u.imputation[0];
  $("#u1ImpNote").textContent = `We hid ${u.hidden} known defect-rate values, filled them with each method, and measured the ` +
    `mean absolute error (MAE) against the true values. ${best.method} wins because a supplier's defect rate changes ` +
    `smoothly from month to month, so its neighbours are the best guide.`;
  const imp = [...u.imputation].reverse();
  plot("u1Imp", [{ type: "bar", orientation: "h", y: imp.map((m) => m.method), x: imp.map((m) => m.mae),
    marker: { color: imp.map((m) => (m.method === best.method ? TEAL : "#9AAABD")) },
    text: imp.map((m) => m.mae.toFixed(4)), textposition: "outside", cliponaxis: false,
    hovertemplate: "%{y}: MAE %{x:.4f}<extra></extra>" }],
    { xaxis: { title: "Mean absolute error (lower is better)" }, margin: { l: 10, r: 60 } });

  $("#u1Log").innerHTML = u.log.map((l) => `<li>${esc(l)}</li>`).join("");
}

/* =============================================================
   UNIT 2: EDA
   ============================================================= */
let u2Kind = "histogram", u2Mode = "corr";

function renderUnit2() {
  const u = R.unit2;
  const opts = (sel) => Object.keys(u.labels).map((k) => `<option value="${k}" ${k === sel ? "selected" : ""}>${u.labels[k]}</option>`).join("");
  $("#u2Var").innerHTML = opts("delay_days");
  $("#u2X").innerHTML = opts("political_stability");
  $("#u2Y").innerHTML = opts("delay_days");
  $("#u2OutVar").innerHTML = opts("defect_rate");

  $("#u2Var").addEventListener("change", drawUni);
  $("#u2Kind").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    u2Kind = b.dataset.kind;
    $("#u2Kind").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
    drawUni();
  });
  $("#u2X").addEventListener("change", drawScatter);
  $("#u2Y").addEventListener("change", drawScatter);
  $("#u2Matrix").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    u2Mode = b.dataset.m;
    $("#u2Matrix").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
    drawMatrix();
  });
  $("#u2OutVar").addEventListener("change", drawOutliers);

  drawUni(); drawScatter(); drawMatrix(); drawOutliers(); drawDecor();
}

function drawUni() {
  const k = $("#u2Var").value, x = R.unit2.columns[k];
  let data;
  if (u2Kind === "histogram") data = [{ type: "histogram", x, nbinsx: 30, marker: { color: INK, line: { color: "#fff", width: 1 } } }];
  else if (u2Kind === "box") data = [{ type: "box", x, name: "", marker: { color: INK }, boxmean: "sd", fillcolor: "#E0E7FF" }];
  else data = [{ type: "violin", x, name: "", line: { color: INK }, fillcolor: "#E0E7FF", box: { visible: true }, meanline: { visible: true }, points: false }];
  plot("u2Uni", data, { xaxis: { title: label(k) }, yaxis: { title: u2Kind === "histogram" ? "Count" : "" }, showlegend: false });

  $("#u2Freq").innerHTML = `<thead><tr><th>Class interval</th><th class="num">Frequency</th><th class="num">Relative</th><th class="num">Cumulative</th></tr></thead><tbody>` +
    R.unit2.freq[k].map((f) => `<tr><td>${f.interval}</td><td class="num">${f.freq}</td><td class="num">${pct(f.rel, 1)}</td><td class="num">${pct(f.cum, 1)}</td></tr>`).join("") + "</tbody>";
}

function stats(a, b) {
  const n = a.length, ma = a.reduce((s, v) => s + v, 0) / n, mb = b.reduce((s, v) => s + v, 0) / n;
  let cov = 0, va = 0, vb = 0;
  for (let i = 0; i < n; i++) { cov += (a[i] - ma) * (b[i] - mb); va += (a[i] - ma) ** 2; vb += (b[i] - mb) ** 2; }
  return { cov: cov / (n - 1), r: cov / Math.sqrt(va * vb) };
}

function drawScatter() {
  const c = R.unit2.columns, kx = $("#u2X").value, ky = $("#u2Y").value;
  const s = stats(c[kx], c[ky]);
  const strength = Math.abs(s.r) > 0.7 ? "strong" : Math.abs(s.r) > 0.4 ? "moderate" : Math.abs(s.r) > 0.2 ? "weak" : "very weak";
  $("#u2XYStats").innerHTML = `Pearson correlation <b>r = ${s.r.toFixed(3)}</b> (${strength} ${s.r >= 0 ? "positive" : "negative"}), covariance <b>${smart(s.cov)}</b>`;
  const traces = LEVELS.map((l) => {
    const idx = c.risk_level.map((v, i) => (v === l ? i : -1)).filter((i) => i >= 0);
    return { type: "scattergl", mode: "markers", name: l, x: idx.map((i) => c[kx][i]), y: idx.map((i) => c[ky][i]),
      marker: { color: COLORS[l], size: 5, opacity: 0.55 } };
  });
  plot("u2Scatter", traces, { xaxis: { title: label(kx) }, yaxis: { title: label(ky) } });
}

function drawMatrix() {
  const u = R.unit2;
  const names = u.corr.cols.map(label);
  const notes = {
    corr: "Correlation runs from −1 to +1 and ignores units, so every pair can be compared directly. Red means the two rise together; teal means one falls as the other rises.",
    cov: "Covariance has the same sign as correlation but depends on each variable's units. Credit score is measured in hundreds, so its covariances dwarf the rest. This is why correlation is easier to read.",
    pair: "Every variable plotted against every other, coloured by risk level. Look for clear slopes (relationships) and separated colours (variables that distinguish risk).",
  };
  $("#u2MatrixNote").textContent = notes[u2Mode];
  if (u2Mode === "pair") {
    const p = u.pair;
    plot("u2MatrixChart", [{
      type: "splom", dimensions: u.pair_cols.map((k) => ({ label: label(k), values: p[k] })),
      marker: { color: p.risk_level.map((l) => COLORS[l]), size: 4, opacity: 0.6 },
      diagonal: { visible: false }, showupperhalf: false, text: p.risk_level,
    }], { margin: { l: 70, b: 70, t: 10 }, hovermode: "closest" });
    return;
  }
  const m = u2Mode === "corr" ? u.corr : u.cov;
  plot("u2MatrixChart", [{
    type: "heatmap", z: m.values, x: names, y: names, zmid: 0, zmin: u2Mode === "corr" ? -1 : undefined,
    zmax: u2Mode === "corr" ? 1 : undefined, colorscale: [[0, TEAL], [0.5, "#FFFFFF"], [1, RED]],
    texttemplate: u2Mode === "corr" ? "%{z:.2f}" : "%{z:.3s}", textfont: { size: 11 },
    hovertemplate: "%{y} vs %{x}: %{z}<extra></extra>",
  }], { margin: { l: 150, b: 130 }, yaxis: { autorange: "reversed" }, xaxis: { tickangle: -35 } });
}

function drawOutliers() {
  const k = $("#u2OutVar").value, o = R.unit2.outliers[k], x = R.unit2.columns[k];
  const capped = x.map((v) => Math.min(o.upper, Math.max(o.lower, v)));
  plot("u2Out", [
    { type: "box", x, name: "Before", marker: { color: RED }, fillcolor: "#FBE1E5", line: { color: RED } },
    { type: "box", x: capped, name: "After capping", marker: { color: TEAL }, fillcolor: "#E2F2F2", line: { color: TEAL } },
  ], { xaxis: { title: label(k) }, showlegend: false, margin: { l: 100 } });
  $("#u2OutStats").innerHTML = [
    ["Q1 (25th percentile)", smart(o.q1)], ["Q3 (75th percentile)", smart(o.q3)], ["IQR = Q3 − Q1", smart(o.iqr)],
    ["Lower fence", smart(o.lower)], ["Upper fence", smart(o.upper)],
    ["Outliers found", `${o.count} (${pct(o.count / x.length, 1)})`],
  ].map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("");
}

function drawDecor() {
  const d = R.unit2.decor, p = R.unit2.pca;
  $("#u2Decor").innerHTML = `<thead><tr><th>Correlated pair</th><th class="num">r</th><th>Dropped</th></tr></thead><tbody>` +
    d.pairs.map((x) => `<tr><td>${x.a} &amp; ${x.b}</td><td class="num">${x.r.toFixed(2)}</td><td>${x.drop}</td></tr>`).join("") + "</tbody>";
  $("#u2Selected").innerHTML = d.candidates.map((c) =>
    `<span class="chip ${d.dropped.includes(c) ? "drop" : "keep"}">${c}</span>`).join("");
  $("#u2PcaNote").textContent = `${p.n90} of ${p.n} principal components explain 90% of the variance. ` +
    `The components are uncorrelated with each other by construction, which is exactly what decorrelation means.`;
  const pcs = p.ratio.map((_, i) => `PC${i + 1}`);
  plot("u2Pca", [
    { type: "bar", name: "Each component", x: pcs, y: p.ratio.map((v) => v * 100), marker: { color: INK } },
    { type: "scatter", mode: "lines+markers", name: "Cumulative", x: pcs, y: p.cum.map((v) => v * 100), line: { color: SIGNAL, width: 3 } },
  ], { yaxis: { title: "% of variance", range: [0, 105] }, shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 90, y1: 90,
    line: { color: MUTED, dash: "dot", width: 1 } }] });
}

/* =============================================================
   UNIT 3: descriptive
   ============================================================= */
function renderUnit3() {
  const u = R.unit3;
  const cols = ["mean", "median", "mode", "std", "var", "min", "max", "range", "skew", "kurtosis"];
  const heads = ["Mean", "Median", "Mode", "Std dev", "Variance", "Min", "Max", "Range", "Skewness", "Kurtosis"];
  $("#u3Summary").innerHTML = `<thead><tr><th>Variable</th>${heads.map((h) => `<th class="num">${h}</th>`).join("")}</tr></thead><tbody>` +
    u.summary.map((s) => `<tr><td><b>${s.variable}</b></td>${cols.map((c) => `<td class="num">${smart(s[c])}</td>`).join("")}</tr>`).join("") + "</tbody>";

  plot("u3Bar", [{ type: "bar", x: u.by_category.x, y: u.by_category.y, marker: { color: INK },
    text: u.by_category.y.map((v) => v.toFixed(1)), textposition: "outside", cliponaxis: false }],
    { yaxis: { title: "Average risk score" } });

  plot("u3Pie", [{ type: "pie", labels: u.levels.x, values: u.levels.y, sort: false, direction: "clockwise",
    marker: { colors: u.levels.x.map((l) => COLORS[l]), line: { color: "#fff", width: 2 } },
    textinfo: "label+percent", textposition: "outside", automargin: true,
    hovertemplate: "%{label}: %{value} suppliers<extra></extra>" }],
    { showlegend: false, margin: { t: 30, b: 30, l: 30, r: 30 } });

  plot("u3Line", [
    { type: "scatter", mode: "lines+markers", name: "Average delay (days)", x: u.monthly.month, y: u.monthly.delay, line: { color: INK, width: 3 } },
    { type: "scatter", mode: "lines+markers", name: "Disruption rate (%)", x: u.monthly.month, y: u.monthly.disruption, yaxis: "y2", line: { color: RED, width: 2, dash: "dot" } },
  ], { yaxis: { title: "Days" }, yaxis2: { title: "%", overlaying: "y", side: "right", showgrid: false },
    xaxis: { nticks: 8 }, margin: { r: 40 }, legend: { y: -0.22 } });

  plot("u3Bar2", [{ type: "bar", orientation: "h", y: u.by_region.x, x: u.by_region.y, marker: { color: SIGNAL },
    text: u.by_region.y.map((v) => v.toFixed(1) + "%"), textposition: "outside", cliponaxis: false }],
    { xaxis: { title: "% of supplier-months with a disruption" }, yaxis: { autorange: "reversed" }, margin: { r: 50 } });

  // dendrogram drawn from scipy's coordinates
  const d = u.dendro;
  const lines = d.icoord.map((xs, i) => ({ type: "scatter", mode: "lines", x: xs, y: d.dcoord[i],
    line: { color: INK, width: 2 }, hoverinfo: "skip", showlegend: false }));
  plot("u3Dendro", lines, {
    xaxis: { tickvals: d.labels.map((_, i) => 5 + 10 * i), ticktext: d.labels, tickangle: -45, showgrid: false, zeroline: false },
    yaxis: { title: "Distance (dissimilarity)" }, margin: { b: 110 },
  });
  const groups = Object.values(d.clusters).map((cs) => ({ cs, risk: cs.reduce((s, c) => s + d.risk[c], 0) / cs.length }))
    .sort((a, b) => a.risk - b.risk);
  const names = ["Lower-risk group", "Middle group", "Higher-risk group"];
  $("#u3Clusters").innerHTML = `<h4 style="margin-top:0">Cutting the tree into 3 clusters</h4>` + groups.map((g, i) =>
    `<div class="cluster"><b>${names[i] || "Group " + (i + 1)} <span class="sub">average risk ${g.risk.toFixed(1)}</span></b>
     <div class="chip-list">${g.cs.map((c) => `<span class="chip">${c}</span>`).join("")}</div></div>`).join("");
}

/* =============================================================
   UNIT 4: hypothesis tests
   ============================================================= */
function renderUnit4() {
  const u = R.unit4;
  $("#u4Intro").textContent = `Each test starts from a null hypothesis (H₀) of "no effect". If the p-value is below ` +
    `α = ${u.alpha}, results this extreme would be very unlikely if H₀ were true, so we reject it.`;

  $("#u4Tests").innerHTML = u.tests.map((t) => {
    const reject = t.decision.startsWith("Reject");
    const right = t.chart === "box" ? `<div id="chart_${t.id}" class="chart chart-sm"></div>` : `
      <h4 style="margin-top:0">Observed counts <span class="sub">(expected if independent)</span></h4>
      <div class="table-wrap"><table class="table compact ct"><thead><tr><th></th>${t.cols.map((c) => `<th class="num">${c}</th>`).join("")}</tr></thead><tbody>
      ${t.rows.map((r, i) => `<tr><td><b>${r}</b></td>${t.observed[i].map((v, j) =>
        `<td class="num">${v} <span class="exp">(${t.expected[i][j]})</span></td>`).join("")}</tr>`).join("")}
      </tbody></table></div>`;
    return `<article class="panel test">
      <div>
        <p class="test-type">${t.test}</p>
        <h3>${t.question}</h3>
        <div class="hyp"><b>H₀</b><span>${t.h0}</span><b>H₁</b><span>${t.h1}</span></div>
        <div class="verdict">
          <div><span>Statistic</span><strong>${t.stat_name} = ${t.stat.toFixed(2)}${t.dof ? ` <span class="sub">(df ${t.dof})</span>` : ""}</strong></div>
          <div><span>p-value</span><strong>${pval(t.p)}</strong></div>
          <span class="decision ${reject ? "reject" : "keep"}">${t.decision}</span>
        </div>
        <p class="meaning">${t.meaning}</p>
      </div>
      <div>${right}</div>
    </article>`;
  }).join("");

  u.tests.filter((t) => t.chart === "box").forEach((t) => {
    plot(`chart_${t.id}`, t.groups.map((g, i) => ({ type: "box", y: g.values, name: g.name, boxmean: true,
      marker: { color: [INK, SIGNAL, TEAL, "#E2711D", RED][i % 5] }, boxpoints: false })),
      { yaxis: { title: t.y }, showlegend: false });
  });

  $("#u4RootNote").textContent = `For the ${u.root.n} supplier-months that had a disruption, the left chart shows which ` +
    `risk area had the highest sub-score. The right chart compares average sub-scores in disrupted and normal months.`;
  plot("u4Root", [{ type: "bar", x: u.root.x, y: u.root.y, marker: { color: RED },
    text: u.root.y, textposition: "outside", cliponaxis: false }], { yaxis: { title: "Disruptions" } });
  plot("u4Compare", [
    { type: "bar", name: "Disrupted months", x: u.compare.areas, y: u.compare.disrupted, marker: { color: RED } },
    { type: "bar", name: "Normal months", x: u.compare.areas, y: u.compare.normal, marker: { color: "#9AAABD" } },
  ], { barmode: "group", yaxis: { title: "Average sub-score" } });
}

/* =============================================================
   UNIT 5: prediction
   ============================================================= */
function renderUnit5() {
  const u = R.unit5, c = u.classification;
  $("#u5FLNote").textContent = `Each row is one supplier in one month. The features describe that month; the label says ` +
    `whether the supplier was disrupted the following month. ${pct(c.base_rate, 1)} of rows have label 1.`;
  $("#u5Features").innerHTML = c.features.map((f) => `<span class="chip">${f}</span>`).join("");

  // simple regression
  const s = u.simple;
  $("#u5SimpleEq").textContent = `Delay = ${s.intercept.toFixed(2)} ${s.slope < 0 ? "−" : "+"} ${Math.abs(s.slope).toFixed(2)} × Political stability`;
  $("#u5SimpleNote").textContent = `R² = ${s.r2.toFixed(2)}: political stability on its own explains ${pct(s.r2)} of the ` +
    `variation in delay. Each 1-point drop in stability adds about ${Math.abs(s.slope).toFixed(1)} days.`;
  plot("u5Simple", [
    { type: "scattergl", mode: "markers", name: "Supplier-months", x: s.x, y: s.y, marker: { color: "#9AAABD", size: 5, opacity: 0.6 } },
    { type: "scatter", mode: "lines", name: "Fitted line", x: s.line_x, y: s.line_y, line: { color: RED, width: 3 } },
  ], { xaxis: { title: "Political stability" }, yaxis: { title: "Delay (days)" }, legend: { y: -0.3 } });

  // multiple regression
  const m = u.multiple;
  $("#u5MultiNote").textContent = `Using six features together raises R² to ${m.r2.toFixed(2)} on unseen test data, ` +
    `with a typical error (RMSE) of ${m.rmse.toFixed(2)} days.`;
  $("#u5Coef").innerHTML = `<thead><tr><th>Feature</th><th class="num">Coefficient</th><th>Meaning</th></tr></thead><tbody>` +
    `<tr><td>Intercept</td><td class="num">${m.intercept.toFixed(3)}</td><td class="sub">baseline delay</td></tr>` +
    m.features.map((f, i) => `<tr><td>${f}</td><td class="num">${m.coef[i].toFixed(3)}</td>
      <td class="sub">${m.coef[i] > 0 ? "+" : "−"}${Math.abs(m.coef[i]).toFixed(3)} days per unit</td></tr>`).join("") + "</tbody>";
  const lo = Math.min(...m.actual, ...m.pred), hi = Math.max(...m.actual, ...m.pred);
  plot("u5Multi", [
    { type: "scattergl", mode: "markers", name: "Test rows", x: m.actual, y: m.pred, marker: { color: INK, size: 5, opacity: 0.5 } },
    { type: "scatter", mode: "lines", name: "Perfect prediction", x: [lo, hi], y: [lo, hi], line: { color: SIGNAL, width: 2, dash: "dash" } },
  ], { xaxis: { title: "Actual delay" }, yaxis: { title: "Predicted delay" }, showlegend: false });

  // classification
  const names = Object.keys(c.results);
  const metrics = ["Accuracy", "Precision", "Recall", "F1", "ROC AUC"];
  $("#u5ClfNote").textContent = `Trained on ${c.n_train.toLocaleString()} rows, tested on ${c.n_test.toLocaleString()} unseen rows. ` +
    `Recall matters most here: it is the share of real disruptions the model catches. Precision is how many alarms were real.`;
  $("#u5Metrics").innerHTML = `<thead><tr><th>Model</th>${metrics.map((x) => `<th class="num">${x}</th>`).join("")}</tr></thead><tbody>` +
    names.map((n) => `<tr><td><b>${n}</b></td>${metrics.map((x) => {
      const best = Math.max(...names.map((k) => c.results[k][x])) === c.results[n][x];
      return `<td class="num ${best ? "best" : ""}">${c.results[n][x].toFixed(3)}</td>`;
    }).join("")}</tr>`).join("") + "</tbody>";

  plot("u5Roc", [
    ...names.map((n, i) => ({ type: "scatter", mode: "lines", name: `${n} (AUC ${c.results[n]["ROC AUC"].toFixed(2)})`,
      x: c.results[n].fpr, y: c.results[n].tpr, line: { color: [INK, SIGNAL][i], width: 3 } })),
    { type: "scatter", mode: "lines", name: "Random guess", x: [0, 1], y: [0, 1], line: { color: MUTED, dash: "dot", width: 1 } },
  ], { xaxis: { title: "False positive rate" }, yaxis: { title: "True positive rate" }, legend: { y: -0.3 } });

  [["u5CmLog", names[0]], ["u5CmSvm", names[1]]].forEach(([id, n]) => {
    plot(id, [{ type: "heatmap", z: c.results[n].confusion, x: ["Predicted no", "Predicted yes"], y: ["Actual no", "Actual yes"],
      colorscale: [[0, "#F3F6F9"], [1, "#A5B4FC"]], showscale: false, texttemplate: "%{z}", textfont: { size: 18, color: "#1C2533" },
      hovertemplate: "%{y}, %{x}: %{z}<extra></extra>" }],
      { title: { text: n, font: { size: 13 }, y: 0.97 }, margin: { t: 34, l: 80 }, yaxis: { autorange: "reversed" } });
  });

  plot("u5LogCoef", [{ type: "bar", orientation: "h", x: c.coef.x, y: c.coef.y,
    marker: { color: c.coef.x.map((v) => (v > 0 ? RED : TEAL)) },
    hovertemplate: "%{y}: %{x:.3f}<extra></extra>" }],
    { xaxis: { title: "Coefficient (standardised)" }, margin: { l: 160 } });
}
