// ترقية الواجهة: شارت أدق (حجم + قيم الشمعة + دخول/وقف/هدف) وفلتر الاستراتيجيات
let onlyActive = false;
const baseFilter = getFilteredItems;
getFilteredItems = () => baseFilter().filter((i) => !onlyActive || (i.strategies || []).some((s) => s.active));

const stratBtn = document.createElement("button");
stratBtn.className = "chip-btn setup-chip";
stratBtn.textContent = "إشارة استراتيجية الآن";
stratBtn.onclick = () => { onlyActive = !onlyActive; stratBtn.classList.toggle("on", onlyActive); renderAll(); };
document.querySelector(".cond-toggles").prepend(stratBtn);

let tf = "D", liveTV = true, shownTV = "";
const bar = document.createElement("div");
bar.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px";
document.getElementById("dockedChartContainer").before(bar);
const addButton = (text, on, click) => {
  const b = document.createElement("button");
  b.textContent = text;
  if (on) b.className = "active";
  b.onclick = click;
  bar.append(b);
};
function weekly(rows) {
  const weeks = new Map();
  rows.forEach((r) => {
    const day = new Date(r.time + "T00:00:00Z");
    day.setUTCDate(day.getUTCDate() - day.getUTCDay());
    const key = day.toISOString().slice(0, 10);
    const w = weeks.get(key);
    if (!w) weeks.set(key, { time: key, open: r.open, high: r.high, low: r.low, close: r.close, volume: r.volume });
    else Object.assign(w, { high: Math.max(w.high, r.high), low: Math.min(w.low, r.low), close: r.close, volume: w.volume + r.volume });
  });
  return [...weeks.values()];
}
function hourly(rows) {
  const hours = new Map();
  rows.forEach((r) => {
    const key = r.time - (r.time % 3600);
    const h = hours.get(key);
    if (!h) hours.set(key, { ...r, time: key });
    else Object.assign(h, { high: Math.max(h.high, r.high), low: Math.min(h.low, r.low), close: r.close, volume: h.volume + r.volume });
  });
  return [...hours.values()];
}
function sizing(s) {
  const money = Number(localStorage.getItem("turkiCapital")) || 0;
  if (!money) return "";
  const risk = s.entry - s.stop;
  const qty = Math.max(0, Math.floor(Math.min((money * 0.01) / risk, money / s.entry)));
  return `الكمية بمخاطرة 1% من رأس المال: ${qty} سهم`;
}

renderPinnedChart = function () {
  const box = document.getElementById("dockedChartContainer");
  const title = document.getElementById("dockedChartTitle");
  const stats = document.getElementById("dockedChartStats");
  const pin = state.pinnedChart;
  const item = pin && findStockInPayload(pin.market, pin.symbol);
  const us = pin?.market === "US";
  const tvSymbol = item && (us ? item.symbol.replace("-", ".") : "TADAWUL:" + item.symbol.replace(".SR", ""));
  bar.innerHTML = "";
  if (item && us) {
    addButton("مباشر (TradingView)", liveTV, () => { liveTV = true; renderPinnedChart(); });
    addButton("شارت الرادار", !liveTV, () => { liveTV = false; renderPinnedChart(); });
  }
  if (item && !(us && liveTV)) {
    const frames = [["D", "يوم"], ["W", "أسبوع"]];
    if (item.intraday?.candles) frames.unshift(["15", "15 دقيقة"], ["60", "ساعة"]);
    if (!frames.some(([k]) => k === tf)) tf = "D";
    frames.forEach(([k, t]) => addButton(t, tf === k, () => { tf = k; renderPinnedChart(); }));
    addButton("فتح في TradingView", false, () => window.open("https://www.tradingview.com/chart/?symbol=" + tvSymbol, "_blank"));
  }
  if (item) addButton("رأس المال", false, () => {
    const input = document.createElement("input");
    input.type = "text";
    input.inputMode = "numeric";
    input.placeholder = "اكتب المبلغ ثم Enter";
    input.onchange = () => { localStorage.setItem("turkiCapital", input.value.replace(/[^0-9.]/g, "")); renderPinnedChart(); };
    bar.append(input);
    input.focus();
  });
  if (dockedChartInstance) { dockedChartInstance.remove(); dockedChartInstance = null; }
  if (item && us && liveTV) {
    box.style.height = (window.innerWidth < 700 ? 420 : 600) + "px";
    if (shownTV !== tvSymbol || !box.querySelector("iframe")) {
      shownTV = tvSymbol;
      box.innerHTML = `<iframe style="width:100%;height:100%;border:0" allowfullscreen src="${tvUrl(tvSymbol)}"></iframe>`;
    }
    title.textContent = item.symbol + " — شارت مباشر";
    stats.style.whiteSpace = "pre-line";
    stats.textContent = (item.strategies || []).filter((s) => s.active)
      .map((s) => `✅ ${s.name}: دخول ${s.entry}، وقف ${s.stop}، خروج فوق متوسط 5 (حالياً) ${s.target}. ${sizing(s)}`).join("\n") || "لا توجد إشارة استراتيجية الآن";
    return;
  }
  box.innerHTML = "";
  if (!item || !window.LightweightCharts) {
    title.textContent = "اضغط على سعر سهم لعرض الشارت";
    stats.textContent = "";
    return;
  }
  const daily = item.candles || [];
  const rows = tf === "W" ? weekly(daily) : tf === "15" ? item.intraday.candles : tf === "60" ? hourly(item.intraday.candles) : daily;
  const height = window.innerWidth < 700 ? 400 : 540;
  box.style.height = height + "px";
  box.style.direction = "ltr";
  const chart = dockedChartInstance = LightweightCharts.createChart(box, {
    timeScale: { timeVisible: tf === "15" || tf === "60" },
    width: box.clientWidth, height,
    layout: { background: { color: "#0b1120" }, textColor: "#cbd5e1" },
    grid: { vertLines: { color: "#172033" }, horzLines: { color: "#172033" } },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal }
  });
  const candles = chart.addCandlestickSeries({ upColor: "#22c55e", downColor: "#ef4444", borderVisible: false, wickUpColor: "#22c55e", wickDownColor: "#ef4444" });
  candles.setData(rows);
  candles.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.24 } });
  const volume = chart.addHistogramSeries({ priceScaleId: "vol", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false });
  volume.setData(rows.map((r) => ({ time: r.time, value: r.volume, color: r.close >= r.open ? "#22c55e66" : "#ef444466" })));
  chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
  const line = (key, color, extra = {}) => chart
    .addLineSeries({ color, lineWidth: 2, priceLineVisible: false, lastValueVisible: false, ...extra })
    .setData(rows.filter((r) => r[key] > 0).map((r) => ({ time: r.time, value: r[key] })));
  line("ma50", "#38bdf8");
  line("ma200", "#f59e0b");
  if (state.showGannOverlay) {
    line("gann_1x1", "#c084fc", { lineStyle: 2 });
    line("gann_1x2", "#a855f7", { lineStyle: 1 });
  }
  const short = { bbdip: "بولنجر", rsi2: "تشبع", down3: "3 هبوط" };
  candles.setMarkers(rows.filter((r) => r.st?.length).map((r) => ({
    time: r.time, position: "belowBar", shape: "arrowUp", color: "#facc15", text: short[r.st[0]]
  })));
  const live = (item.strategies || []).find((s) => s.active);
  if (live && tf === "D") {
    [["دخول", live.entry, "#38bdf8"], ["وقف", live.stop, "#ef4444"], ["خروج تقريبي", live.target, "#22c55e"]]
      .forEach(([t, price, color]) => candles.createPriceLine({ price, color, title: t, lineStyle: 2 }));
  }
  const report = (item.strategies || []).map((s) =>
    `${s.active ? "✅" : "▫️"} ${s.name}: ${s.trades} صفقة، نجاح ${s.win}%، متوسط ${s.avg_r}R${s.trades < 10 ? " (عينة صغيرة)" : ""}`);
  const d = item.intraday;
  if (d) report.push(`15 دقيقة (${d.time}): VWAP ${d.vwap}، قمة الافتتاح ${d.or_high} ${d.active ? "✅ فوقهما" : ""}`);
  if (live) report.push(`دخول ${live.entry}، وقف ${live.stop}، خروج فوق متوسط 5 (حالياً) ${live.target}. ${sizing(live)}`);
  if (!item.strategies) report.push("شغّل الفاحص بعد الترقية لتظهر الاستراتيجيات");
  const head = `${item.symbol}: ${item.price} (${item.change_pct}%)`;
  const show = (r) => { title.textContent = r ? `${item.symbol} ${r.time}  O ${r.open}  H ${r.high}  L ${r.low}  C ${r.close}` : head; };
  show();
  chart.subscribeCrosshairMove((p) => show(rows.find((r) => r.time === p.time)));
  stats.style.whiteSpace = "pre-line";
  stats.textContent = report.join("\n");
  chart.timeScale().fitContent();
};

// زر أفضل الفرص + تحديث البيانات كل 5 دقائق
let onlyBest = false;
const activeFilter = getFilteredItems;
getFilteredItems = () => activeFilter().filter((i) => !onlyBest || (i.strategies || []).some((s) => s.best));
const bestBtn = document.createElement("button");
bestBtn.className = "chip-btn scalp-chip";
bestBtn.textContent = "⭐ أفضل الفرص";
bestBtn.onclick = () => { onlyBest = !onlyBest; bestBtn.classList.toggle("on", onlyBest); renderAll(); };
document.querySelector(".cond-toggles").prepend(bestBtn);
setInterval(() => loadSignals(false), 1800000);
// مسافة فاضية بعد آخر شمعة
function spaceRight() {
  setTimeout(() => {
    const scale = dockedChartInstance?.timeScale();
    const range = scale?.getVisibleLogicalRange();
    if (range) scale.setVisibleLogicalRange({ from: range.from, to: range.to + 25 });
  }, 100);
}
const drawChart = renderPinnedChart;
renderPinnedChart = (...args) => { drawChart(...args); spaceRight(); };
fitAllCandles = () => { dockedChartInstance?.timeScale().fitContent(); spaceRight(); };
// فلتر السعر
const priceRange = { min: "", max: "" };
const beforePrice = getFilteredItems;
getFilteredItems = () => beforePrice().filter((i) =>
  (!priceRange.min || i.price >= Number(priceRange.min)) && (!priceRange.max || i.price <= Number(priceRange.max)));
