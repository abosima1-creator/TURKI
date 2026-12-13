// ترقية الواجهة: شارت أدق (حجم + قيم الشمعة + دخول/وقف/هدف) وفلتر الاستراتيجيات
let onlyActive = false;
const baseFilter = getFilteredItems;
getFilteredItems = () => baseFilter().filter((i) => !onlyActive || (i.strategies || []).some((s) => s.active));

const stratBtn = document.createElement("button");
stratBtn.className = "chip-btn setup-chip";
stratBtn.textContent = "إشارة استراتيجية الآن";
stratBtn.onclick = () => { onlyActive = !onlyActive; stratBtn.classList.toggle("on", onlyActive); renderAll(); };
document.querySelector(".cond-toggles").prepend(stratBtn);

renderPinnedChart = function () {
  const box = document.getElementById("dockedChartContainer");
  const title = document.getElementById("dockedChartTitle");
  const stats = document.getElementById("dockedChartStats");
  const pin = state.pinnedChart;
  const item = pin && findStockInPayload(pin.market, pin.symbol);
  if (dockedChartInstance) { dockedChartInstance.remove(); dockedChartInstance = null; }
  box.innerHTML = "";
  if (!item || !window.LightweightCharts) {
    title.textContent = "اضغط على سعر سهم لعرض الشارت";
    stats.textContent = "";
    return;
  }
  const rows = item.candles || [];
  const height = window.innerWidth < 700 ? 400 : 540;
  box.style.height = height + "px";
  box.style.direction = "ltr";
  const chart = dockedChartInstance = LightweightCharts.createChart(box, {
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
  const short = { breakout: "اختراق", pullback: "ارتداد", sweep: "سيولة" };
  candles.setMarkers(rows.filter((r) => r.st?.length).map((r) => ({
    time: r.time, position: "belowBar", shape: "arrowUp", color: "#facc15", text: short[r.st[0]]
  })));
  const live = (item.strategies || []).find((s) => s.active);
  if (live) {
    [["دخول", live.entry, "#38bdf8"], ["وقف", live.stop, "#ef4444"], ["هدف", live.target, "#22c55e"]]
      .forEach(([t, price, color]) => candles.createPriceLine({ price, color, title: t, lineStyle: 2 }));
  }
  const report = (item.strategies || []).map((s) =>
    `${s.active ? "✅" : "▫️"} ${s.name}: ${s.trades} صفقة، نجاح ${s.win}%، متوسط ${s.avg_r}R${s.trades < 10 ? " (عينة صغيرة)" : ""}`);
  const d = item.intraday;
  if (d) report.push(`15 دقيقة (${d.time}): VWAP ${d.vwap}، قمة الافتتاح ${d.or_high} ${d.active ? "✅ فوقهما" : ""}`);
  if (!item.strategies) report.push("شغّل الفاحص بعد الترقية لتظهر الاستراتيجيات");
  const head = `${item.symbol}: ${item.price} (${item.change_pct}%)`;
  const show = (r) => { title.textContent = r ? `${item.symbol} ${r.time}  O ${r.open}  H ${r.high}  L ${r.low}  C ${r.close}` : head; };
  show();
  chart.subscribeCrosshairMove((p) => show(rows.find((r) => r.time === p.time)));
  stats.style.whiteSpace = "pre-line";
  stats.textContent = report.join("\n");
  chart.timeScale().fitContent();
};
