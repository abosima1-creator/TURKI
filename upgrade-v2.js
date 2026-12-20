// ترقية الواجهة: شارت أدق، فلاتر، تنبيهات، ومتابعة الورق (مرتب ومنظّم)
(() => {
  "use strict";

  const STORAGE = {
    capital: "turkiCapital",
    favs: "turkiFavs",
    sound: "turkiSound",
    zoom: "turkiZoom",
    frames: "turkiFrames",
    newLog: "turkiNewLog",
    newSeen: "turkiNewSeen",
    alerts: "turkiPriceAlerts",
    finnhub: "finnhubKey",
    exhSort: "turkiExhSort",
    exhFilter: "turkiExhFilter",
    cardZoom: "turkiCardZoom",
    journal: "turkiJournal",
  };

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

  const FRAME_NAMES = [
    ["5", "5د"],
    ["15", "15د"],
    ["30", "30د"],
    ["60", "ساعة"],
    ["D", "يوم"],
  ];

  const STATUS_LIST = [
    ["full", "تطابق كامل", (i) => i.full_match],
    ["BREAKOUT", "اختراق مؤكد", (i) => getModeEval(i).stage === "BREAKOUT"],
    ["CONSOLIDATING", "دمج وتجفيف حجم", (i) => getModeEval(i).stage === "CONSOLIDATING"],
    ["IMPULSE", "زخم أولي", (i) => getModeEval(i).stage === "IMPULSE"],
    ["liq", "انفجار سيولة", (i) => i.scalp_tag === "انفجار سيولة"],
    ["scalp", "زخم سكالب", (i) => i.scalp_tag === "زخم سكالب"],
    ["partial", "جزئي", (i) => !i.full_match],
  ];

  const FORWARD_START = "2026-12-14";

  // ---------- أدوات مساعدة ----------
  const readJson = (key, fallback) => {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  };
  const writeJson = (key, val) => {
    try {
      localStorage.setItem(key, JSON.stringify(val));
    } catch {}
  };
  const el = (tag, props = {}, kids = []) => {
    const node = document.createElement(tag);
    Object.assign(node, props);
    kids.forEach((k) => node.append(k));
    return node;
  };
  const injectStyle = (id, css) => {
    let style = document.getElementById(id);
    if (!style) {
      style = document.createElement("style");
      style.id = id;
      document.head.append(style);
    }
    style.textContent = css;
  };
  const stockLabel = (item, market) => {
    const code = String(item.symbol || "").replace(".SR", "");
    if (market === "SA" || String(item.symbol || "").endsWith(".SR")) {
      const ar = SA_NAMES[code];
      return ar ? `${ar} (${code})` : `${item.name || code} (${code})`;
    }
    return `${item.name || item.symbol} (${item.symbol})`;
  };
  const tvLink = (query, market) => {
    const q = query.trim().toUpperCase().replace(".SR", "");
    return market === "SA"
      ? `https://www.tradingview.com/chart/?symbol=TADAWUL:${q}`
      : `https://www.tradingview.com/chart/?symbol=${q}`;
  };
  const sizing = (s) => {
    const money = Number(localStorage.getItem(STORAGE.capital)) || 0;
    const risk = s.entry - s.stop;
    if (!money || !(risk > 0)) return "";
    const qty = Math.max(0, Math.floor(Math.min((money * 0.01) / risk, money / s.entry)));
    return `الكمية بمخاطرة 1% من رأس المال: ${qty} سهم`;
  };
  const atr14 = (candles) => {
    if (!candles || candles.length < 16) return 0;
    let sum = 0;
    for (let i = candles.length - 14; i < candles.length; i++) {
      const prev = candles[i - 1].close;
      sum += Math.max(
        candles[i].high - candles[i].low,
        Math.abs(candles[i].high - prev),
        Math.abs(candles[i].low - prev)
      );
    }
    return sum / 14;
  };

  // ---------- الحالة المشتركة ----------
  const ui = {
    onlyActive: false,
    onlyBest: false,
    onlyFavs: false,
    sniperOn: false,
    framesOnly: false,
    quantTop: false,
    pickedStatus: "",
    priceRange: { min: "", max: "" },
    tf: "D",
    liveTV: true,
    shownTV: "",
    tvInterval: "15",
    tvStudies: true,
    favs: readJson(STORAGE.favs, []),
    pickedFrames: readJson(STORAGE.frames, ["15", "60"]),
    priceAlerts: readJson(STORAGE.alerts, {}),
    newLog: readJson(STORAGE.newLog, []),
    newSeen: (() => {
      const raw = readJson(STORAGE.newSeen, null);
      return raw ? new Set(raw) : null;
    })(),
    scoredData: null,
    board: {},
    seenAlerts: null,
    framesSeen: null,
    dataTag: "",
    audio: null,
    wantSound: localStorage.getItem(STORAGE.sound) === "1",
    liveSocket: null,
    liveKey: localStorage.getItem(STORAGE.finnhub) || "",
    subscribed: new Set(),
    latest: new Map(),
    zoomLevel: Math.min(1.5, Math.max(0.4, Number(localStorage.getItem(STORAGE.zoom)) || 1)),
  };

  // ---------- الأنماط الموحدة ----------
  injectStyle("turkiLayoutCss", `
    .company{display:block;max-width:190px;overflow:hidden;text-overflow:ellipsis;font-size:.75rem;color:var(--muted);direction:ltr;text-align:right}
    body{font-size:calc(13px * var(--font-scale))}
    .table-wrap th,.table-wrap td{padding:3px 5px;font-size:calc(12px * var(--font-scale));line-height:1.25}
    .table-wrap .sym-btn,.table-wrap .price-btn{padding:0 4px;font-size:inherit}
    .table-wrap .badge{padding:0 5px;font-size:inherit}
    .company{font-size:10px;max-width:120px}
    .stat-card,.filters-panel{padding:6px 10px}
    .table-wrap th:nth-child(12),.table-wrap td:nth-child(12){display:table-cell!important}

    #btnGannFilter,#btnShowGannOverlay,.table-wrap th:nth-child(6),.table-wrap td:nth-child(6):not([colspan]),
    #infoGrid .detail-item:nth-child(3),.legend-item:nth-child(3),.legend-item:last-child{display:none}

    @media (min-width:1181px){
      .workspace-grid{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}
      .table-wrap{max-height:calc(100vh - 24px)}
      .table-wrap table{min-width:0}
      th,td{padding:8px 6px}
      #dockedChartContainer{height:calc(100vh - 250px)!important;min-height:440px}
    }
    @media (min-width:1181px) and (max-width:2200px){
      .table-wrap :is(th,td):nth-child(n+9):not([colspan]){display:none}
    }
    @media (max-width:760px){
      body{padding:6px}
      .summary-grid{grid-template-columns:1fr 1fr}
      .cond-toggles{flex-wrap:nowrap;overflow-x:auto;max-width:100%}
      .cond-toggles button{white-space:nowrap}
      #dockedChartPanel{order:-1;position:static;padding:8px}
      #dockedChartContainer{height:62vh!important}
      .table-wrap{max-height:none}
      .table-wrap table{min-width:0}
      .table-wrap thead{display:none}
      .table-wrap tr{display:grid;grid-template-columns:1.6fr 1fr 1fr;gap:4px;align-items:center;border-bottom:1px solid var(--border);padding:8px}
      .table-wrap td{border:0;padding:0;white-space:normal}
      .table-wrap td:nth-child(n+5):not(:nth-child(7)):not(:nth-child(8)):not([colspan]){display:none}
      .table-wrap td[colspan]{grid-column:1/-1}
      .table-wrap td:nth-child(12){display:block!important}
      .company{max-width:40vw}
    }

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

    #sPanel { display: flex; flex-direction: column; }
    #sCol { display: flex; flex-direction: column; min-width: 0; }
    @media (min-width: 900px) {
      #sPanel { flex-direction: row; align-items: flex-start; gap: 12px; }
      #sPanel > #sChart { order: -1; flex: 0 0 50%; max-width: 50%; min-width: 0; position: sticky; top: 12px; }
      #sPanel > #sCol { flex: 1 1 0; min-width: 0; }
      #sPanel #dockedChartPanel { position: static; }
    }
  `);

  // ---------- تهيئة العلامة التجارية وإخفاء جان ----------
  state.gannOnly = false;
  state.showGannOverlay = false;
  if (state.sortBy === "gann_liquidity_score") state.sortBy = "setup_score";
  syncControlsUI();
  document.querySelector('#sortSelect option[value="gann_liquidity_score"]')?.remove();
  const brandTitle = document.querySelector(".brand h1");
  if (brandTitle) brandTitle.textContent = "رادار TURKI للزخم والسيولة";

  const baseOpenStockInfo = openStockInfo;
  openStockInfo = (market, idx) => {
    baseOpenStockInfo(market, idx);
    const extra = document.getElementById("infoExtra");
    if (extra) extra.textContent = extra.textContent.replace(/جان:.*?(?=ROC)/, "");
  };

  // ---------- أزرار الفلاتر العلوية ----------
  const toggles = document.querySelector(".cond-toggles");
  const makeChip = (text, cls, onClick) => {
    const btn = document.createElement("button");
    btn.className = cls;
    btn.textContent = text;
    btn.onclick = onClick;
    return btn;
  };
  const stratBtn = makeChip("إشارة استراتيجية الآن", "chip-btn setup-chip", () => {
    ui.onlyActive = !ui.onlyActive;
    stratBtn.classList.toggle("on", ui.onlyActive);
    renderAll();
  });
  const bestBtn = makeChip("⭐ أفضل الفرص", "chip-btn scalp-chip", () => {
    ui.onlyBest = !ui.onlyBest;
    bestBtn.classList.toggle("on", ui.onlyBest);
    renderAll();
  });
  const favFilterBtn = makeChip("♥ مفضلتي", "chip-btn", () => {
    ui.onlyFavs = !ui.onlyFavs;
    favFilterBtn.classList.toggle("on", ui.onlyFavs);
    renderAll();
  });
  const sniperBtn = makeChip("🎯 قناص TURKI", "chip-btn scalp-chip", () => {
    ui.sniperOn = !ui.sniperOn;
    sniperBtn.classList.toggle("on", ui.sniperOn);
    renderAll();
  });
  toggles?.prepend(sniperBtn, favFilterBtn, bestBtn, stratBtn);

  // فلاتر السعر والحالة والفرز
  const controlsBar = document.querySelector(".filters-panel .controls-bar");
  [["min", "أقل سعر"], ["max", "أعلى سعر"]].forEach(([key, placeholder]) => {
    const input = el("input", { type: "text", inputMode: "decimal", placeholder });
    input.oninput = () => {
      ui.priceRange[key] = input.value.trim();
      renderAll();
    };
    controlsBar?.append(input);
  });

  const statusSelect = document.createElement("select");
  statusSelect.add(new Option("كل الحالات", ""));
  STATUS_LIST.forEach(([value, text]) => statusSelect.add(new Option("الحالة: " + text, value)));
  statusSelect.onchange = () => {
    ui.pickedStatus = statusSelect.value;
    renderAll();
  };
  controlsBar?.append(statusSelect);

  const sortSelect = document.getElementById("sortSelect");
  sortSelect?.add(new Option("ترتيب: حسب الحالة", "status"));
  sortSelect?.add(new Option("ترتيب: توافق الفريمات", "frames"));
  sortSelect?.add(new Option("ترتيب: الدرجة الكمية", "quant"));
  if (sortSelect && (state.sortBy === "status" || state.sortBy === "frames" || state.sortBy === "quant")) {
    sortSelect.value = state.sortBy;
  }

  // ---------- تقييم الاستراتيجيات والاختبار الأمامي ----------
  function scoreStrategies() {
    if (!payloadData || ui.scoredData === payloadData) return;
    ui.scoredData = payloadData;
    ui.board = {};
    Object.entries(payloadData.markets).forEach(([key, market]) => {
      const total = (ui.board[key] = {});
      const all = market.items.flatMap((i) => i.strategies || []);
      all.forEach((s) => {
        const t = (total[s.key] ||= { name: s.name, n: 0, r: 0 });
        t.n += s.trades;
        t.r += s.avg_r * s.trades;
      });
      all.forEach((s) => {
        s.best = s.best && total[s.key].n >= 30 && total[s.key].r / total[s.key].n > 0.03;
      });
    });
  }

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
          if (!next || !atr) {
            open++;
            busy[key] = c.length;
            return;
          }
          const entry = next.open;
          const risk = 2.5 * atr;
          const stop = entry - risk;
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

  const frameScore = (i) => ui.pickedFrames.filter((k) => i.mtf?.[k]?.ok).length;
  const aligned = (i) => ui.pickedFrames.length > 0 && frameScore(i) === ui.pickedFrames.length;
  const statusRank = (i) => STATUS_LIST.findIndex((s) => s[2](i));

  // ---------- الألواح المعلوماتية ----------
  const workspaceGrid = document.querySelector(".workspace-grid");
  const scorePanel = el("div", { className: "filters-panel" });
  const forwardPanel = el("div", { className: "filters-panel" });
  const verdictPanel = el("div", { className: "filters-panel" });
  const quantPanel = el("div", { className: "filters-panel" });
  quantPanel.style.cssText += ";display:block;border:2px solid var(--purple)";

  const lookupPanel = el("div", { id: "lookupPanel", className: "filters-panel" });
  lookupPanel.style.cssText += ";border:2px solid var(--accent);display:none;flex-direction:column;align-items:stretch;gap:6px";

  const frameBar = el("div", { className: "filters-panel" });
  frameBar.style.cssText = "gap:6px;border:2px solid var(--accent);font-size:14px;padding:10px 14px";

  const newBox = el("div", { className: "filters-panel" });
  newBox.style.cssText += ";display:block;border:2px solid var(--green);max-height:230px;overflow:auto";

  workspaceGrid?.before(scorePanel, forwardPanel, verdictPanel, quantPanel, lookupPanel);
  const firstPanel = document.querySelector(".filters-panel");
  firstPanel?.after(frameBar);
  frameBar.after(newBox);

  [...document.querySelectorAll(".filters-panel")]
    .filter((p) => p !== firstPanel && p !== frameBar && p !== newBox)
    .forEach((p) => {
      p.style.fontSize = "11px";
      p.style.padding = "4px 10px";
      p.style.opacity = "0.85";
    });

  let quantTop = false;
  function paintPanels() {
    scoreStrategies();
    const marketKey = state.market;
    const marketData = payloadData?.markets?.[marketKey];

    scorePanel.textContent = Object.values(ui.board[marketKey] || {}).map((t) => {
      const avg = t.n ? t.r / t.n : 0;
      const mark = t.n < 30 ? "⚪" : avg > 0.03 ? "🟢" : avg > 0 ? "🟡" : "🔴";
      return `${mark} ${t.name}: ${avg.toFixed(2)}R من ${t.n} صفقة`;
    }).join("  |  ");

    const { done, open } = forwardResults(marketData?.items || []);
    const total = done.reduce((a, b) => a + b, 0);
    forwardPanel.textContent =
      `🧪 اختبار أمامي منذ ${FORWARD_START}: ${done.length} صفقة مغلقة، ${open} مفتوحة` +
      (done.length ? `، نجاح ${Math.round((100 * done.filter((r) => r > 0).length) / done.length)}%، متوسط ${(total / done.length).toFixed(2)}R` : "");

    const verdicts = Object.values(marketData?.verdict || {});
    verdictPanel.textContent = !verdicts.length
      ? "شغّل الفاحص ليظهر حكم الاستراتيجيات"
      : verdicts.map((v) => `${v.ok ? "✅" : "⛔"} ${v.name}: قديم ${v.old}R / حديث ${v.new}R`).join("  |  ") +
        (verdicts.some((v) => v.ok) ? "" : "  —  لا توجد استراتيجية معتمدة، لا تدخل بناءً على الإشارات");

    const q = marketData?.quant;
    if (!q) {
      quantPanel.innerHTML = "<b>🧮 المختبر الكمي</b>: شغّل الفاحص ليظهر.";
    } else {
      const factors = q.factors.map((f) => `<span style="margin-inline-end:12px">${f.ok ? "✅" : "⛔"} ${f.name} (IC ${f.ic}، t ${f.t})</span>`).join("");
      const real = q.chosen?.length && q.top_n && q.top_t >= 2 && q.top_excess > 0;
      const verdict = real
        ? `<div>معتمد: <b>${q.chosen.join("، ")}</b> — أفضل 10% بعد التكلفة: ${q.top_excess}% أسبوعياً (t ${q.top_t}، ${q.top_n} أسبوع)</div>`
        : q.chosen?.length
          ? `<div>⚠️ عوامل ثابتة إحصائياً، لكن الفرق بعد التكلفة ليس ثابتاً (${q.top_excess ?? "—"}% وt ${q.top_t ?? "—"}). لا تعتمد عليها للشراء.</div>`
          : `<div>لا يوجد عامل ثبت في السوق (t ≥ 2 وبنفس الاتجاه في نصفي الفترة) — الدرجة الكمية غير مفعلة.</div>`;
      quantPanel.innerHTML = `<b>🧮 المختبر الكمي</b> <span style="color:var(--muted)">${q.n} سهم × ${q.days} يوم</span>
        <button id="quantBtn" class="chip-btn scalp-chip${quantTop ? " on" : ""}" style="margin-inline-start:8px">أعلى 10% كمياً</button>
        <div style="font-size:12px;margin-top:4px">${factors}</div>${verdict}`;
      quantPanel.querySelector("#quantBtn").onclick = () => {
        quantTop = !quantTop;
        paintPanels();
        renderAll();
      };
    }
  }

  function paintFrameBar() {
    frameBar.innerHTML = "<b>⏱ مضاربة متعددة الفريمات:</b>";
    FRAME_NAMES.forEach(([key, text]) => {
      const b = el("button", {
        className: "chip-btn" + (ui.pickedFrames.includes(key) ? " on" : ""),
        textContent: text,
      });
      b.onclick = () => {
        ui.pickedFrames = ui.pickedFrames.includes(key)
          ? ui.pickedFrames.filter((k) => k !== key)
          : [...ui.pickedFrames, key];
        writeJson(STORAGE.frames, ui.pickedFrames);
        paintFrameBar();
        renderAll();
      };
      frameBar.append(b);
    });
    const only = el("button", {
      className: "chip-btn scalp-chip" + (ui.framesOnly ? " on" : ""),
      textContent: "أسهم متوافقة على كل الفريمات المختارة",
    });
    only.onclick = () => {
      ui.framesOnly = !ui.framesOnly;
      paintFrameBar();
      renderAll();
    };
    const hint = el("span", {
      textContent: "✓ = اتجاه صاعد (EMA9>EMA21) + RSI>50 + فوق VWAP. غير مختبرة تاريخياً، للفرز فقط.",
    });
    hint.style.cssText = "color:var(--muted);font-size:11px";
    frameBar.append(only, hint);
  }
  paintFrameBar();

  // ---------- خط الفلترة الموحد ----------
  const baseFilter = getFilteredItems;
  getFilteredItems = () => {
    paintPanels();
    const searchInput = document.getElementById("searchInput");
    const typed = searchInput ? searchInput.value : "";
    const q = typed.trim().toUpperCase();
    let items = baseFilter();

    items = items.filter((i) => {
      if (ui.onlyActive && !(i.strategies || []).some((s) => s.active)) return false;
      if (ui.onlyBest && !(i.strategies || []).some((s) => s.best)) return false;
      if (ui.priceRange.min && i.price < Number(ui.priceRange.min)) return false;
      if (ui.priceRange.max && i.price > Number(ui.priceRange.max)) return false;
      if (q && !i.symbol.includes(q) && !(i.name || "").toUpperCase().includes(q)) return false;
      if (ui.onlyFavs && !ui.favs.includes(i.symbol)) return false;
      if (ui.sniperOn) {
        const d = i.mode_eval?.daily;
        const ok = !!d && i.price >= 5 && i.price > i.ma50 && i.ma50 > i.ma200
          && i.rs_rank >= 80 && d.cons_range_pct <= 8
          && i.price >= d.cons_high * 0.99 && (i.volume_info?.rvol ?? 0) >= 1.3;
        if (!ok) return false;
      }
      const rule = STATUS_LIST.find((s) => s[0] === ui.pickedStatus);
      if (rule && !rule[2](i)) return false;
      if (ui.framesOnly && !aligned(i)) return false;
      if (quantTop && (i.quant ?? 0) < 90) return false;
      return true;
    });

    if (state.sortBy === "status") {
      items = [...items].sort((a, b) => statusRank(a) - statusRank(b) || b.momentum_score - a.momentum_score);
    } else if (state.sortBy === "frames") {
      items = [...items].sort((a, b) => frameScore(b) - frameScore(a) || (b.volume_info?.rvol ?? 0) - (a.volume_info?.rvol ?? 0));
    } else if (state.sortBy === "quant") {
      items = [...items].sort((a, b) => (b.quant ?? -1) - (a.quant ?? -1));
    }
    return items;
  };

  const searchInputEl = document.getElementById("searchInput");
  if (searchInputEl) searchInputEl.placeholder = "بحث بالرمز أو الاسم...";

  // ---------- جدول الأسهم الجديدة ----------
  function saveNew() {
    writeJson(STORAGE.newLog, ui.newLog.slice(0, 60));
    writeJson(STORAGE.newSeen, [...(ui.newSeen || [])]);
  }
  function paintNew() {
    newBox.innerHTML = `<b>🆕 أسهم جديدة (${ui.newLog.length})</b> <button id="clearNew" style="float:left">مسح الجدول</button>`;
    if (!ui.newLog.length) {
      newBox.insertAdjacentHTML("beforeend", `<div style="color:var(--muted);margin-top:6px">لا توجد أسهم جديدة بعد. أي سهم يظهر عليه انفجار سيولة أو إشارة أو توافق فريمات يُضاف هنا.</div>`);
    } else {
      const rows = ui.newLog.map((n, idx) => {
        const item = findStockInPayload(n.market, n.symbol);
        return `<tr><td>${n.time}</td><td>${n.market}</td>
          <td><button class="sym-btn" data-i="${idx}">${n.symbol}</button><span class="company">${item?.name || ""}</span></td>
          <td>${item ? item.price : n.price}</td><td>${n.reason}</td></tr>`;
      }).join("");
      newBox.insertAdjacentHTML("beforeend", `<table style="min-width:0;margin-top:6px"><thead><tr><th>الوقت</th><th>السوق</th><th>السهم</th><th>السعر</th><th>السبب</th></tr></thead><tbody>${rows}</tbody></table>`);
    }
    newBox.querySelector("#clearNew").onclick = () => {
      ui.newLog = [];
      saveNew();
      paintNew();
    };
    newBox.querySelectorAll(".sym-btn").forEach((b) => {
      b.onclick = () => {
        const n = ui.newLog[Number(b.dataset.i)];
        if (state.market !== n.market) setMarket(n.market);
        selectPriceChart(n.market, n.symbol);
      };
    });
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
    const fresh = ui.newSeen ? found.filter((f) => !ui.newSeen.has(f.key)) : [];
    ui.newSeen = new Set(found.map((f) => f.key));
    if (fresh.length) {
      const time = new Date().toLocaleTimeString("ar-SA", { hour: "2-digit", minute: "2-digit" });
      ui.newLog = [...fresh.map((f) => ({ time, market: f.market, symbol: f.symbol, price: f.price, reason: f.reason })), ...ui.newLog].slice(0, 60);
    }
    saveNew();
    paintNew();
  }
  paintNew();

  // ---------- الشارت المدمج + TradingView ----------
  const bar = document.createElement("div");
  bar.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px";
  document.getElementById("dockedChartContainer")?.before(bar);

  const addButton = (text, active, onClick) => {
    const b = document.createElement("button");
    b.textContent = text;
    if (active) b.className = "active";
    b.onclick = onClick;
    bar.append(b);
  };

  function tvUrl(symbol) {
    const studies = ui.tvStudies ? ["MASimple@tv-basicstudies", "RSI@tv-basicstudies", "MACD@tv-basicstudies"] : [];
    return "https://s.tradingview.com/widgetembed/?symbol=" + encodeURIComponent(symbol)
      + "&interval=" + ui.tvInterval + "&theme=dark&locale=ar&timezone=Asia%2FRiyadh&hidesidetoolbar=0&withdateranges=1"
      + "&allow_symbol_change=0&studies=" + encodeURIComponent(JSON.stringify(studies));
  }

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

  const infoRow = document.createElement("div");
  infoRow.style.cssText = "display:flex;gap:8px;align-items:center;justify-content:space-between;margin-bottom:8px";
  const labelSpan = document.createElement("span");
  const heartBtn = document.createElement("button");
  infoRow.append(labelSpan, heartBtn);
  document.querySelector(".docked-chart-head")?.prepend(infoRow);

  const linkEl = document.createElement("a");
  linkEl.target = "_blank";
  linkEl.style.cssText = "display:block;margin:0 0 8px;color:var(--accent);font-weight:700";

  function spaceRight() {
    setTimeout(() => {
      const scale = dockedChartInstance?.timeScale();
      const range = scale?.getVisibleLogicalRange();
      if (range) scale.setVisibleLogicalRange({ from: range.from, to: range.to + 25 });
    }, 100);
  }

  function fitChart() {
    const box = document.getElementById("dockedChartContainer");
    if (box) dockedChartInstance?.applyOptions({ width: box.clientWidth, height: box.clientHeight });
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
      addButton("مباشر (TradingView)", ui.liveTV, () => { ui.liveTV = true; renderPinnedChart(); });
      addButton("شارت الرادار", !ui.liveTV, () => { ui.liveTV = false; renderPinnedChart(); });
    }
    if (item && !(us && ui.liveTV)) {
      const frames = [["D", "يوم"], ["W", "أسبوع"]];
      if (item.intraday?.candles) frames.unshift(["15", "15 دقيقة"], ["60", "ساعة"]);
      if (!frames.some(([k]) => k === ui.tf)) ui.tf = "D";
      frames.forEach(([k, t]) => addButton(t, ui.tf === k, () => { ui.tf = k; renderPinnedChart(); }));
      addButton("فتح في TradingView", false, () => window.open("https://www.tradingview.com/chart/?symbol=" + tvSymbol, "_blank"));
    }
    if (item) {
      addButton("رأس المال", false, () => {
        const input = el("input", { type: "text", inputMode: "numeric", placeholder: "اكتب المبلغ ثم Enter" });
        input.onchange = () => {
          localStorage.setItem(STORAGE.capital, input.value.replace(/[^0-9.]/g, ""));
          renderPinnedChart();
        };
        bar.append(input);
        input.focus();
      });
    }

    if (dockedChartInstance) {
      dockedChartInstance.remove();
      dockedChartInstance = null;
    }

    if (item && us && ui.liveTV) {
      box.style.height = (window.innerWidth < 700 ? 420 : 600) + "px";
      if (ui.shownTV !== tvSymbol || !box.querySelector("iframe")) {
        ui.shownTV = tvSymbol;
        box.innerHTML = `<iframe style="width:100%;height:100%;border:0" allowfullscreen src="${tvUrl(tvSymbol)}"></iframe>`;
      }
      title.textContent = item.symbol + " — شارت مباشر";
      stats.style.whiteSpace = "pre-line";
      stats.textContent = (item.strategies || []).filter((s) => s.active)
        .map((s) => `✅ ${s.name}: دخول ${s.entry}، وقف ${s.stop}، خروج فوق متوسط 5 (حالياً) ${s.target}. ${sizing(s)}`).join("\n")
        || "لا توجد إشارة استراتيجية الآن";

      const bar2 = document.createElement("span");
      bar2.style.cssText = "display:inline-flex;gap:4px;flex-wrap:wrap;margin-inline-start:8px";
      [["1", "1د"], ["5", "5د"], ["15", "15د"], ["60", "ساعة"], ["D", "يوم"], ["W", "أسبوع"]].forEach(([v, t]) => {
        const b = document.createElement("button");
        b.textContent = t;
        if (ui.tvInterval === v) b.className = "active";
        b.onclick = () => { ui.tvInterval = v; ui.shownTV = ""; renderPinnedChart(); };
        bar2.append(b);
      });
      const stBtn = document.createElement("button");
      stBtn.textContent = ui.tvStudies ? "المؤشرات: مفعلة" : "المؤشرات: مخفية";
      stBtn.onclick = () => { ui.tvStudies = !ui.tvStudies; ui.shownTV = ""; renderPinnedChart(); };
      bar2.append(stBtn);
      bar.append(bar2);
    } else {
      box.innerHTML = "";
      if (!item || !window.LightweightCharts) {
        title.textContent = "اضغط على سعر سهم لعرض الشارت";
        stats.textContent = "";
      } else {
        const daily = item.candles || [];
        const rows = ui.tf === "W" ? weekly(daily) : ui.tf === "15" ? item.intraday.candles : ui.tf === "60" ? hourly(item.intraday.candles) : daily;
        const height = window.innerWidth < 700 ? 400 : 540;
        box.style.height = height + "px";
        box.style.direction = "ltr";
        const chart = dockedChartInstance = LightweightCharts.createChart(box, {
          timeScale: { timeVisible: ui.tf === "15" || ui.tf === "60" },
          width: box.clientWidth,
          height,
          layout: { background: { color: "#0b1120" }, textColor: "#cbd5e1" },
          grid: { vertLines: { color: "#172033" }, horzLines: { color: "#172033" } },
          crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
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
          time: r.time, position: "belowBar", shape: "arrowUp", color: "#facc15", text: short[r.st[0]],
        })));
        const live = (item.strategies || []).find((s) => s.active);
        if (live && ui.tf === "D") {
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
        spaceRight();
      }
    }

    labelSpan.textContent = item ? `${item.name || item.symbol} — قوة نسبية ${item.rs_rank ?? "—"}/100` : "";
    heartBtn.hidden = !item;
    heartBtn.textContent = item && ui.favs.includes(item.symbol) ? "♥ في المفضلة" : "♡ أضف للمفضلة";
    heartBtn.onclick = () => {
      ui.favs = ui.favs.includes(item.symbol) ? ui.favs.filter((s) => s !== item.symbol) : [...ui.favs, item.symbol];
      writeJson(STORAGE.favs, ui.favs);
      renderAll();
      renderPinnedChart();
    };
    if (pin) {
      linkEl.href = tvLink(pin.symbol, pin.market);
      linkEl.textContent = `↗ فتح ${pin.symbol} في TradingView (إذا الشارت أدناه فاضي)`;
    }
    fitChart();
  };

  fitAllCandles = () => {
    dockedChartInstance?.timeScale().fitContent();
    spaceRight();
  };
  window.addEventListener("resize", fitChart);

  // ---------- الصوت والتنبيهات والتحديث ----------
  const topBarControls = document.querySelector(".topbar .controls-bar");
  const soundBtn = document.createElement("button");
  const checkLabel = document.createElement("span");
  checkLabel.style.cssText = "color:var(--muted);font-size:11px;align-self:center";
  topBarControls?.append(soundBtn, checkLabel);

  const paintSound = () => {
    soundBtn.textContent = ui.audio ? "🔔 الصوت مفعل" : ui.wantSound ? "🔈 المس الصفحة لتشغيل الصوت" : "🔇 تفعيل الصوت";
  };
  function beep() {
    if (!ui.audio) return;
    ui.audio.resume();
    [0, 0.3, 0.6].forEach((delay) => {
      const tone = ui.audio.createOscillator();
      const gain = ui.audio.createGain();
      tone.frequency.value = 880 + delay * 600;
      gain.gain.value = 0.3;
      tone.connect(gain).connect(ui.audio.destination);
      tone.start(ui.audio.currentTime + delay);
      tone.stop(ui.audio.currentTime + delay + 0.2);
    });
  }
  function armSound() {
    if (!ui.audio) ui.audio = new (window.AudioContext || window.webkitAudioContext)();
    ui.audio.resume();
    paintSound();
  }
  soundBtn.onclick = (event) => {
    event.stopPropagation();
    if (ui.audio) {
      ui.audio.close();
      ui.audio = null;
      ui.wantSound = false;
    } else {
      ui.wantSound = true;
      armSound();
      beep();
      try { window.Notification?.requestPermission(); } catch {}
    }
    try { localStorage.setItem(STORAGE.sound, ui.wantSound ? "1" : "0"); } catch {}
    paintSound();
  };
  document.addEventListener("click", () => { if (ui.wantSound && !ui.audio) armSound(); });
  paintSound();

  function alertNew() {
    if (!payloadData) return;
    const now = Object.entries(payloadData.markets).flatMap(([market, m]) => m.items.flatMap((i) => {
      const found = [];
      if (i.scalp_tag === "انفجار سيولة") found.push(`${market} ${i.symbol} سيولة`);
      if ((i.strategies || []).some((s) => s.active)) found.push(`${market} ${i.symbol} إشارة`);
      return found;
    }));
    const fresh = ui.seenAlerts ? now.filter((key) => !ui.seenAlerts.has(key)) : [];
    ui.seenAlerts = new Set([...(ui.seenAlerts || []), ...now]);
    if (fresh.length) {
      const text = `${fresh.length} تنبيه جديد: ${fresh.slice(0, 4).join("، ")}`;
      beep();
      showToast(text);
      try { if (window.Notification?.permission === "granted") new Notification("رادار TURKI", { body: text }); } catch {}
    }

    const frameNow = Object.entries(payloadData.markets).flatMap(([m, info]) => info.items.filter(aligned).map((i) => `${m}:${i.symbol}`));
    const frameFresh = ui.framesSeen ? frameNow.filter((k) => !ui.framesSeen.has(k)) : [];
    ui.framesSeen = new Set(frameNow);
    if (frameFresh.length) {
      beep();
      showToast("توافق فريمات: " + frameFresh.slice(0, 4).map((k) => k.split(":")[1]).join("، "));
    }
    recordNew();
  }

  async function poll() {
    try {
      const res = await fetch("./signals.json", { method: "HEAD", cache: "no-store" });
      if (!res.ok) throw new Error();
      const tag = res.headers.get("etag") || res.headers.get("last-modified") || "";
      if (ui.dataTag && tag !== ui.dataTag) await loadSignals(false);
      ui.dataTag = tag;
      alertNew();
      checkLabel.textContent = "آخر فحص " + new Date().toLocaleTimeString("ar-SA");
    } catch {
      checkLabel.textContent = "تعذر الاتصال، أحاول بعد دقيقة";
    }
  }
  setInterval(() => loadSignals(false), 1800000);
  setTimeout(poll, 5000);
  setInterval(poll, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });

  // ---------- Finnhub لحظي ----------
  const liveBtn = document.createElement("button");
  topBarControls?.append(liveBtn);
  const liveText = (text) => { liveBtn.textContent = text; };
  liveText(ui.liveKey ? "⏳ جاري الاتصال" : "⚡ أسعار لحظية");
  liveBtn.onclick = () => {
    const input = el("input", { type: "text", placeholder: "الصق مفتاح Finnhub ثم Enter" });
    input.onchange = () => {
      ui.liveKey = input.value.trim();
      try { localStorage.setItem(STORAGE.finnhub, ui.liveKey); } catch {}
      input.remove();
      ui.liveSocket?.close();
      connectLive();
    };
    liveBtn.after(input);
    input.focus();
  };

  function syncSymbols() {
    if (ui.liveSocket?.readyState !== 1) return;
    const watched = Object.keys(ui.priceAlerts).filter((k) => k.startsWith("US|")).map((k) => k.slice(3));
    const visible = state.market === "US" ? [...document.querySelectorAll("#signalsBody .sym-btn")].map((b) => b.textContent) : [];
    const wanted = new Set([...new Set([...watched, ...visible])].slice(0, 50));
    const send = (type, symbol) => ui.liveSocket.send(JSON.stringify({ type, symbol }));
    ui.subscribed.forEach((s) => { if (!wanted.has(s)) { send("unsubscribe", s); ui.subscribed.delete(s); } });
    wanted.forEach((s) => { if (!ui.subscribed.has(s)) { send("subscribe", s); ui.subscribed.add(s); } });
  }
  function connectLive() {
    if (!ui.liveKey || ui.liveSocket?.readyState <= 1) return;
    const socket = (ui.liveSocket = new WebSocket("wss://ws.finnhub.io?token=" + encodeURIComponent(ui.liveKey)));
    socket.onopen = () => { ui.subscribed.clear(); liveText("🟢 لحظي متصل"); syncSymbols(); };
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "trade") message.data.forEach((t) => ui.latest.set(t.s, t.p));
    };
    socket.onclose = () => { if (socket === ui.liveSocket) liveText("🔴 انقطع (تأكد من المفتاح)"); };
  }
  function paintPrices() {
    if (state.market !== "US") return;
    const today = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });
    document.querySelectorAll("#signalsBody tr").forEach((row) => {
      const symbol = row.querySelector(".sym-btn")?.textContent;
      const price = ui.latest.get(symbol);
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

  // ---------- تنبيهات الأسعار ----------
  const alertRow = document.createElement("div");
  alertRow.style.cssText = "display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:8px";
  const alertInput = el("input", { type: "text", inputMode: "decimal", placeholder: "نبهني عند سعر، ثم Enter" });
  const alertList = document.createElement("span");
  alertRow.append(alertInput, alertList);
  document.querySelector(".docked-chart-head")?.append(alertRow);
  alertInput.onchange = () => {
    const pin = state.pinnedChart;
    const item = pin && findStockInPayload(pin.market, pin.symbol);
    const target = Number(alertInput.value.trim());
    if (!item || !(target > 0)) return showToast("اختر سهماً واكتب السعر بأرقام إنجليزية");
    ui.priceAlerts[`${pin.market}|${pin.symbol}`] = { target, above: target > item.price };
    alertInput.value = "";
    writeJson(STORAGE.alerts, ui.priceAlerts);
  };
  setInterval(() => {
    Object.entries(ui.priceAlerts).forEach(([key, a]) => {
      const [market, symbol] = key.split("|");
      const price = (market === "US" && ui.latest.get(symbol)) || findStockInPayload(market, symbol)?.price;
      if (!price || (a.above ? price < a.target : price > a.target)) return;
      delete ui.priceAlerts[key];
      writeJson(STORAGE.alerts, ui.priceAlerts);
      beep();
      showToast(`🎯 ${symbol} وصل ${a.target}`);
      try { if (window.Notification?.permission === "granted") new Notification("رادار TURKI", { body: `${symbol} وصل ${a.target}` }); } catch {}
    });
    alertList.textContent = Object.entries(ui.priceAlerts).map(([k, a]) => `${k.split("|")[1]} ${a.above ? "↑" : "↓"} ${a.target}`).join("، ");
    alertList.onclick = () => { ui.priceAlerts = {}; writeJson(STORAGE.alerts, ui.priceAlerts); };
    alertList.title = "اضغط لمسح كل التنبيهات";
  }, 2000);

  // ---------- التكبير واللقطة ----------
  function applyZoom(level) {
    ui.zoomLevel = Math.min(1.5, Math.max(0.4, Number(level.toFixed(2))));
    document.body.style.zoom = ui.zoomLevel;
    try { localStorage.setItem(STORAGE.zoom, ui.zoomLevel); } catch {}
    showToast("حجم الشاشة: " + Math.round(ui.zoomLevel * 100) + "%");
    setTimeout(() => window.dispatchEvent(new Event("resize")), 100);
  }
  adjustFont = (delta) => applyZoom(ui.zoomLevel + (delta > 0 ? 0.1 : -0.1));
  resetFont = () => applyZoom(1);
  document.body.style.zoom = ui.zoomLevel;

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
    if (box?.querySelector("iframe")) showToast("شارت TradingView ما يظهر في اللقطة، بدّل إلى شارت الرادار");
    const before = document.body.style.zoom;
    const hidden = [...document.querySelectorAll("#signalsBody tr")].slice(25);
    hidden.forEach((row) => { row.style.display = "none"; });
    try {
      if (!window.html2canvas) await loadScript("https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js");
      document.body.style.zoom = 1;
      const canvas = await html2canvas(document.getElementById("captureTarget"), {
        backgroundColor: "#090d16", scale: 1, useCORS: true, ignoreElements: (node) => node.tagName === "IFRAME",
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

  // ---------- البحث والتحليل ----------
  function findAnywhere(query) {
    const q = query.trim().toUpperCase();
    if (!q || !payloadData) return null;
    for (const [market, info] of Object.entries(payloadData.markets)) {
      const hit = info.items.find((i) => i.symbol.toUpperCase() === q || i.symbol.toUpperCase() === q + ".SR" || (i.name || "").toUpperCase().includes(q));
      if (hit) return { market, item: hit };
    }
    return null;
  }
  function showLookup(query) {
    const found = findAnywhere(query);
    lookupPanel.style.display = "flex";
    if (found) {
      const { market, item } = found;
      if (state.market !== market) setMarket(market);
      selectPriceChart(market, item.symbol);
      const v = item.volume_info || {};
      const trend = item.price > item.ma50 && item.ma50 > item.ma200 ? "اتجاه صاعد (فوق 50 و200)"
        : item.price > item.ma50 ? "فوق 50 يوم لكن 50 تحت 200" : "تحت متوسط 50 يوم";
      const active = (item.strategies || []).filter((s) => s.active);
      const ok = (item.strategies || []).filter((s) => s.best);
      const lines = [
        `الاتجاه: ${trend}`,
        `RSI ${item.rsi14} — ${item.rsi14 > 70 ? "تشبع شرائي" : item.rsi14 < 30 ? "تشبع بيعي" : item.rsi14 > 50 ? "زخم إيجابي" : "زخم ضعيف"}`,
        `قوة نسبية ${item.rs_rank ?? "—"}/100، حجم ${v.rvol ?? 1}x، مرحلة النمط: ${item.setup_stage_ar || "محايد"}`,
        item.mtf ? `الفريمات: ${Object.entries(item.mtf).map(([k, f]) => `${k}${f.ok ? "✓" : "✗"}`).join(" ")}` : null,
        active.length ? `إشارات نشطة: ${active.map((s) => s.name).join("، ")}` : "لا توجد إشارة استراتيجية الآن",
        ok.length ? "✅ إشارة معتمدة في الاختبار" : "⛔ لا توجد استراتيجية معتمدة على هذا السهم",
      ].filter(Boolean);
      lookupPanel.innerHTML = `<b>🔎 ${item.symbol} — ${item.name || ""}</b>
        <div>السعر ${item.price} (${item.change_pct >= 0 ? "+" : ""}${item.change_pct}%)</div>
        ${lines.map((l) => `<div>• ${l}</div>`).join("")}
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
  searchInputEl?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.value.trim()) showLookup(e.target.value);
  });

  // ---------- الصفحة المبسطة ----------
  document.body.classList.add("simple");
  const sPanel = el("div", { id: "sPanel" });
  sPanel.innerHTML = `
    <div class="card" id="sStatus" style="font-size:16px;font-weight:700;text-align:center"></div>
    <div class="card"><h3>🔎 ابحث عن سهم</h3>
      <div class="row"><input id="sSearchInput" type="text" placeholder="الرمز أو الاسم، ثم Enter"></div></div>
    <div class="card"><h3>💰 رأس المال</h3>
      <div class="row"><input id="sCapital" type="text" inputmode="decimal" placeholder="مثال 10000"></div>
      <div class="note">مخاطرة 1% من رأس المال لكل صفقة. تبقى محفوظة في متصفحك.</div></div>
    <div class="card" id="sTop"></div>
    <div class="card" id="sJournal"></div>
    <div id="sChart"></div>`;
  const container = document.querySelector(".container");
  if (container && workspaceGrid) container.insertBefore(sPanel, workspaceGrid);

  const sChart = document.getElementById("sChart");
  const dockedChartPanel = document.getElementById("dockedChartPanel");
  if (sChart && dockedChartPanel) {
    sChart.append(linkEl, dockedChartPanel);
  }

  const sSearchInput = document.getElementById("sSearchInput");
  sSearchInput?.closest(".card")?.append(lookupPanel);
  sSearchInput?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.value.trim()) showLookup(e.target.value);
  });

  const capInput = document.getElementById("sCapital");
  if (capInput) {
    capInput.value = localStorage.getItem(STORAGE.capital) || "";
    capInput.oninput = () => {
      try { localStorage.setItem(STORAGE.capital, capInput.value.replace(/[^0-9.]/g, "")); } catch {}
      paintTop();
    };
  }

  function paintStatus() {
    const box = document.getElementById("sStatus");
    const trend = payloadData?.markets?.[state.market]?.trend;
    if (!box) return;
    if (!payloadData) { box.textContent = "جاري تحميل البيانات..."; box.style.color = "var(--muted)"; }
    else if (!trend) { box.textContent = "⚪ ما قدرنا نحدد حالة السوق الآن"; box.style.color = "var(--muted)"; }
    else if (trend.above_ma200) { box.textContent = "🟢 السوق فوق متوسط 200 يوم: ممكن تدرس الدخول بحذر"; box.style.color = "#4ade80"; }
    else { box.textContent = "🔴 السوق تحت متوسط 200 يوم: لا تدخل صفقات جديدة"; box.style.color = "#f87171"; }
  }

  function paintTop() {
    const box = document.getElementById("sTop");
    if (!box) return;
    const cap = Number(localStorage.getItem(STORAGE.capital)) || 0;
    const blocks = [["US", "🇺🇸 الأمريكي"], ["SA", "🇸🇦 السعودي"]].map(([mk, label]) => {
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
          el("td", {}, [
            el("button", {
              className: "sym-btn",
              textContent: i.symbol,
              onclick: () => {
                if (state.market !== mk) setMarket(mk);
                selectPriceChart(mk, i.symbol);
                sChart?.scrollIntoView({ behavior: "smooth" });
              },
            }),
            el("span", { className: "company", textContent: " " + stockLabel(i, mk) }),
          ]),
          el("td", { textContent: i.price }),
          el("td", { textContent: i.rs_rank ?? "—" }),
          el("td", { textContent: stop ? `${stop.toFixed(2)} (${((risk / i.price) * 100).toFixed(1)}%${risk / i.price > 0.08 ? " ⚠️" : ""})` : "—" }),
          el("td", { textContent: qty }),
        ]);
      });
      return [
        el("h3", { textContent: `📋 ${label}: أعلى 10 بالزخم` }),
        el("div", {
          className: "note",
          textContent: allowed ? "ترتيب بالزخم وليس توصية. ادخل بالوقف المحدد فقط." : "السوق تحت متوسط 200 يوم: هذي للمراقبة فقط.",
        }),
        el("table", {}, [
          el("thead", {}, [el("tr", {}, ["الرمز", "السعر", "الزخم (RS)", "الوقف والمسافة", "الكمية (1%)"].map((t) => el("th", { textContent: t })))]),
          el("tbody", {}, rows),
        ]),
      ];
    });
    box.replaceChildren(...blocks.flat());
  }

  let journal = readJson(STORAGE.journal, []);
  function paintJournal() {
    const box = document.getElementById("sJournal");
    if (!box) return;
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
      writeJson(STORAGE.journal, journal);
      paintJournal();
    };
    const closed = journal.filter((t) => t.exit);
    const rs = closed.map((t) => (t.exit - t.entry) / (t.entry - t.stop));
    const wins = rs.filter((r) => r > 0).length;
    const avg = rs.length ? rs.reduce((a, b) => a + b, 0) / rs.length : 0;
    const stats = el("div", {
      className: "note",
      textContent: `مغلقة: ${closed.length} | نجاح ${wins} من ${closed.length} | متوسط ${avg.toFixed(2)}R`
        + (closed.length < 30 ? " — أقل من 30 صفقة، ما تعطي حكماً بعد." : ""),
    });
    const rows = journal.map((t, idx) => {
      const r = t.exit ? ((t.exit - t.entry) / (t.entry - t.stop)).toFixed(2) + "R" : "مفتوحة";
      const closeIn = el("input", { type: "text", inputMode: "decimal", placeholder: "سعر الخروج" });
      const closeBtn = el("button", { textContent: "أغلق" });
      closeBtn.onclick = () => {
        const x = Number(closeIn.value);
        if (!(x > 0)) return showToast("اكتب سعر الخروج");
        journal[idx].exit = x;
        writeJson(STORAGE.journal, journal);
        paintJournal();
      };
      const del = el("button", {
        textContent: "حذف",
        onclick: () => {
          journal.splice(idx, 1);
          writeJson(STORAGE.journal, journal);
          paintJournal();
        },
      });
      return el("tr", {}, [
        el("td", { textContent: t.date }),
        el("td", { textContent: t.symbol }),
        el("td", { textContent: t.entry }),
        el("td", { textContent: t.stop }),
        el("td", {}, t.exit ? [el("span", { textContent: t.exit })] : [closeIn, closeBtn]),
        el("td", { textContent: r }),
        el("td", {}, [del]),
      ]);
    });
    const table = rows.length
      ? el("table", {}, [
          el("thead", {}, [el("tr", {}, ["التاريخ", "الرمز", "الدخول", "الوقف", "الخروج", "النتيجة", ""].map((t) => el("th", { textContent: t })))]),
          el("tbody", {}, rows),
        ])
      : el("div", { className: "note", textContent: "لا توجد صفقات. سجّل كل صفقة ورقية قبل ما تدخل بفلوس." });
    box.replaceChildren(el("h3", { textContent: "📓 سجل صفقاتي" }), el("div", { className: "row" }, [sym, entry, stop, exit, add]), stats, table);
  }

  // ---------- المتابعة على الورق ----------
  const paperBox = el("div", { className: "card", id: "sPaper" });
  sPanel.prepend(paperBox);
  async function paintPaper() {
    const names = { basket: "المحفظة المتساوية", momentum10: "الزخم (أفضل 10)", spy: "السوق (SPY)" };
    paperBox.replaceChildren(el("h3", { textContent: "📒 المتابعة على الورق (ليست توصية)" }));
    try {
      const res = await fetch("./paper_state.json?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) throw new Error();
      const paperData = await res.json();
      const hist = paperData.history || [];
      if (!hist.length) {
        paperBox.append(el("div", { className: "note", textContent: "المتابعة ما بدأت بعد. شغّل Paper tracker من Actions." }));
        return;
      }
      const first = hist[0], last = hist[hist.length - 1];
      const summary = Object.keys(names).map((k) => {
        const change = ((last[k] / first[k] - 1) * 100).toFixed(2);
        return `${names[k]}: ${change >= 0 ? "+" : ""}${change}%`;
      });
      paperBox.append(el("div", { textContent: summary.join("  |  ") }));
      paperBox.append(el("div", { className: "note", textContent: `من ${first.date} إلى ${last.date} (${hist.length} تحديث)` }));

      const table = document.createElement("table");
      table.innerHTML = `<thead><tr><th>التاريخ</th><th>متساوية</th><th>زخم</th><th>سوق</th></tr></thead><tbody>`
        + hist.slice(-12).map((r) => `<tr><td>${r.date}</td><td>${typeof r.basket === "number" ? r.basket.toFixed(0) : r.basket}</td><td>${typeof r.momentum10 === "number" ? r.momentum10.toFixed(0) : r.momentum10}</td><td>${typeof r.spy === "number" ? r.spy.toFixed(0) : r.spy}</td></tr>`).join("")
        + `</tbody>`;
      paperBox.append(table);

      const picks = last.momentum_picks || [];
      if (picks.length) {
        paperBox.append(el("div", { className: "note", textContent: "أفضل 10 بالزخم حالياً (للمراقبة):" }));
        const row = el("div", { className: "row" });
        picks.forEach((sym) => {
          const b = el("button", {
            className: "sym-btn",
            textContent: sym,
            onclick: () => {
              if (state.market !== "US") setMarket("US");
              selectPriceChart("US", sym);
              sChart?.scrollIntoView({ behavior: "smooth" });
            },
          });
          row.append(b);
        });
        paperBox.append(row);
      }
      paperBox.append(el("div", { className: "note", textContent: "هذي متابعة وليست توصية. الأرقام تتأثر بتحيز البقاء، والقرار بعد سجل سنة أو أكثر." }));
    } catch {
      paperBox.append(el("div", { className: "note", textContent: "تعذر قراءة ملف المتابعة (paper_state.json)." }));
    }
  }
  paintPaper();
  setInterval(paintPaper, 3600000);

  // ---------- إشارات الاستنفاد الصاعد ----------
  const exhBox = el("div", { className: "card", id: "sExh" });
  sPanel.prepend(exhBox);
  const statusAr = { pending: "بانتظار الدخول", open: "مفتوحة", closed: "مغلقة", cancelled: "ملغاة", expired: "منتهية" };
  const statusRankMap = { pending: 0, open: 1, closed: 2, expired: 3, cancelled: 4 };
  let exhSort = localStorage.getItem(STORAGE.exhSort) || "status";
  let exhFilter = localStorage.getItem(STORAGE.exhFilter) || "all";
  let exhData = null;

  function renderExh() {
    exhBox.replaceChildren(el("h3", { textContent: "⚡ إشارات الاستنفاد الصاعد (تطابق الشروط، ليست توصية)" }));
    if (!exhData) return;
    const all = (exhData.signals || []).filter((s) => (state.market === "SA") === String(s.symbol).endsWith(".SR"));
    if (!all.length) {
      exhBox.append(el("div", { className: "note", textContent: state.market === "SA" ? "لا توجد إشارات سعودية مسجلة بعد." : "لا توجد إشارات أمريكية مسجلة بعد." }));
      return;
    }
    const active = all.filter((s) => s.status === "pending" || s.status === "open");
    exhBox.append(el("div", { textContent: `مفتوحة أو بانتظار الدخول: ${active.length} | إجمالي المسجل: ${all.length}` }));

    const barEl = el("div", { className: "row" });
    barEl.style.margin = "6px 0";
    const sort = document.createElement("select");
    [["status", "ترتيب: الحالة"], ["time", "ترتيب: الأحدث"], ["frame", "ترتيب: الفريم"], ["symbol", "ترتيب: السهم"]]
      .forEach(([v, t]) => sort.add(new Option(t, v)));
    sort.value = exhSort;
    sort.onchange = () => { exhSort = sort.value; localStorage.setItem(STORAGE.exhSort, exhSort); renderExh(); };

    const filter = document.createElement("select");
    [["all", "كل الحالات"], ["pending", "بانتظار الدخول"], ["open", "مفتوحة"], ["closed", "مغلقة"], ["expired", "منتهية"], ["cancelled", "ملغاة"]]
      .forEach(([v, t]) => filter.add(new Option(t, v)));
    filter.value = exhFilter;
    filter.onchange = () => { exhFilter = filter.value; localStorage.setItem(STORAGE.exhFilter, exhFilter); renderExh(); };
    barEl.append(sort, filter);
    exhBox.append(barEl);

    const cmp = {
      status: (a, b) => (statusRankMap[a.status] ?? 9) - (statusRankMap[b.status] ?? 9) || (b.time > a.time ? 1 : -1),
      time: (a, b) => (b.time > a.time ? 1 : -1),
      frame: (a, b) => String(a.frame).localeCompare(String(b.frame)) || (b.time > a.time ? 1 : -1),
      symbol: (a, b) => String(a.symbol).localeCompare(String(b.symbol)),
    };
    const sigs = all.filter((s) => exhFilter === "all" || s.status === exhFilter).sort(cmp[exhSort] || cmp.status);
    if (!sigs.length) {
      exhBox.append(el("div", { className: "note", textContent: "لا توجد إشارات بهذه الحالة." }));
      return;
    }

    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    ["الفريم", "الوقت", "السهم", "الدخول", "الوقف", "الهدف", "الحالة", "النتيجة %"].forEach((t) => headRow.append(el("th", { textContent: t })));
    thead.append(headRow);
    const tbody = document.createElement("tbody");
    sigs.slice(0, 60).forEach((s) => {
      const tr = document.createElement("tr");
      if (s.status === "pending" || s.status === "open") tr.style.background = "rgba(34,197,94,0.12)";
      const symBtn = el("button", {
        className: "sym-btn",
        textContent: s.symbol,
        onclick: () => {
          selectPriceChart(state.market, s.symbol);
          sChart?.scrollIntoView({ behavior: "smooth" });
        },
      });
      const symCell = document.createElement("td");
      symCell.append(symBtn, el("span", { className: "company", textContent: " " + stockLabel({ symbol: s.symbol, name: "" }, state.market) }));
      [s.frame || "", s.time || "", symCell, s.entry ?? "", s.stop ?? "", s.target ?? "", statusAr[s.status] || s.status || "", s.result_pct ?? "—"]
        .forEach((v) => tr.append(v instanceof Node ? v : el("td", { textContent: v })));
      tbody.append(tr);
    });
    table.append(thead, tbody);
    exhBox.append(table);
    exhBox.append(el("div", {
      className: "note",
      textContent: "الإشارة تعني أن الشروط انطبقت على الشمعة المكتملة، وليست أمر شراء. الدخول فقط إذا ارتفع السعر فوق نقطة الدخول، ولا تدخل بفلوس قبل ما يكتمل السجل (30 صفقة مغلقة لكل فريم). هذي متابعة وليست توصية.",
    }));
  }

  async function loadExh() {
    try {
      const res = await fetch("./paper_signals.json?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) throw new Error();
      exhData = await res.json();
    } catch {
      exhData = null;
      exhBox.replaceChildren(el("h3", { textContent: "⚡ إشارات الاستنفاد الصاعد" }), el("div", { className: "note", textContent: "تعذر قراءة سجل الإشارات (paper_signals.json)." }));
      return;
    }
    renderExh();
  }
  window.refreshExh = renderExh;
  loadExh();
  setInterval(loadExh, 300000);

  // ---------- تجميع الكروت في عمود يمين + تكبير كل كرت ----------
  const col = document.createElement("div");
  col.id = "sCol";
  [...sPanel.children].forEach((ch) => { if (ch !== sChart) col.append(ch); });
  sPanel.append(col);

  const savedZoom = readJson(STORAGE.cardZoom, {});
  [...col.querySelectorAll(":scope > .card")].forEach((card, idx) => {
    const key = card.id || ("card" + idx);
    let z = Number(savedZoom[key]) || 1;
    const zoomBar = document.createElement("div");
    zoomBar.style.cssText = "display:flex;gap:4px;align-items:center;justify-content:flex-end;margin:0 0 4px";
    const zLabel = el("span", { textContent: Math.round(z * 100) + "%" });
    zLabel.style.cssText = "font-size:11px;color:var(--muted)";
    const mk = (text, delta) => el("button", {
      textContent: text,
      onclick: () => {
        z = Math.min(1.6, Math.max(0.5, Number((z + delta).toFixed(2))));
        card.style.zoom = z;
        zLabel.textContent = Math.round(z * 100) + "%";
        savedZoom[key] = z;
        writeJson(STORAGE.cardZoom, savedZoom);
      },
    });
    zoomBar.append(zLabel, mk("−", -0.1), mk("+", 0.1));
    card.style.zoom = z;
    card.before(zoomBar);
  });

  // ---------- ربط الجدول والسوق والشارت ----------
  const baseRenderTable = renderTable;
  renderTable = (items) => {
    baseRenderTable(items);
    document.querySelectorAll("#signalsBody tr").forEach((tr) => {
      const btn = tr.querySelector(".sym-btn");
      if (!btn) return;
      const item = findStockInPayload(state.market, btn.textContent);
      const company = el("span", { className: "company", textContent: item ? stockLabel(item, state.market) : (item?.name || "") });
      btn.after(company);
      if (item?.mtf) {
        const tag = el("span", {
          className: "company",
          textContent: FRAME_NAMES.filter(([k]) => ui.pickedFrames.includes(k))
            .map(([k, t]) => `${t}${item.mtf[k] ? (item.mtf[k].ok ? "✓" : "✗") : "؟"}`).join(" "),
        });
        tag.style.color = aligned(item) ? "#4ade80" : "#94a3b8";
        btn.parentElement.append(tag);
      }
      if (item?.quant != null) {
        const qTag = el("span", { className: "company", textContent: "كمي " + item.quant });
        qTag.style.color = item.quant >= 90 ? "#c084fc" : "#94a3b8";
        btn.parentElement.append(qTag);
      }
    });
  };

  const baseSelectChart = selectPriceChart;
  selectPriceChart = (market, symbol) => {
    baseSelectChart(market, symbol);
    if (window.innerWidth <= 760) dockedChartPanel?.scrollIntoView({ behavior: "smooth" });
  };

  const baseSetMarket = setMarket;
  setMarket = (market) => {
    baseSetMarket(market);
    renderExh();
    const first = getFilteredItems()[0];
    if (!first) return;
    state.pinnedChart = { market, symbol: first.symbol };
    saveState();
    renderAll();
    renderPinnedChart();
  };

  const baseRenderAll = renderAll;
  renderAll = () => {
    baseRenderAll();
    paintStatus();
    paintTop();
    paintJournal();
  };


  // ---------- التحديث اللحظي البديل للسوق السعودي (Polling) ----------
  let saLiveOn = localStorage.getItem("turkiSaLive") === "1";
  let saLiveTimer = null;
  let saCountdown = 15;

  const saLiveBtn = document.createElement("button");
  saLiveBtn.id = "saLiveBtn";
  saLiveBtn.style.cssText = "font-size:12px;padding:4px 10px";
  const updateSaBtn = () => {
    saLiveBtn.textContent = saLiveOn
      ? `🟢 لحظي السعودي (${saCountdown}ث)`
      : "⚪ لحظي السعودي (متوقف)";
    saLiveBtn.classList.toggle("active", saLiveOn);
  };
  updateSaBtn();

  async function refreshSaLive() {
    if (state.market !== "SA") return;
    try {
      const res = await fetch("./signals.json?t=" + Date.now(), { cache: "no-store" });
      if (!res.ok) return;
      const fresh = await res.json();
      if (!fresh?.markets?.SA?.items) return;
      payloadData.markets.SA = fresh.markets.SA;

      // تحديث الأسعار في الجدول دون كسر التمرير
      document.querySelectorAll("#signalsBody tr").forEach((row) => {
        const sym = row.querySelector(".sym-btn")?.textContent;
        const item = sym && findStockInPayload("SA", sym);
        if (!item) return;
        const pBtn = row.querySelector(".price-btn");
        if (pBtn) pBtn.textContent = item.price;
        const ch = row.children[2];
        if (ch) {
          ch.textContent = (item.change_pct >= 0 ? "+" : "") + item.change_pct + "%";
          ch.className = item.change_pct >= 0 ? "pos" : "neg";
        }
      });

      // تحديث الشارت المفتوح إن كان سهم سعودي
      if (state.pinnedChart?.market === "SA") {
        renderPinnedChart();
      }
      alertNew();
    } catch {}
  }

  function startSaLiveLoop() {
    if (saLiveTimer) clearInterval(saLiveTimer);
    if (!saLiveOn) {
      updateSaBtn();
      return;
    }
    saCountdown = 15;
    updateSaBtn();
    saLiveTimer = setInterval(() => {
      if (state.market !== "SA") return;
      saCountdown--;
      if (saCountdown <= 0) {
        saCountdown = 15;
        refreshSaLive();
      }
      updateSaBtn();
    }, 1000);
  }

  saLiveBtn.onclick = () => {
    saLiveOn = !saLiveOn;
    try { localStorage.setItem("turkiSaLive", saLiveOn ? "1" : "0"); } catch {}
    startSaLiveLoop();
    if (saLiveOn) refreshSaLive();
  };

  topBarControls?.append(saLiveBtn);
  if (saLiveOn) startSaLiveLoop();

  renderAll();
})();