[["min", "أقل سعر"], ["max", "أعلى سعر"]].forEach(([key, text]) => {
  const input = document.createElement("input");
  input.type = "text";
  input.inputMode = "decimal";
  input.placeholder = text;
  input.oninput = () => { priceRange[key] = input.value.trim(); renderAll(); };
  document.querySelector(".filters-panel .controls-bar").append(input);
});

// إخفاء جان
state.gannOnly = false;
state.showGannOverlay = false;
if (state.sortBy === "gann_liquidity_score") state.sortBy = "setup_score";
syncControlsUI();
const hideGann = document.createElement("style");
hideGann.textContent = "#btnGannFilter,#btnShowGannOverlay,.table-wrap th:nth-child(6),.table-wrap td:nth-child(6):not([colspan]),#infoGrid .detail-item:nth-child(3),.legend-item:nth-child(3),.legend-item:last-child{display:none}";
document.head.append(hideGann);
document.querySelector('#sortSelect option[value="gann_liquidity_score"]')?.remove();
document.querySelector(".brand h1").textContent = "رادار TURKI للزخم والسيولة";
const showInfo = openStockInfo;
openStockInfo = (market, idx) => {
  showInfo(market, idx);
  const extra = document.getElementById("infoExtra");
  extra.textContent = extra.textContent.replace(/جان:.*?(?=ROC)/, "");
};

// أسماء الشركات، المفضلة، وتخطيط مناسب للكمبيوتر والجوال
const layout = document.createElement("style");
layout.textContent = `
.company{display:block;max-width:190px;overflow:hidden;text-overflow:ellipsis;font-size:.75rem;color:var(--muted);direction:ltr;text-align:right}
@media (min-width:1181px){
 .workspace-grid{grid-template-columns:minmax(0,1fr) minmax(0,1.2fr)}
 .table-wrap{max-height:calc(100vh - 24px)} .table-wrap table{min-width:0} th,td{padding:8px 6px}
 #dockedChartContainer{height:calc(100vh - 250px)!important;min-height:440px}
}
@media (min-width:1181px) and (max-width:1700px){.table-wrap :is(th,td):nth-child(n+9):not([colspan]){display:none}}
@media (max-width:760px){
 body{padding:6px} .summary-grid{grid-template-columns:1fr 1fr}
 .cond-toggles{flex-wrap:nowrap;overflow-x:auto;max-width:100%} .cond-toggles button{white-space:nowrap}
 #dockedChartPanel{order:-1;position:static;padding:8px} #dockedChartContainer{height:62vh!important}
 .table-wrap{max-height:none} .table-wrap table{min-width:0} .table-wrap thead{display:none}
 .table-wrap tr{display:grid;grid-template-columns:1.6fr 1fr 1fr;gap:4px;align-items:center;border-bottom:1px solid var(--border);padding:8px}
 .table-wrap td{border:0;padding:0;white-space:normal}
 .table-wrap td:nth-child(n+5):not(:nth-child(7)):not(:nth-child(8)):not([colspan]){display:none}
 .table-wrap td[colspan]{grid-column:1/-1} .company{max-width:40vw}
}`;
document.head.append(layout);

const nameOf = (symbol) => findStockInPayload(state.market, symbol)?.name || "";
const drawTable = renderTable;
renderTable = (items) => {
  drawTable(items);
  document.querySelectorAll("#signalsBody .sym-btn").forEach((b) => {
    const small = document.createElement("span");
    small.className = "company";
    small.textContent = nameOf(b.textContent);
    b.after(small);
  });
};

let favs = [];
try { favs = JSON.parse(localStorage.getItem("turkiFavs")) || []; } catch {}
let onlyFavs = false;
const beforeSearch = getFilteredItems;
getFilteredItems = () => {
  const input = document.getElementById("searchInput");
  const typed = input.value;
  const q = typed.trim().toUpperCase();
  input.value = "";
  const items = beforeSearch();
  input.value = typed;
  state.search = typed;
  saveState();
  return items.filter((i) => (!q || i.symbol.includes(q) || (i.name || "").toUpperCase().includes(q))
    && (!onlyFavs || favs.includes(i.symbol)));
};
document.getElementById("searchInput").placeholder = "بحث بالرمز أو الاسم...";
const favFilter = document.createElement("button");
favFilter.className = "chip-btn";
favFilter.textContent = "♥ مفضلتي";
favFilter.onclick = () => { onlyFavs = !onlyFavs; favFilter.classList.toggle("on", onlyFavs); renderAll(); };
document.querySelector(".cond-toggles").prepend(favFilter);

const info = document.createElement("div");
info.style.cssText = "display:flex;gap:8px;align-items:center;justify-content:space-between;margin-bottom:8px";
const label = document.createElement("span");
const heart = document.createElement("button");
info.append(label, heart);
document.querySelector(".docked-chart-head").prepend(info);
function fitChart() {
  const box = document.getElementById("dockedChartContainer");
  dockedChartInstance?.applyOptions({ width: box.clientWidth, height: box.clientHeight });
}
const drawAll = renderPinnedChart;
renderPinnedChart = (...args) => {
  drawAll(...args);
  const pin = state.pinnedChart;
  const item = pin && findStockInPayload(pin.market, pin.symbol);
  label.textContent = item ? `${item.name || item.symbol} — قوة نسبية ${item.rs_rank ?? "—"}/100` : "";
  heart.hidden = !item;
  heart.textContent = item && favs.includes(item.symbol) ? "♥ في المفضلة" : "♡ أضف للمفضلة";
  heart.onclick = () => {
    favs = favs.includes(item.symbol) ? favs.filter((s) => s !== item.symbol) : [...favs, item.symbol];
    try { localStorage.setItem("turkiFavs", JSON.stringify(favs)); } catch {}
    renderAll();
    renderPinnedChart();
  };
  fitChart();
};
window.addEventListener("resize", fitChart);
const pickChart = selectPriceChart;
selectPriceChart = (market, symbol) => {
  pickChart(market, symbol);
  if (window.innerWidth <= 760) document.getElementById("dockedChartPanel").scrollIntoView({ behavior: "smooth" });
};
// تقييم كل استراتيجية على السوق كامل، ولا تُعتمد الفرصة إلا من استراتيجية رابحة إجمالاً
let scoredData = null;
let board = {};
function scoreStrategies() {
  if (!payloadData || scoredData === payloadData) return;
  scoredData = payloadData;
  board = {};
  Object.entries(payloadData.markets).forEach(([key, market]) => {
    const total = (board[key] = {});
    const all = market.items.flatMap((i) => i.strategies || []);
    all.forEach((s) => {
      const t = (total[s.key] ||= { name: s.name, n: 0, r: 0 });
      t.n += s.trades;
      t.r += s.avg_r * s.trades;
    });
    all.forEach((s) => { s.best = s.best && total[s.key].n >= 30 && total[s.key].r / total[s.key].n > 0.03; });
  });
}
const scorePanel = document.createElement("div");
scorePanel.className = "filters-panel";
document.querySelector(".workspace-grid").before(scorePanel);
const beforeScore = getFilteredItems;
getFilteredItems = () => {
  scoreStrategies();
  scorePanel.textContent = Object.values(board[state.market] || {}).map((t) => {
    const avg = t.n ? t.r / t.n : 0;
    const mark = t.n < 30 ? "⚪" : avg > 0.03 ? "🟢" : avg > 0 ? "🟡" : "🔴";
    return `${mark} ${t.name}: ${avg.toFixed(2)}R من ${t.n} صفقة`;
  }).join("  |  ");
  return beforeScore();
};
if (payloadData) renderAll();

// جدول مضغوط
const compact = document.createElement("style");
compact.textContent = `
body{font-size:calc(13px * var(--font-scale))}
.table-wrap th,.table-wrap td{padding:3px 5px;font-size:calc(12px * var(--font-scale));line-height:1.25}
.table-wrap .sym-btn,.table-wrap .price-btn{padding:0 4px;font-size:inherit}
.table-wrap .badge{padding:0 5px;font-size:inherit}
.company{font-size:10px;max-width:120px}
.stat-card,.filters-panel{padding:6px 10px}
@media (min-width:1181px){
 .workspace-grid{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}
 .table-wrap table{min-width:0}
}
@media (min-width:1181px) and (max-width:2200px){.table-wrap :is(th,td):nth-child(n+9):not([colspan]){display:none}}
`;
document.head.append(compact);
const changeMarket = setMarket;
setMarket = (market) => {
  changeMarket(market);
  const first = getFilteredItems()[0];
  if (!first) return;
  state.pinnedChart = { market, symbol: first.symbol };
  saveState();
  renderAll();
  renderPinnedChart();
};
// الاختبار الأمامي: يقيس إشارات ما بعد تاريخ البدء فقط
const FORWARD_START = "2026-12-14";
function forwardResults(items) {
  const today = new Date().toISOString().slice(0, 10);
  const done = [];
  let open = 0;
  items.forEach((item) => {
    const c = (item.candles || []).filter((x) => x.time < today);
    const busy = {};
    c.forEach((bar, i) => {
      if (bar.time < FORWARD_START || i < 14) return;
      (bar.st || []).forEach((key) => {
        if (i <= (busy[key] ?? -1)) return;
        const atr = c.slice(i - 13, i + 1).reduce((sum, x, n) => {
          const prev = c[i - 14 + n].close;
          return sum + Math.max(x.high - x.low, Math.abs(x.high - prev), Math.abs(x.low - prev));
        }, 0) / 14;
        const next = c[i + 1];
        if (!next || !atr) { open++; busy[key] = c.length; return; }
        const entry = next.open, risk = 2.5 * atr, stop = entry - risk;
        for (let j = i + 1; j < c.length; j++) {
          const ma5 = c.slice(j - 4, j + 1).reduce((sum, x) => sum + x.close, 0) / 5;
          let exit = null;
          if (c[j].low <= stop) exit = Math.min(c[j].open, stop);
          else if (c[j].close > ma5 || j - i >= 8) exit = c[j].close;
          if (exit !== null) {
            done.push((exit - entry - 0.002 * entry) / risk);
            busy[key] = j;
            return;
          }
        }
        open++;
        busy[key] = c.length;
      });
    });
  });
  return { done, open };
}
const forwardPanel = document.createElement("div");
forwardPanel.className = "filters-panel";
document.querySelector(".workspace-grid").before(forwardPanel);
const beforeForward = getFilteredItems;
getFilteredItems = () => {
  const { done, open } = forwardResults(payloadData?.markets?.[state.market]?.items || []);
  const total = done.reduce((a, b) => a + b, 0);
  forwardPanel.textContent = `🧪 اختبار أمامي منذ ${FORWARD_START}: ${done.length} صفقة مغلقة، ${open} مفتوحة` +
    (done.length ? `، نجاح ${Math.round(100 * done.filter((r) => r > 0).length / done.length)}%، متوسط ${(total / done.length).toFixed(2)}R` : "");
  return beforeForward();
};
if (payloadData) renderAll();
// التحديث التلقائي وتنبيه الصوت
let audio = null;
let seenAlerts = null;
let dataTag = "";
let wantSound = false;
try { wantSound = localStorage.getItem("turkiSound") === "1"; } catch {}

const soundBtn = document.createElement("button");
const checkLabel = document.createElement("span");
checkLabel.style.cssText = "color:var(--muted);font-size:11px;align-self:center";
document.querySelector(".topbar .controls-bar").append(soundBtn, checkLabel);
const paintSound = () => { soundBtn.textContent = audio ? "🔔 الصوت مفعل" : wantSound ? "🔈 المس الصفحة لتشغيل الصوت" : "🔇 تفعيل الصوت"; };

function beep() {
  if (!audio) return;
  audio.resume();
  [0, 0.3, 0.6].forEach((delay) => {
    const tone = audio.createOscillator();
    const gain = audio.createGain();
    tone.frequency.value = 880 + delay * 600;
    gain.gain.value = 0.3;
    tone.connect(gain).connect(audio.destination);
    tone.start(audio.currentTime + delay);
    tone.stop(audio.currentTime + delay + 0.2);
  });
}
function armSound() {
  if (!audio) audio = new (window.AudioContext || window.webkitAudioContext)();
  audio.resume();
  paintSound();
}
soundBtn.onclick = (event) => {
  event.stopPropagation();
  if (audio) { audio.close(); audio = null; wantSound = false; }
  else {
    wantSound = true;
    armSound();
    beep();
    try { window.Notification?.requestPermission(); } catch {}
  }
  try { localStorage.setItem("turkiSound", wantSound ? "1" : "0"); } catch {}
  paintSound();
};
document.addEventListener("click", () => { if (wantSound && !audio) armSound(); });
paintSound();

function alertNew() {
  if (!payloadData) return;
  const now = Object.entries(payloadData.markets).flatMap(([market, m]) => m.items.flatMap((i) => {
    const found = [];
    if (i.scalp_tag === "انفجار سيولة") found.push(`${market} ${i.symbol} سيولة`);
    if ((i.strategies || []).some((s) => s.active)) found.push(`${market} ${i.symbol} إشارة`);
    return found;
  }));
  const fresh = seenAlerts ? now.filter((key) => !seenAlerts.has(key)) : [];
  seenAlerts = new Set([...(seenAlerts || []), ...now]);
  if (!fresh.length) return;
  const text = `${fresh.length} تنبيه جديد: ${fresh.slice(0, 4).join("، ")}`;
  beep();
  showToast(text);
  try { if (window.Notification?.permission === "granted") new Notification("رادار TURKI", { body: text }); } catch {}
}

async function poll() {
  try {
    const res = await fetch("./signals.json", { method: "HEAD", cache: "no-store" });
    if (!res.ok) throw new Error();
    const tag = res.headers.get("etag") || res.headers.get("last-modified") || "";
    if (dataTag && tag !== dataTag) await loadSignals(false);
    dataTag = tag;
    alertNew();
    checkLabel.textContent = "آخر فحص " + new Date().toLocaleTimeString("ar-SA");
  } catch {
    checkLabel.textContent = "تعذر الاتصال، أحاول بعد دقيقة";
  }
}
setTimeout(poll, 5000);
setInterval(poll, 60000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });

// حكم الاختبار: معتمدة أو مرفوضة
const verdictPanel = document.createElement("div");
verdictPanel.className = "filters-panel";
document.querySelector(".workspace-grid").before(verdictPanel);
const beforeVerdict = getFilteredItems;
getFilteredItems = () => {
  const list = Object.values(payloadData?.markets?.[state.market]?.verdict || {});
  verdictPanel.textContent = !list.length ? "شغّل الفاحص ليظهر حكم الاستراتيجيات" :
    list.map((v) => `${v.ok ? "✅" : "⛔"} ${v.name}: قديم ${v.old}R / حديث ${v.new}R`).join("  |  ") +
    (list.some((v) => v.ok) ? "" : "  —  لا توجد استراتيجية معتمدة، لا تدخل بناءً على الإشارات");
  return beforeVerdict();
};
if (payloadData) renderAll();
// قناص TURKI
let sniperOn = false;
const beforeSniper = getFilteredItems;
getFilteredItems = () => beforeSniper().filter((i) => {
  if (!sniperOn) return true;
  const d = i.mode_eval?.daily;
  return !!d && i.price >= 5 && i.price > i.ma50 && i.ma50 > i.ma200
    && i.rs_rank >= 80 && d.cons_range_pct <= 8
    && i.price >= d.cons_high * 0.99 && (i.volume_info?.rvol ?? 0) >= 1.3;
});
const sniperBtn = document.createElement("button");
sniperBtn.className = "chip-btn scalp-chip";
sniperBtn.textContent = "🎯 قناص TURKI";
sniperBtn.onclick = () => { sniperOn = !sniperOn; sniperBtn.classList.toggle("on", sniperOn); renderAll(); };
document.querySelector(".cond-toggles").prepend(sniperBtn);
// الفرز والفلترة حسب الحالة
const STATUS_LIST = [
  ["full", "تطابق كامل", (i) => i.full_match],
  ["BREAKOUT", "اختراق مؤكد", (i) => getModeEval(i).stage === "BREAKOUT"],
  ["CONSOLIDATING", "دمج وتجفيف حجم", (i) => getModeEval(i).stage === "CONSOLIDATING"],
  ["IMPULSE", "زخم أولي", (i) => getModeEval(i).stage === "IMPULSE"],
  ["liq", "انفجار سيولة", (i) => i.scalp_tag === "انفجار سيولة"],
  ["scalp", "زخم سكالب", (i) => i.scalp_tag === "زخم سكالب"],
  ["partial", "جزئي", (i) => !i.full_match]
];
const statusRank = (i) => STATUS_LIST.findIndex((s) => s[2](i));
let pickedStatus = "";

const statusSelect = document.createElement("select");
statusSelect.add(new Option("كل الحالات", ""));
STATUS_LIST.forEach(([value, text]) => statusSelect.add(new Option("الحالة: " + text, value)));
statusSelect.onchange = () => { pickedStatus = statusSelect.value; renderAll(); };
document.querySelector(".filters-panel .controls-bar").append(statusSelect);
document.getElementById("sortSelect").add(new Option("ترتيب: حسب الحالة", "status"));
if (state.sortBy === "status") document.getElementById("sortSelect").value = "status";

const beforeStatus = getFilteredItems;
getFilteredItems = () => {
  const rule = STATUS_LIST.find((s) => s[0] === pickedStatus);
  const items = beforeStatus().filter((i) => !rule || rule[2](i));
  if (state.sortBy === "status") items.sort((a, b) => statusRank(a) - statusRank(b) || b.momentum_score - a.momentum_score);
  return items;
};

// إظهار عمود الحالة على الكمبيوتر والجوال
const statusStyle = document.createElement("style");
statusStyle.textContent = `
.table-wrap th:nth-child(12),.table-wrap td:nth-child(12){display:table-cell!important}
@media (max-width:760px){.table-wrap td:nth-child(12){display:block!important}}
`;
document.head.append(statusStyle);
renderAll();

// أسعار أمريكية لحظية (Finnhub) لأول 50 سهم ظاهر
let liveSocket = null;
let liveKey = "";
try { liveKey = localStorage.getItem("finnhubKey") || ""; } catch {}
const subscribed = new Set();
const latest = new Map();

const liveBtn = document.createElement("button");
document.querySelector(".topbar .controls-bar").append(liveBtn);
const liveText = (text) => { liveBtn.textContent = text; };
liveText(liveKey ? "⏳ جاري الاتصال" : "⚡ أسعار لحظية");
liveBtn.onclick = () => {
  const input = document.createElement("input");
  input.type = "text";
  input.placeholder = "الصق مفتاح Finnhub ثم Enter";
  input.onchange = () => {
    liveKey = input.value.trim();
    try { localStorage.setItem("finnhubKey", liveKey); } catch {}
    input.remove();
    liveSocket?.close();
    connectLive();
  };
  liveBtn.after(input);
  input.focus();
};

function syncSymbols() {
  if (liveSocket?.readyState !== 1) return;
  const watched = Object.keys(priceAlerts).filter((k) => k.startsWith("US|")).map((k) => k.slice(3));
  const visible = state.market === "US" ? [...document.querySelectorAll("#signalsBody .sym-btn")].map((b) => b.textContent) : [];
  const wanted = new Set([...new Set([...watched, ...visible])].slice(0, 50));
  const send = (type, symbol) => liveSocket.send(JSON.stringify({ type, symbol }));
  subscribed.forEach((s) => { if (!wanted.has(s)) { send("unsubscribe", s); subscribed.delete(s); } });
  wanted.forEach((s) => { if (!subscribed.has(s)) { send("subscribe", s); subscribed.add(s); } });
}

function connectLive() {
  if (!liveKey || liveSocket?.readyState <= 1) return;
  const socket = (liveSocket = new WebSocket("wss://ws.finnhub.io?token=" + encodeURIComponent(liveKey)));
  socket.onopen = () => { subscribed.clear(); liveText("🟢 لحظي متصل"); syncSymbols(); };
  socket.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "trade") message.data.forEach((t) => latest.set(t.s, t.p));
  };
  socket.onclose = () => { if (socket === liveSocket) liveText("🔴 انقطع (تأكد من المفتاح)"); };
}

function paintPrices() {
  if (state.market !== "US") return;
  const today = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });
  document.querySelectorAll("#signalsBody tr").forEach((row) => {
    const symbol = row.querySelector(".sym-btn")?.textContent;
    const price = latest.get(symbol);
    const item = price && findStockInPayload("US", symbol);
    if (!item) return;
    item.ref ??= item.candles?.at(-1)?.time < today ? item.price : item.prev_close;
    item.price = Number(price.toFixed(price < 1 ? 4 : 2));
    item.change_pct = Number(((price / item.ref - 1) * 100).toFixed(2));
    row.querySelector(".price-btn").textContent = item.price;
    const change = row.children[2];
    change.textContent = (item.change_pct >= 0 ? "+" : "") + item.change_pct + "%";
    change.className = item.change_pct >= 0 ? "pos" : "neg";
  });
}
connectLive();
setInterval(() => { syncSymbols(); paintPrices(); }, 1000);
setInterval(connectLive, 15000);

// تنبيه عند سعر تحدده
let priceAlerts = {};
try { priceAlerts = JSON.parse(localStorage.getItem("turkiPriceAlerts")) || {}; } catch {}
const saveAlerts = () => { try { localStorage.setItem("turkiPriceAlerts", JSON.stringify(priceAlerts)); } catch {} };
const alertRow = document.createElement("div");
alertRow.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:8px";
const alertInput = document.createElement("input");
alertInput.type = "text";
alertInput.inputMode = "decimal";
alertInput.placeholder = "نبهني عند سعر، ثم Enter";
const alertList = document.createElement("span");
alertRow.append(alertInput, alertList);
document.querySelector(".docked-chart-head").append(alertRow);
alertInput.onchange = () => {
  const pin = state.pinnedChart;
  const item = pin && findStockInPayload(pin.market, pin.symbol);
  const target = Number(alertInput.value.trim());
  if (!item || !(target > 0)) return showToast("اختر سهماً واكتب السعر بأرقام إنجليزية");
  priceAlerts[`${pin.market}|${pin.symbol}`] = { target, above: target > item.price };
  alertInput.value = "";
  saveAlerts();
};
setInterval(() => {
  Object.entries(priceAlerts).forEach(([key, a]) => {
    const [market, symbol] = key.split("|");
    const price = (market === "US" && latest.get(symbol)) || findStockInPayload(market, symbol)?.price;
    if (!price || (a.above ? price < a.target : price > a.target)) return;
    delete priceAlerts[key];
    saveAlerts();
    beep();
    showToast(`🎯 ${symbol} وصل ${a.target}`);
    try { if (window.Notification?.permission === "granted") new Notification("رادار TURKI", { body: `${symbol} وصل ${a.target}` }); } catch {}
  });
  const text = Object.entries(priceAlerts).map(([k, a]) => `${k.split("|")[1]} ${a.above ? "↑" : "↓"} ${a.target}`).join("، ");
  alertList.textContent = text;
  alertList.onclick = () => { priceAlerts = {}; saveAlerts(); };
  alertList.title = "اضغط لمسح كل التنبيهات";
}, 2000);

// ===== تصغير الشاشة حتى 40%، لقطة شاشة تعمل، ومضاربة متعددة الفريمات =====
let zoomLevel = 1;
try { zoomLevel = Number(localStorage.getItem("turkiZoom")) || 1; } catch {}
function applyZoom(level) {
  zoomLevel = Math.min(1.5, Math.max(0.4, Number(level.toFixed(2))));
  document.body.style.zoom = zoomLevel;
  try { localStorage.setItem("turkiZoom", zoomLevel); } catch {}
  showToast("حجم الشاشة: " + Math.round(zoomLevel * 100) + "%");
  setTimeout(() => window.dispatchEvent(new Event("resize")), 100);
}
adjustFont = (delta) => applyZoom(zoomLevel + (delta > 0 ? 0.1 : -0.1));
resetFont = () => applyZoom(1);
document.body.style.zoom = zoomLevel;

function loadScript(src) {
  return new Promise((ok, fail) => {
    const tag = document.createElement("script");
    tag.src = src;
    tag.onload = ok;
    tag.onerror = fail;
    document.head.append(tag);
  });
}
takeSnapshot = async () => {
  const box = document.getElementById("dockedChartContainer");
  if (box.querySelector("iframe")) showToast("شارت TradingView ما يظهر في اللقطة، بدّل إلى شارت الرادار");
  const before = document.body.style.zoom;
  const hidden = [...document.querySelectorAll("#signalsBody tr")].slice(25);  // أول 25 سهم فقط في اللقطة
  hidden.forEach((row) => { row.style.display = "none"; });
  try {
    if (!window.html2canvas) await loadScript("https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js");
    document.body.style.zoom = 1;
    const canvas = await html2canvas(document.getElementById("captureTarget"), {
      backgroundColor: "#090d16", scale: 1, useCORS: true, ignoreElements: (el) => el.tagName === "IFRAME"
    });
    canvas.toBlob((blob) => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `TURKI-${state.market}-${Date.now()}.png`;
      link.click();
      showToast("تم حفظ اللقطة");
    });
  } catch {
    showToast("تعذر التقاط الصورة");
  } finally {
    hidden.forEach((row) => { row.style.display = ""; });
    document.body.style.zoom = before;
  }
};

// فريمات المضاربة
const FRAME_NAMES = [["5", "5د"], ["15", "15د"], ["30", "30د"], ["60", "ساعة"], ["D", "يوم"]];
let pickedFrames = ["15", "60"];
try { pickedFrames = JSON.parse(localStorage.getItem("turkiFrames")) || pickedFrames; } catch {}
let framesOnly = false;
const frameBar = document.createElement("div");
frameBar.className = "filters-panel";
frameBar.style.gap = "6px";
document.querySelector(".workspace-grid").before(frameBar);
function paintFrameBar() {
  frameBar.innerHTML = "<b>⏱ مضاربة متعددة الفريمات:</b>";
  FRAME_NAMES.forEach(([key, text]) => {
    const b = document.createElement("button");
    b.className = "chip-btn" + (pickedFrames.includes(key) ? " on" : "");
    b.textContent = text;
    b.onclick = () => {
      pickedFrames = pickedFrames.includes(key) ? pickedFrames.filter((k) => k !== key) : [...pickedFrames, key];
      try { localStorage.setItem("turkiFrames", JSON.stringify(pickedFrames)); } catch {}
      paintFrameBar();
      renderAll();
    };
    frameBar.append(b);
  });
  const only = document.createElement("button");
  only.className = "chip-btn scalp-chip" + (framesOnly ? " on" : "");
  only.textContent = "أسهم متوافقة على كل الفريمات المختارة";
  only.onclick = () => { framesOnly = !framesOnly; paintFrameBar(); renderAll(); };
  const hint = document.createElement("span");
  hint.style.cssText = "color:var(--muted);font-size:11px";
  hint.textContent = "✓ = اتجاه صاعد (EMA9>EMA21) + RSI>50 + فوق VWAP. غير مختبرة تاريخياً، للفرز فقط.";
  frameBar.append(only, hint);
}
paintFrameBar();
const frameScore = (i) => pickedFrames.filter((k) => i.mtf?.[k]?.ok).length;
const aligned = (i) => pickedFrames.length > 0 && frameScore(i) === pickedFrames.length;
const beforeFrames = getFilteredItems;
getFilteredItems = () => {
  const items = beforeFrames().filter((i) => !framesOnly || aligned(i));
  if (state.sortBy === "frames") items.sort((a, b) => frameScore(b) - frameScore(a) || (b.volume_info?.rvol ?? 0) - (a.volume_info?.rvol ?? 0));
  return items;
};
document.getElementById("sortSelect").add(new Option("ترتيب: توافق الفريمات", "frames"));
const drawFrames = renderTable;
renderTable = (items) => {
  drawFrames(items);
  document.querySelectorAll("#signalsBody .sym-btn").forEach((b) => {
    const item = findStockInPayload(state.market, b.textContent);
    if (!item?.mtf) return;
    const tag = document.createElement("span");
    tag.className = "company";
    tag.style.color = "#94a3b8";
    tag.textContent = FRAME_NAMES.filter(([k]) => pickedFrames.includes(k))
      .map(([k, t]) => `${t}${item.mtf[k] ? (item.mtf[k].ok ? "✓" : "✗") : "؟"}`).join(" ");
    if (aligned(item)) tag.style.color = "#4ade80";
    b.parentElement.append(tag);
  });
};
const baseAlert = alertNew;
let framesSeen = null;
alertNew = () => {
  baseAlert();
  if (!payloadData) return;
  const now = Object.entries(payloadData.markets).flatMap(([m, info]) => info.items.filter(aligned).map((i) => `${m}:${i.symbol}`));
  const fresh = framesSeen ? now.filter((k) => !framesSeen.has(k)) : [];
  framesSeen = new Set(now);
  if (fresh.length) {
    beep();
    showToast("توافق فريمات: " + fresh.slice(0, 4).map((k) => k.split(":")[1]).join("، "));
  }
};
renderAll();

// ترتيب الأشرطة: شريط الفريمات أولاً وبشكل واضح، وبقية الأشرطة مصغرة
const firstPanel = document.querySelector(".filters-panel");
firstPanel.after(frameBar);
frameBar.style.cssText += ";border:2px solid var(--accent);font-size:14px;padding:10px 14px";
document.querySelectorAll(".workspace-grid ~ *, .filters-panel").forEach(() => {});
[...document.querySelectorAll(".filters-panel")].filter((p) => p !== firstPanel && p !== frameBar)
  .forEach((p) => { p.style.fontSize = "11px"; p.style.padding = "4px 10px"; p.style.opacity = "0.85"; });

// ===== جدول الأسهم الجديدة =====
let newLog = [];
let newSeen = null;
try { newLog = JSON.parse(localStorage.getItem("turkiNewLog")) || []; } catch {}
try { const raw = localStorage.getItem("turkiNewSeen"); newSeen = raw ? new Set(JSON.parse(raw)) : null; } catch {}
const newBox = document.createElement("div");
newBox.className = "filters-panel";
newBox.style.cssText += ";display:block;border:2px solid var(--green);max-height:230px;overflow:auto";
frameBar.after(newBox);

function paintNew() {
  newBox.innerHTML = `<b>🆕 أسهم جديدة (${newLog.length})</b> <button id="clearNew" style="float:left">مسح الجدول</button>`;
  if (!newLog.length) {
    newBox.insertAdjacentHTML("beforeend", `<div style="color:var(--muted);margin-top:6px">لا توجد أسهم جديدة بعد. أي سهم يظهر عليه انفجار سيولة أو إشارة أو توافق فريمات يُضاف هنا.</div>`);
  } else {
    const rows = newLog.map((n, i) => {
      const item = findStockInPayload(n.market, n.symbol);
      return `<tr><td>${n.time}</td><td>${n.market}</td>
        <td><button class="sym-btn" data-i="${i}">${n.symbol}</button><span class="company">${item?.name || ""}</span></td>
        <td>${item ? item.price : n.price}</td><td>${n.reason}</td></tr>`;
    }).join("");
    newBox.insertAdjacentHTML("beforeend", `<table style="min-width:0;margin-top:6px"><thead><tr><th>الوقت</th><th>السوق</th><th>السهم</th><th>السعر</th><th>السبب</th></tr></thead><tbody>${rows}</tbody></table>`);
  }
  newBox.querySelector("#clearNew").onclick = () => { newLog = []; saveNew(); paintNew(); };
  newBox.querySelectorAll(".sym-btn").forEach((b) => {
    b.onclick = () => {
      const n = newLog[Number(b.dataset.i)];
      if (state.market !== n.market) setMarket(n.market);
      selectPriceChart(n.market, n.symbol);
    };
  });
}
function saveNew() {
  try {
    localStorage.setItem("turkiNewLog", JSON.stringify(newLog.slice(0, 60)));
    localStorage.setItem("turkiNewSeen", JSON.stringify([...(newSeen || [])]));
  } catch {}
}
function recordNew() {
  if (!payloadData) return;
  const found = [];
  Object.entries(payloadData.markets).forEach(([market, info]) => info.items.forEach((i) => {
    const add = (reason) => found.push({ key: `${market}:${i.symbol}:${reason}`, market, symbol: i.symbol, price: i.price, reason });
    if (i.scalp_tag === "انفجار سيولة") add("انفجار سيولة");
    (i.strategies || []).filter((s) => s.active).forEach((s) => add("إشارة: " + s.name));
    if (getModeEval(i).stage === "BREAKOUT") add("اختراق مؤكد");
  }));
  const fresh = newSeen ? found.filter((f) => !newSeen.has(f.key)) : [];
  newSeen = new Set(found.map((f) => f.key));
  if (fresh.length) {
    const time = new Date().toLocaleTimeString("ar-SA", { hour: "2-digit", minute: "2-digit" });
    newLog = [...fresh.map((f) => ({ time, market: f.market, symbol: f.symbol, price: f.price, reason: f.reason })), ...newLog].slice(0, 60);
  }
  saveNew();
  paintNew();
}
const alertBeforeNew = alertNew;
alertNew = () => { alertBeforeNew(); recordNew(); };
paintNew();

// ===== المختبر الكمي =====
const quantPanel = document.createElement("div");
quantPanel.className = "filters-panel";
quantPanel.style.cssText += ";display:block;border:2px solid var(--purple)";
document.querySelector(".workspace-grid").before(quantPanel);
let quantTop = false;
const quantInfo = () => payloadData?.markets?.[state.market]?.quant;

function paintQuant() {
  const q = quantInfo();
  if (!q) { quantPanel.innerHTML = "<b>🧮 المختبر الكمي</b>: شغّل الفاحص ليظهر."; return; }
  const rows = q.factors.map((f) => `<span style="margin-inline-end:12px">${f.ok ? "✅" : "⛔"} ${f.name} (IC ${f.ic}، t ${f.t})</span>`).join("");
  const real = q.chosen?.length && q.top_n && q.top_t >= 2 && q.top_excess > 0;
  const verdict = real
    ? `<div>معتمد: <b>${q.chosen.join("، ")}</b> — أفضل 10% بعد التكلفة: ${q.top_excess}% أسبوعياً (t ${q.top_t}، ${q.top_n} أسبوع)</div>`
    : q.chosen?.length
      ? `<div>⚠️ عوامل ثابتة إحصائياً، لكن الفرق بعد التكلفة ليس ثابتاً (${q.top_excess ?? "—"}% وt ${q.top_t ?? "—"}). لا تعتمد عليها للشراء.</div>`
      : `<div>لا يوجد عامل ثبت في السوق (t ≥ 2 وبنفس الاتجاه في نصفي الفترة) — الدرجة الكمية غير مفعلة.</div>`;
  quantPanel.innerHTML = `<b>🧮 المختبر الكمي</b> <span style="color:var(--muted)">${q.n} سهم × ${q.days} يوم</span>
    <button id="quantBtn" class="chip-btn scalp-chip${quantTop ? " on" : ""}" style="margin-inline-start:8px">أعلى 10% كمياً</button>
    <div style="font-size:12px;margin-top:4px">${rows}</div>${verdict}`;
  quantPanel.querySelector("#quantBtn").onclick = () => { quantTop = !quantTop; paintQuant(); renderAll(); };
}
const beforeQuant = getFilteredItems;
getFilteredItems = () => {
  paintQuant();
  const items = beforeQuant().filter((i) => !quantTop || (i.quant ?? 0) >= 90);
  if (state.sortBy === "quant") items.sort((a, b) => (b.quant ?? -1) - (a.quant ?? -1));
  return items;
};
document.getElementById("sortSelect").add(new Option("ترتيب: الدرجة الكمية", "quant"));
const drawQuant = renderTable;
renderTable = (items) => {
  drawQuant(items);
  document.querySelectorAll("#signalsBody .sym-btn").forEach((b) => {
    const item = findStockInPayload(state.market, b.textContent);
    if (item?.quant == null) return;
    const tag = document.createElement("span");
    tag.className = "company";
    tag.style.color = item.quant >= 90 ? "#c084fc" : "#94a3b8";
    tag.textContent = "كمي " + item.quant;
    b.parentElement.append(tag);
  });
};
renderAll();

// ===== بحث عن سهم وتحليله =====
const lookupPanel = document.createElement("div");
lookupPanel.className = "filters-panel";
lookupPanel.style.cssText += ";display:none;border:2px solid var(--accent);display:none;flex-direction:column;align-items:stretch;gap:6px";
document.querySelector(".workspace-grid").before(lookupPanel);

function findAnywhere(query) {
  const q = query.trim().toUpperCase();
  if (!q || !payloadData) return null;
  for (const [market, info] of Object.entries(payloadData.markets)) {
    const hit = info.items.find((i) => i.symbol.toUpperCase() === q || i.symbol.toUpperCase() === q + ".SR" || (i.name || "").toUpperCase().includes(q));
    if (hit) return { market, item: hit };
  }
  return null;
}
function tvLink(query, market) {
  const q = query.trim().toUpperCase().replace(".SR", "");
  return market === "SA" ? `https://www.tradingview.com/chart/?symbol=TADAWUL:${q}` : `https://www.tradingview.com/chart/?symbol=${q}`;
}
function analysisText(item, market) {
  const v = item.volume_info || {};
  const lines = [];
  const trend = item.price > item.ma50 && item.ma50 > item.ma200 ? "اتجاه صاعد (فوق 50 و200)" :
    item.price > item.ma50 ? "فوق 50 يوم لكن 50 تحت 200" : "تحت متوسط 50 يوم";
  lines.push(`الاتجاه: ${trend}`);
  lines.push(`RSI ${item.rsi14} — ${item.rsi14 > 70 ? "تشبع شرائي" : item.rsi14 < 30 ? "تشبع بيعي" : item.rsi14 > 50 ? "زخم إيجابي" : "زخم ضعيف"}`);
  lines.push(`قوة نسبية ${item.rs_rank ?? "—"}/100، حجم ${v.rvol ?? 1}x، مرحلة النمط: ${item.setup_stage_ar || "محايد"}`);
  if (item.mtf) {
    const frames = Object.entries(item.mtf).map(([k, f]) => `${k}${f.ok ? "✓" : "✗"}`).join(" ");
    lines.push(`الفريمات: ${frames}`);
  }
  const active = (item.strategies || []).filter((s) => s.active);
  lines.push(active.length ? `إشارات نشطة: ${active.map((s) => s.name).join("، ")}` : "لا توجد إشارة استراتيجية الآن");
  const ok = (item.strategies || []).filter((s) => s.best);
  lines.push(ok.length ? "✅ إشارة معتمدة في الاختبار" : "⛔ لا توجد استراتيجية معتمدة على هذا السهم");
  return lines;
}
function showLookup(query) {
  const found = findAnywhere(query);
  lookupPanel.style.display = "flex";
  if (found) {
    const { market, item } = found;
    if (state.market !== market) setMarket(market);
    selectPriceChart(market, item.symbol);
    lookupPanel.innerHTML = `<b>🔎 ${item.symbol} — ${item.name || ""}</b>
      <div>السعر ${item.price} (${item.change_pct >= 0 ? "+" : ""}${item.change_pct}%)</div>
      ${analysisText(item, market).map((l) => `<div>• ${l}</div>`).join("")}
      <div style="font-size:12px;color:var(--muted)">هذا التحليل من آخر فحص للرادار، والنتائج تقريبية وليست توصية.</div>`;
  } else {
    const q = query.trim().toUpperCase();
    const sa = /^\d{4}$/.test(q);
    lookupPanel.innerHTML = `<b>🔎 ${q}</b> — غير موجود في الرادار حالياً.
      <div>للتحليل السريع افتح الشارت:</div>
      <a href="${tvLink(q, sa ? "SA" : "US")}" target="_blank" style="color:var(--accent)">فتح ${q} في TradingView ↗</a>
      <div style="font-size:12px;color:var(--muted)">لتحليله بالرادار: أضفه لملف <b>watchlist.txt</b> في المستودع (رمز في كل سطر، والسعودي رقمه فقط)، ثم شغّل الفاحص وانتظر تشغيله، وبعدها ابحث عنه هنا.</div>`;
  }
}
document.getElementById("searchInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && e.target.value.trim()) showLookup(e.target.value);
});

// ===== أسماء الأسهم السعودية بالعربي (قائمة جزئية، توسّع بإضافة أسطر) =====
const SA_NAMES = {
  "2222": "أرامكو السعودية", "1120": "مصرف الراجحي", "2010": "سابك", "1180": "البنك الأهلي",
  "7010": "اس تي سي", "1211": "معادن", "2380": "بترو رابغ", "2310": "سبكيم العالمية",
  "4190": "جرير", "2280": "المراعي", "2350": "كيان السعودية", "4003": "إكسترا",
  "1010": "بنك الرياض", "1150": "مصرف الإنماء", "1140": "بنك البلاد", "2050": "صافولا",
  "2082": "أكوا باور", "4200": "الدريس", "4030": "البحري", "1080": "البنك العربي الوطني",
  "1060": "بنك الأول", "1020": "بنك الجزيرة", "1030": "بنك الاستثمار", "4001": "أسواق العثيم",
  "4002": "المواساة", "4004": "دله الصحية", "4161": "بن داود", "3020": "أسمنت اليمامة",
  "3030": "أسمنت السعودية", "3040": "أسمنت القصيم", "3060": "أسمنت ينبع", "6010": "نادك",
  "6040": "تبوك الزراعية", "8010": "التعاونية", "8210": "بوبا العربية", "8230": "تكافل الراجحي",
  "2001": "كيمانول", "2030": "المصافي", "2020": "سافكو", "2080": "غازكو", "2290": "ينساب",
  "1111": "مجموعة تداول", "2060": "التصنيع",
};
function stockLabel(item, market) {
  const code = String(item.symbol || "").replace(".SR", "");
  if (market === "SA" || String(item.symbol || "").endsWith(".SR")) {
    const ar = SA_NAMES[code];
    return ar ? `${ar} (${code})` : `${item.name || code} (${code})`;
  }
  return `${item.name || item.symbol} (${item.symbol})`;
}

// ===== الوضع المبسط: ادخل واطلع =====
(function simpleView() {
  document.body.classList.add("simple");
  const style = document.createElement("style");
  style.textContent = `
    .simple .summary-grid, .simple .notes-box, .simple .workspace-grid,
    .simple .filters-panel:not(#lookupPanel) { display: none !important; }
    #sPanel .card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-bottom: 12px; }
    #sPanel h3 { margin-bottom: 8px; color: var(--accent); font-size: 1rem; }
    #sPanel table { min-width: 0; width: 100%; }
    #sPanel th, #sPanel td { white-space: normal; }
    #sPanel input { min-width: 0; flex: 1 1 120px; }
    #sPanel .row { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
    #sPanel .note { color: var(--muted); font-size: 12px; margin-top: 6px; }
    #sPanel td button { font-size: inherit; }
  `;
  document.head.append(style);

  const el = (tag, props = {}, kids = []) => {
    const n = document.createElement(tag);
    Object.assign(n, props);
    kids.forEach((k) => n.append(k));
    return n;
  };
  const panel = el("div", { id: "sPanel" });
  panel.style.display = "none";
  panel.innerHTML = `
    <div class="card" id="sStatus" style="font-size:16px;font-weight:700;text-align:center"></div>
    <div class="card"><h3>🔎 ابحث عن سهم</h3>
      <div class="row"><input id="sSearchInput" type="text" placeholder="الرمز أو الاسم، ثم Enter"></div></div>
    <div class="card"><h3>💰 رأس المال</h3>
      <div class="row"><input id="sCapital" type="text" inputmode="decimal" placeholder="مثال 10000"></div>
      <div class="note">مخاطرة 1% من رأس المال لكل صفقة. تبقى محفوظة في متصفحك.</div></div>
    <div class="card" id="sTop"></div>
    <div class="card" id="sJournal"></div>
    <div id="sChart"></div>`;
  document.querySelector(".container").insertBefore(panel, document.querySelector(".workspace-grid"));
  document.getElementById("sChart").append(document.getElementById("dockedChartPanel"));

  const searchCard = document.getElementById("sSearchInput").closest(".card");
  searchCard.append(lookupPanel);
  document.getElementById("sSearchInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.value.trim()) showLookup(e.target.value);
  });
  const capInput = document.getElementById("sCapital");
  capInput.value = localStorage.getItem("turkiCapital") || "";
  capInput.oninput = () => {
    try { localStorage.setItem("turkiCapital", capInput.value.replace(/[^0-9.]/g, "")); } catch {}
    paintTop();
  };

  function atr14(candles) {
    if (!candles || candles.length < 16) return 0;
    let sum = 0;
    for (let i = candles.length - 14; i < candles.length; i++) {
      const prev = candles[i - 1].close;
      sum += Math.max(candles[i].high - candles[i].low, Math.abs(candles[i].high - prev), Math.abs(candles[i].low - prev));
    }
    return sum / 14;
  }
  function marketAllowed() {
    return !!payloadData?.markets?.[state.market]?.trend?.above_ma200;
  }

  function paintStatus() {
    const box = document.getElementById("sStatus");
    const trend = payloadData?.markets?.[state.market]?.trend;
    if (!payloadData) { box.textContent = "جاري تحميل البيانات..."; box.style.color = "var(--muted)"; return; }
    if (!trend) {
      box.textContent = "⚪ ما قدرنا نحدد حالة السوق الآن";
      box.style.color = "var(--muted)";
    } else if (trend.above_ma200) {
      box.textContent = "🟢 السوق فوق متوسط 200 يوم: ممكن تدرس الدخول بحذر";
      box.style.color = "#4ade80";
    } else {
      box.textContent = "🔴 السوق تحت متوسط 200 يوم: لا تدخل صفقات جديدة";
      box.style.color = "#f87171";
    }
  }

  function paintTop() {
    const box = document.getElementById("sTop");
    const cap = Number(localStorage.getItem("turkiCapital")) || 0;
    const markets = [["US", "🇺🇸 الأمريكي"], ["SA", "🇸🇦 السعودي"]];
    const blocks = markets.map(([mk, label]) => {
      const m = payloadData?.markets?.[mk];
      const allowed = !!m?.trend?.above_ma200;
      const list = [...(m?.items || [])]
        .sort((a, b) => (b.rs_rank ?? 0) - (a.rs_rank ?? 0) || (b.quant ?? -1) - (a.quant ?? -1))
        .slice(0, 10);
      const rows = list.map((i) => {
        const a = atr14(i.candles);
        const stop = a > 0 ? Math.max(0.0001, i.price - 2 * a) : null;
        const risk = stop ? i.price - stop : 0;
        const qty = cap && risk > 0 ? Math.floor(Math.min((cap * 0.01) / risk, cap / i.price)) : "—";
        return el("tr", {}, [
          el("td", {}, [el("button", {
            className: "sym-btn", textContent: i.symbol,
            onclick: () => {
              if (state.market !== mk) setMarket(mk);
              selectPriceChart(mk, i.symbol);
              document.getElementById("sChart").scrollIntoView({ behavior: "smooth" });
            },
          }), el("span", { className: "company", textContent: " " + stockLabel(i, mk) })]),
          el("td", { textContent: i.price }),
          el("td", { textContent: i.rs_rank ?? "—" }),
          el("td", { textContent: stop ? `${stop.toFixed(2)} (${((risk / i.price) * 100).toFixed(1)}%${risk / i.price > 0.08 ? " ⚠️" : ""})` : "—" }),
          el("td", { textContent: qty }),
        ]);
      });
      const table = el("table", {}, [
        el("thead", {}, [el("tr", {}, ["الرمز", "السعر", "الزخم (RS)", "الوقف والمسافة", "الكمية (1%)"].map((t) => el("th", { textContent: t })))]),
        el("tbody", {}, rows),
      ]);
      return [
        el("h3", { textContent: `📋 ${label}: أعلى 10 بالزخم` }),
        el("div", { className: "note", textContent: allowed
          ? "ترتيب بالزخم وليس توصية. ادخل بالوقف المحدد فقط."
          : "السوق تحت متوسط 200 يوم: هذي للمراقبة فقط." }),
        table,
      ];
    });
    box.replaceChildren(...blocks.flat());
  }

  let journal = [];
  try { journal = JSON.parse(localStorage.getItem("turkiJournal")) || []; } catch {}
  const saveJournal = () => { try { localStorage.setItem("turkiJournal", JSON.stringify(journal)); } catch {} };

  function paintJournal() {
    const box = document.getElementById("sJournal");
    const sym = el("input", { type: "text", placeholder: "الرمز" });
    const entry = el("input", { type: "text", inputMode: "decimal", placeholder: "سعر الدخول" });
    const stop = el("input", { type: "text", inputMode: "decimal", placeholder: "الوقف" });
    const exit = el("input", { type: "text", inputMode: "decimal", placeholder: "الخروج (اختياري)" });
    const add = el("button", { textContent: "سجّل الصفقة" });
    add.onclick = () => {
      const e = Number(entry.value), s = Number(stop.value), x = exit.value.trim() ? Number(exit.value) : null;
      if (!sym.value.trim() || !(e > 0) || !(s > 0) || s >= e || (x !== null && !(x > 0))) {
        return showToast("تأكد: سعر الدخول أكبر من الوقف، وكل الأرقام صحيحة");
      }
      journal.unshift({ date: new Date().toISOString().slice(0, 10), symbol: sym.value.trim().toUpperCase(), entry: e, stop: s, exit: x });
      saveJournal();
      paintJournal();
    };
    const closed = journal.filter((t) => t.exit);
    const rs = closed.map((t) => (t.exit - t.entry) / (t.entry - t.stop));
    const wins = rs.filter((r) => r > 0).length;
    const avg = rs.length ? rs.reduce((a, b) => a + b, 0) / rs.length : 0;
    const stats = el("div", {
      className: "note",
      textContent: `مغلقة: ${closed.length} | نجاح ${wins} من ${closed.length} | متوسط ${avg.toFixed(2)}R` +
        (closed.length < 30 ? " — أقل من 30 صفقة، ما تعطي حكماً بعد." : ""),
    });
    const rows = journal.map((t, idx) => {
      const r = t.exit ? ((t.exit - t.entry) / (t.entry - t.stop)).toFixed(2) + "R" : "مفتوحة";
      const closeIn = el("input", { type: "text", inputMode: "decimal", placeholder: "سعر الخروج" });
      const closeBtn = el("button", { textContent: "أغلق" });
      closeBtn.onclick = () => {
        const x = Number(closeIn.value);
        if (!(x > 0)) return showToast("اكتب سعر الخروج");
        journal[idx].exit = x;
        saveJournal();
        paintJournal();
      };
      const del = el("button", { textContent: "حذف", onclick: () => { journal.splice(idx, 1); saveJournal(); paintJournal(); } });
      return el("tr", {}, [
        el("td", { textContent: t.date }), el("td", { textContent: t.symbol }),
        el("td", { textContent: t.entry }), el("td", { textContent: t.stop }),
        el("td", {}, t.exit ? [el("span", { textContent: t.exit })] : [closeIn, closeBtn]),
        el("td", { textContent: r }), el("td", {}, [del]),
      ]);
    });
    const table = rows.length ? el("table", {}, [
      el("thead", {}, [el("tr", {}, ["التاريخ", "الرمز", "الدخول", "الوقف", "الخروج", "النتيجة", ""].map((t) => el("th", { textContent: t })))]),
      el("tbody", {}, rows),
    ]) : el("div", { className: "note", textContent: "لا توجد صفقات. سجّل كل صفقة ورقية قبل ما تدخل بفلوس." });
    box.replaceChildren(
      el("h3", { textContent: "📓 سجل صفقاتي" }),
      el("div", { className: "row" }, [sym, entry, stop, exit, add]),
      stats,
      table,
    );
  }

  function paintAll() { paintStatus(); paintTop(); paintJournal(); }
  const oldRender = renderAll;
  renderAll = () => { oldRender(); paintAll(); };
  panel.style.display = "block";
  paintAll();
})();


// ===== شارت TradingView: فريمات ومؤشرات =====
let tvInterval = "15";
let tvStudies = true;
function tvUrl(symbol) {
  const studies = tvStudies ? ["MASimple@tv-basicstudies", "RSI@tv-basicstudies", "MACD@tv-basicstudies"] : [];
  return "https://s.tradingview.com/widgetembed/?symbol=" + encodeURIComponent(symbol) +
    "&interval=" + tvInterval + "&theme=dark&locale=ar&timezone=Asia%2FRiyadh&hidesidetoolbar=0&withdateranges=1" +
    "&allow_symbol_change=0&studies=" + encodeURIComponent(JSON.stringify(studies));
}
const drawTVBase = renderPinnedChart;
renderPinnedChart = (...args) => {
  drawTVBase(...args);
  const pin = state.pinnedChart;
  if (!pin || pin.market !== "US" || !liveTV) return;
  const bar2 = document.createElement("span");
  bar2.style.cssText = "display:inline-flex;gap:4px;flex-wrap:wrap;margin-inline-start:8px";
  [["1", "1د"], ["5", "5د"], ["15", "15د"], ["60", "ساعة"], ["D", "يوم"], ["W", "أسبوع"]].forEach(([v, t]) => {
    const b = document.createElement("button");
    b.textContent = t;
    if (tvInterval === v) b.className = "active";
    b.onclick = () => { tvInterval = v; shownTV = ""; renderPinnedChart(); };
    bar2.append(b);
  });
  const st = document.createElement("button");
  st.textContent = tvStudies ? "المؤشرات: مفعلة" : "المؤشرات: مخفية";
  st.onclick = () => { tvStudies = !tvStudies; shownTV = ""; renderPinnedChart(); };
  bar2.append(st);
  bar.append(bar2);
};


// رابط ثابت لشارت الرادار المختار (بديل إذا ظهر الشارت فاضياً)
(function persistentLink() {
  const holder = document.getElementById("sChart");
  const link = document.createElement("a");
  link.target = "_blank";
  link.style.cssText = "display:block;margin:0 0 8px;color:var(--accent);font-weight:700";
  holder.prepend(link);
  const update = () => {
    const pin = state.pinnedChart;
    if (!pin) return;
    link.href = tvLink(pin.symbol, pin.market);
    link.textContent = `↗ فتح ${pin.symbol} في TradingView (إذا الشارت أدناه فاضي)`;
  };
  const drawLink = renderPinnedChart;
  renderPinnedChart = (...args) => { drawLink(...args); update(); };
  update();
})();

// ===== المتابعة على الورق (3 محافظ شهرياً، بدون فلوس حقيقية) =====
(function paperPanel() {
  const panel = document.getElementById("sPanel");
  if (!panel) return;
  const box = document.createElement("div");
  box.className = "card";
  box.id = "sPaper";
  panel.prepend(box);

  const make = (tag, text = "", cls = "") => {
    const n = document.createElement(tag);
    n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const names = { basket: "المحفظة المتساوية", momentum10: "الزخم (أفضل 10)", spy: "السوق (SPY)" };

  async function paint() {
    box.replaceChildren(make("h3", "📒 المتابعة على الورق (ليست توصية)"));
    try {
      const res = await fetch("./paper_state.json?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) throw new Error("no file");
      const state = await res.json();
      const hist = state.history || [];
      if (!hist.length) {
        box.append(make("div", "المتابعة ما بدأت بعد. شغّل Paper tracker من Actions.", "note"));
        return;
      }
      const first = hist[0];
      const last = hist[hist.length - 1];
      const summary = Object.keys(names).map((k) => {
        const change = ((last[k] / first[k] - 1) * 100).toFixed(2);
        return `${names[k]}: ${change >= 0 ? "+" : ""}${change}%`;
      });
      box.append(make("div", summary.join("  |  ")));
      box.append(make("div", `من ${first.date} إلى ${last.date} (${hist.length} تحديث)`, "note"));

      const table = document.createElement("table");
      const head = make("tr");
      ["التاريخ", "متساوية", "زخم", "سوق"].forEach((t) => head.append(make("th", t)));
      const thead = make("thead");
      thead.append(head);
      table.append(thead);
      const body = make("tbody");
      hist.slice(-12).forEach((r) => {
        const tr = make("tr");
        [r.date, r.basket, r.momentum10, r.spy].forEach((v) => tr.append(make("td", typeof v === "number" ? v.toFixed(0) : v)));
        body.append(tr);
      });
      table.append(body);
      box.append(table);

      const picks = last.momentum_picks || [];
      if (picks.length) {
        box.append(make("div", "أفضل 10 بالزخم حالياً (للمراقبة):", "note"));
        const row = make("div", "", "row");
        picks.forEach((sym) => {
          const b = document.createElement("button");
          b.className = "sym-btn";
          b.textContent = sym;
          b.onclick = () => {
            if (state.market !== "US") setMarket("US");
            selectPriceChart("US", sym);
            document.getElementById("sChart").scrollIntoView({ behavior: "smooth" });
          };
          row.append(b);
        });
        box.append(row);
      }
      box.append(make("div", "هذي متابعة وليست توصية. الأرقام تتأثر بتحيز البقاء، والقرار بعد سجل سنة أو أكثر.", "note"));
    } catch {
      box.append(make("div", "تعذر قراءة ملف المتابعة (paper_state.json).", "note"));
    }
  }
  paint();
  setInterval(paint, 3600000);
})();

// ===== إشارات الاستنفاد الصاعد (ترتيب وفلتر حسب الحالة) =====
(function exhaustionPanel() {
  const panel = document.getElementById("sPanel");
  if (!panel) return;
  const box = document.createElement("div");
  box.className = "card";
  box.id = "sExh";
  panel.prepend(box);

  const make = (tag, text = "", cls = "") => {
    const n = document.createElement(tag);
    n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const statusAr = { pending: "بانتظار الدخول", open: "مفتوحة", closed: "مغلقة", cancelled: "ملغاة", expired: "منتهية" };
  const rank = { pending: 0, open: 1, closed: 2, expired: 3, cancelled: 4 };
  let sortBy = localStorage.getItem("turkiExhSort") || "status";
  let filterBy = localStorage.getItem("turkiExhFilter") || "all";
  let lastData = null;

  function controls() {
    const bar = make("div", "", "row");
    bar.style.cssText = "margin:6px 0;display:flex;gap:6px;flex-wrap:wrap";
    const sort = document.createElement("select");
    [["status", "ترتيب: الحالة"], ["time", "ترتيب: الأحدث"], ["frame", "ترتيب: الفريم"], ["symbol", "ترتيب: السهم"]]
      .forEach(([v, t]) => sort.add(new Option(t, v)));
    sort.value = sortBy;
    sort.onchange = () => { sortBy = sort.value; localStorage.setItem("turkiExhSort", sortBy); render(); };
    const filter = document.createElement("select");
    [["all", "كل الحالات"], ["pending", "بانتظار الدخول"], ["open", "مفتوحة"], ["closed", "مغلقة"], ["expired", "منتهية"], ["cancelled", "ملغاة"]]
      .forEach(([v, t]) => filter.add(new Option(t, v)));
    filter.value = filterBy;
    filter.onchange = () => { filterBy = filter.value; localStorage.setItem("turkiExhFilter", filterBy); render(); };
    bar.append(sort, filter);
    return bar;
  }

  function render() {
    box.replaceChildren(make("h3", "⚡ إشارات الاستنفاد الصاعد (تطابق الشروط، ليست توصية)"));
    if (!lastData) return;
    const all = (lastData.signals || []).filter((s) => (state.market === "SA") === String(s.symbol).endsWith(".SR"));
    if (!all.length) {
      box.append(make("div", state.market === "SA" ? "لا توجد إشارات سعودية مسجلة بعد." : "لا توجد إشارات أمريكية مسجلة بعد.", "note"));
      return;
    }
    const active = all.filter((s) => s.status === "pending" || s.status === "open");
    box.append(make("div", `مفتوحة أو بانتظار الدخول: ${active.length} | إجمالي المسجل: ${all.length}`));
    box.append(controls());

    let sigs = all.filter((s) => filterBy === "all" || s.status === filterBy);
    const cmp = {
      status: (a, b) => (rank[a.status] ?? 9) - (rank[b.status] ?? 9) || (b.time > a.time ? 1 : -1),
      time: (a, b) => (b.time > a.time ? 1 : -1),
      frame: (a, b) => String(a.frame).localeCompare(String(b.frame)) || (b.time > a.time ? 1 : -1),
      symbol: (a, b) => String(a.symbol).localeCompare(String(b.symbol)),
    };
    sigs = sigs.sort(cmp[sortBy] || cmp.status);
    if (!sigs.length) {
      box.append(make("div", "لا توجد إشارات بهذه الحالة.", "note"));
      return;
    }

    const table = document.createElement("table");
    const head = make("tr");
    ["الفريم", "الوقت", "السهم", "الدخول", "الوقف", "الهدف", "الحالة", "النتيجة %"].forEach((t) => head.append(make("th", t)));
    const thead = make("thead");
    thead.append(head);
    table.append(thead);
    const body = make("tbody");
    sigs.slice(0, 60).forEach((s) => {
      const tr = make("tr");
      if (s.status === "pending" || s.status === "open") tr.style.background = "rgba(34,197,94,0.12)";
      const sym = make("button", s.symbol, "sym-btn");
      sym.onclick = () => {
        selectPriceChart(state.market, s.symbol);
        document.getElementById("sChart").scrollIntoView({ behavior: "smooth" });
      };
      const symCell = make("td");
      symCell.append(sym, make("span", " " + stockLabel({ symbol: s.symbol, name: "" }, state.market), "company"));
      tr.append(make("td", s.frame || ""), make("td", s.time || ""), symCell,
        make("td", s.entry ?? ""), make("td", s.stop ?? ""), make("td", s.target ?? ""),
        make("td", statusAr[s.status] || s.status || ""), make("td", s.result_pct ?? "—"));
      body.append(tr);
    });
    table.append(body);
    box.append(table);
    box.append(make("div", "الإشارة تعني أن الشروط انطبقت على الشمعة المكتملة، وليست أمر شراء. الدخول فقط إذا ارتفع السعر فوق نقطة الدخول، ولا تدخل بفلوس قبل ما يكتمل السجل (30 صفقة مغلقة لكل فريم). هذي متابعة وليست توصية.", "note"));
  }

  async function load() {
    try {
      const res = await fetch("./paper_signals.json?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) throw new Error("no file");
      lastData = await res.json();
    } catch {
      lastData = null;
      box.replaceChildren(make("h3", "⚡ إشارات الاستنفاد الصاعد"), make("div", "تعذر قراءة سجل الإشارات (paper_signals.json).", "note"));
      return;
    }
    render();
  }
  window.refreshExh = render;
  load();
  setInterval(load, 300000);
})();

// ===== تكبير وتصغير كل كرت في الصفحة المبسطة =====
(function cardZoom() {
  const panel = document.getElementById("sPanel");
  if (!panel) return;
  const saved = (() => { try { return JSON.parse(localStorage.getItem("turkiCardZoom")) || {}; } catch { return {}; } })();
  const cards = [...panel.querySelectorAll(":scope > .card")];
  cards.forEach((card, idx) => {
    const key = card.id || ("card" + idx);
    let z = Number(saved[key]) || 1;
    const bar = document.createElement("div");
    bar.style.cssText = "display:flex;gap:4px;align-items:center;justify-content:flex-end;margin:0 0 4px";
    const label = document.createElement("span");
    label.style.cssText = "font-size:11px;color:var(--muted)";
    const mk = (t, d) => {
      const b = document.createElement("button");
      b.textContent = t;
      b.onclick = () => {
        z = Math.min(1.6, Math.max(0.5, Number((z + d).toFixed(2))));
        card.style.zoom = z;
        label.textContent = Math.round(z * 100) + "%";
        saved[key] = z;
        try { localStorage.setItem("turkiCardZoom", JSON.stringify(saved)); } catch {}
      };
      return b;
    };
    bar.append(label, mk("−", -0.1), mk("+", 0.1));
    card.style.zoom = z;
    label.textContent = Math.round(z * 100) + "%";
    card.before(bar);
  });
})();


// ===== ربط اللوحات بالسوق المختار + الأسماء العربية في الجدول الرئيسي =====
(function marketLinks() {
  const oldSet = setMarket;
  setMarket = (m) => {
    oldSet(m);
    if (window.refreshExh) window.refreshExh();
  };
  const oldRender = renderAll;
  renderAll = () => {
    oldRender();
    document.querySelectorAll("#signalsBody tr").forEach((tr) => {
      const btn = tr.querySelector(".sym-btn");
      const comp = tr.querySelector(".company");
      if (!btn || !comp) return;
      const item = findStockInPayload(state.market, btn.textContent);
      if (item) comp.textContent = stockLabel(item, state.market);
    });
  };
  renderAll();
})();

// ===== تخطيط: الشارت على اليسار والإشارات والقوائم على اليمين (الشاشات الواسعة) =====
(function sideBySideLayout() {
  const css = document.createElement("style");
  css.textContent = `
    @media (min-width: 900px) {
      #sPanel { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 12px; align-items: start; }
      #sPanel > #sChart { grid-column: 1; grid-row: 1 / span 40; position: sticky; top: 12px; align-self: start; }
      #sPanel > *:not(#sChart) { grid-column: 2; min-width: 0; }
      #sPanel #dockedChartPanel { position: static; }
      #sPanel table { min-width: 0; }
    }
    @media (max-width: 899px) {
      #sPanel { display: block; }
      #sPanel > #sChart { display: block; }
    }
  `;
  document.head.append(css);
})();

// ===== تخطيط ثابت: الشارت يسار، والكروت في عمود يمين (من 900px) =====
(function layoutV2() {
  const panel = document.getElementById("sPanel");
  const chart = document.getElementById("sChart");
  if (!panel || !chart || document.getElementById("sCol")) return;
  const col = document.createElement("div");
  col.id = "sCol";
  [...panel.children].forEach((ch) => { if (ch !== chart) col.append(ch); });
  panel.append(col);
  const css = document.createElement("style");
  css.textContent = `
    #sPanel { display: flex; flex-direction: column; }
    #sCol { display: flex; flex-direction: column; min-width: 0; }
    @media (min-width: 900px) {
      #sPanel { flex-direction: row; align-items: flex-start; gap: 12px; }
      #sPanel > #sChart { order: -1; flex: 0 0 50%; max-width: 50%; min-width: 0; position: sticky; top: 12px; }
      #sPanel > #sCol { flex: 1 1 0; min-width: 0; }
      #sPanel #dockedChartPanel { position: static; }
    }
  `;
  document.head.append(css);
})();
