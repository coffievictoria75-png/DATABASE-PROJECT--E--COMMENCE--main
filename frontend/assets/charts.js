/* Small dependency-free SVG chart helpers (no CDN needed, works offline).
   Every function draws into a container element and returns nothing.
   Hover over any mark to see its exact value (native <title> tooltip). */
const Charts = (() => {
  const NS = "http://www.w3.org/2000/svg";
  let W = 760;                      // set from the container width on every draw, so 1 SVG unit = 1 screen pixel
  const H = 300, M = { l: 80, r: 24, t: 28, b: 64 };
  const PALETTE = ["#1f6f8b", "#c2410c", "#b7791f", "#5b7f2b", "#7a4a8c", "#2f5d9e", "#b3382c", "#64707d"];
  const GRID = "#c9d0dc";
  const STATUS_COLORS = { Delivered: "#2e7d4f", Shipped: "#2f5d9e", Paid: "#1f6f8b", Pending: "#b7791f", Cancelled: "#b3382c", Returned: "#64707d" };

  const el = (tag, attrs = {}, text) => {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const tip = (node, text) => { node.append(el("title", {}, text)); return node; };

  const compact = (v) => {
    const a = Math.abs(v);
    if (a >= 1e6) return (v / 1e6).toFixed(1).replace(/\.0$/, "") + "M";
    if (a >= 1e3) return (v / 1e3).toFixed(a >= 1e4 ? 0 : 1).replace(/\.0$/, "") + "k";
    return Number.isInteger(v) ? String(v) : v.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
  };

  function niceScale(min, max, count = 4) {
    if (min === max) { max = min + 1; }
    const span = max - min;
    const raw = span / count;
    const pow = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * pow).find((s) => s >= raw);
    const lo = Math.floor(min / step) * step;
    const hi = Math.ceil(max / step) * step;
    const ticks = [];
    for (let t = lo; t <= hi + step / 2; t += step) ticks.push(+t.toFixed(10));
    return { lo, hi, ticks };
  }

  function frame(container, label, height = H) {
    container.replaceChildren();
    W = Math.max(320, Math.round(container.clientWidth || 760));
    const svg = el("svg", { viewBox: `0 0 ${W} ${height}`, role: "img", "aria-label": label || "Chart", class: "chart-svg" });
    container.append(svg);
    return svg;
  }

  function axes(svg, xs, ys, opts = {}) {
    const pw = W - M.l - M.r, ph = H - M.t - M.b;
    const fx = opts.xFormat || compact, fy = opts.yFormat || compact;
    for (const t of ys.ticks) {
      const y = M.t + ph - ph * (t - ys.lo) / (ys.hi - ys.lo);
      svg.append(el("line", { x1: M.l, x2: W - M.r, y1: y, y2: y, stroke: GRID }),
        el("text", { x: M.l - 10, y: y + 5, "text-anchor": "end", class: "chart-tick" }, fy(t)));
    }
    if (xs.ticks) {
      for (const t of xs.ticks) {
        const x = M.l + pw * (t - xs.lo) / (xs.hi - xs.lo);
        svg.append(el("text", { x, y: H - M.b + 24, "text-anchor": "middle", class: "chart-tick" }, fx(t)));
      }
    }
    if (opts.xTitle) svg.append(el("text", { x: M.l + pw / 2, y: H - 8, "text-anchor": "middle", class: "chart-axis-title" }, opts.xTitle));
    if (opts.yTitle) svg.append(el("text", { x: 16, y: M.t + ph / 2, "text-anchor": "middle", class: "chart-axis-title", transform: `rotate(-90 16 ${M.t + ph / 2})` }, opts.yTitle));
  }

  function legend(svg, items) {
    let x = M.l;
    for (const [name, color, dashed] of items) {
      svg.append(el("line", { x1: x, x2: x + 22, y1: 9, y2: 9, stroke: color, "stroke-width": 3.5, "stroke-dasharray": dashed ? "6 4" : "" }),
        el("text", { x: x + 28, y: 14, class: "chart-tick" }, name));
      x += 48 + name.length * 8.8;
    }
  }

  /** Category line chart. series: [{name, values:[n|null], color?, dashed?, dots?}], band:{low:[], high:[]} */
  function line(container, { labels, series, band, yFormat, yTitle, label }) {
    const svg = frame(container, label);
    const all = series.flatMap((s) => s.values).concat(band ? band.low.concat(band.high) : []).filter((v) => v !== null && v !== undefined);
    const ys = niceScale(Math.min(0, ...all), Math.max(...all));
    const pw = W - M.l - M.r, ph = H - M.t - M.b;
    const X = (i) => M.l + (labels.length < 2 ? pw / 2 : pw * i / (labels.length - 1));
    const Y = (v) => M.t + ph - ph * (v - ys.lo) / (ys.hi - ys.lo);
    axes(svg, {}, ys, { yFormat, yTitle });
    const step = Math.ceil(labels.length / Math.max(2, Math.floor(pw / 96)));
    labels.forEach((l, i) => { if (i % step === 0) svg.append(el("text", { x: X(i), y: H - M.b + 24, "text-anchor": "middle", class: "chart-tick" }, l)); });
    if (band) {
      const idx = band.low.map((v, i) => (v === null ? null : i)).filter((i) => i !== null);
      const d = idx.map((i, n) => `${n ? "L" : "M"}${X(i)},${Y(band.high[i])}`).join(" ") + " " +
        idx.slice().reverse().map((i) => `L${X(i)},${Y(band.low[i])}`).join(" ") + " Z";
      svg.append(el("path", { d, fill: PALETTE[2], opacity: .2 }));
    }
    series.forEach((s, k) => {
      const color = s.color || PALETTE[k % PALETTE.length];
      const pts = s.values.map((v, i) => (v === null || v === undefined ? null : [X(i), Y(v), i, v])).filter(Boolean);
      if (!pts.length) return;
      if (k === 0 && series.length === 1) {
        svg.append(el("path", { d: `M${pts[0][0]},${Y(ys.lo)} ` + pts.map((p) => `L${p[0]},${p[1]}`).join(" ") + ` L${pts[pts.length - 1][0]},${Y(ys.lo)} Z`, fill: color, opacity: .1 }));
      }
      svg.append(el("polyline", { points: pts.map((p) => `${p[0]},${p[1]}`).join(" "), fill: "none", stroke: color, "stroke-width": 3.2, "stroke-linejoin": "round", "stroke-linecap": "round", "stroke-dasharray": s.dashed ? "7 6" : "" }));
      if (s.dots !== false) for (const p of pts) svg.append(tip(el("circle", { cx: p[0], cy: p[1], r: 4.6, fill: "#fff", stroke: color, "stroke-width": 2.6 }), `${labels[p[2]]} · ${s.name}: ${(yFormat || compact)(p[3])}`));
    });
    if (series.length > 1 || band) legend(svg, series.map((s, k) => [s.name, s.color || PALETTE[k % PALETTE.length], s.dashed]).concat(band ? [["95% band", PALETTE[2]]] : []));
  }

  /** Vertical or horizontal bars. values: [n]; colors optional per bar. */
  function bars(container, { labels, values, color = PALETTE[0], colors, horizontal, yFormat, yTitle, xTitle, label }) {
    const fmt = yFormat || compact;
    if (horizontal) {
      const rh = 34, top = 8, height = Math.max(H, top + labels.length * rh + 8);
      const svg = frame(container, label, height);
      const longest = Math.max(...labels.map((l) => l.length)) * 8.8 + 20, left = Math.round(Math.min(longest, W * 0.55, 300)), right = 76, maxChars = Math.floor((left - 14) / 8.8);
      const max = Math.max(...values, 1);
      labels.forEach((l, i) => {
        const y = top + i * rh, w = (values[i] / max) * (W - left - right);
        svg.append(el("text", { x: left - 12, y: y + rh * .66, "text-anchor": "end", class: "chart-tick" }, l.length > maxChars ? l.slice(0, maxChars - 1) + "…" : l),
          tip(el("rect", { x: left, y: y + 5, width: Math.max(2, w), height: rh - 12, rx: 4, fill: colors ? colors[i] : color }), `${l}: ${fmt(values[i])}`),
          el("text", { x: left + w + 10, y: y + rh * .66, class: "chart-tick" }, fmt(values[i])));
      });
      return;
    }
    const svg = frame(container, label);
    const ys = niceScale(0, Math.max(...values, 1));
    const pw = W - M.l - M.r, ph = H - M.t - M.b, slot = pw / labels.length;
    axes(svg, {}, ys, { yFormat, yTitle, xTitle });
    const step = Math.ceil(labels.length / Math.max(2, Math.floor(pw / 96)));
    labels.forEach((l, i) => {
      const h = ph * (values[i] - ys.lo) / (ys.hi - ys.lo), x = M.l + slot * i + slot * .14;
      svg.append(tip(el("rect", { x, y: M.t + ph - h, width: slot * .72, height: Math.max(h, 0), rx: 3, fill: colors ? colors[i] : color }), `${l}: ${fmt(values[i])}`));
      if (i % step === 0) svg.append(el("text", { x: M.l + slot * (i + .5), y: H - M.b + 22, "text-anchor": "middle", class: "chart-tick" }, l));
    });
  }

  /** Scatter plot with optional least-squares line. points: [{x,y,label}] */
  function scatter(container, { points, xTitle, yTitle, xFormat, yFormat, fit = true, label }) {
    const svg = frame(container, label);
    const xs = niceScale(Math.min(...points.map((p) => p.x)), Math.max(...points.map((p) => p.x)));
    const ys = niceScale(Math.min(0, ...points.map((p) => p.y)), Math.max(...points.map((p) => p.y)));
    const pw = W - M.l - M.r, ph = H - M.t - M.b;
    const X = (v) => M.l + pw * (v - xs.lo) / (xs.hi - xs.lo), Y = (v) => M.t + ph - ph * (v - ys.lo) / (ys.hi - ys.lo);
    axes(svg, xs, ys, { xFormat, yFormat, xTitle, yTitle });
    if (fit && points.length > 2) {
      const n = points.length, mx = points.reduce((a, p) => a + p.x, 0) / n, my = points.reduce((a, p) => a + p.y, 0) / n;
      const sxx = points.reduce((a, p) => a + (p.x - mx) ** 2, 0), sxy = points.reduce((a, p) => a + (p.x - mx) * (p.y - my), 0);
      if (sxx > 0) {
        const b = sxy / sxx, a = my - b * mx;
        svg.append(el("line", { x1: X(xs.lo), y1: Y(a + b * xs.lo), x2: X(xs.hi), y2: Y(a + b * xs.hi), stroke: PALETTE[1], "stroke-width": 2.8, "stroke-dasharray": "7 6" }));
      }
    }
    for (const p of points) svg.append(tip(el("circle", { cx: X(p.x), cy: Y(p.y), r: 6.5, fill: PALETTE[0], opacity: .75, stroke: "#fff", "stroke-width": 1.5 }), `${p.label}: (${(xFormat || compact)(p.x)}, ${(yFormat || compact)(p.y)})`));
  }

  /** Doughnut with legend. colors can be an array or a {label: color} map. */
  function doughnut(container, { labels, values, centerLabel, colors = PALETTE, label }) {
    const avail = Math.max(320, Math.round(container.clientWidth || 760));
    const wide = avail >= 420;
    const rowH = 40;
    const height = wide ? Math.max(300, labels.length * rowH + 40) : 300 + labels.length * rowH + 10;
    const svg = frame(container, label, height);
    const pick = (i) => (Array.isArray(colors) ? colors[i % colors.length] : colors[labels[i]] || PALETTE[i % PALETTE.length]);
    const total = values.reduce((a, b) => a + b, 0) || 1;
    const r = avail >= 600 ? 98 : avail >= 520 ? 84 : 74, c = 2 * Math.PI * r;
    const cx = wide ? Math.max(r + 28, W * 0.22) : W / 2, cy = 150;
    const legendX = wide ? cx + r + (avail < 520 ? 28 : 40) : Math.max(24, W / 2 - 150);
    const legendTop = wide ? (height - labels.length * rowH) / 2 : 316;
    let offset = 0;
    values.forEach((v, i) => {
      const len = c * v / total;
      svg.append(tip(el("circle", { cx, cy, r, fill: "none", stroke: pick(i), "stroke-width": 34, "stroke-dasharray": `${len} ${c - len}`, "stroke-dashoffset": -offset, transform: `rotate(-90 ${cx} ${cy})` }), `${labels[i]}: ${v} (${(100 * v / total).toFixed(1)}%)`));
      offset += len;
      const y = legendTop + i * rowH + 20;
      svg.append(el("rect", { x: legendX, y: y - 14, width: 16, height: 16, rx: 4, fill: pick(i) }),
        el("text", { x: legendX + 26, y, class: "chart-tick" }, `${labels[i]}: ${v} (${(100 * v / total).toFixed(0)}%)`));
    });
    svg.append(el("text", { x: cx, y: cy + 4, "text-anchor": "middle", class: "chart-center-value" }, compact(total)),
      el("text", { x: cx, y: cy + 26, "text-anchor": "middle", class: "chart-center-label" }, centerLabel || ""));
  }

  // Redraw on resize or browser zoom so the text stays 1:1 with the screen.
  const redrawable = (fn) => (container, opts) => {
    container._redraw = () => fn(container, opts);
    container._drawnWidth = container.clientWidth;
    fn(container, opts);
  };
  let timer;
  window.addEventListener("resize", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      document.querySelectorAll(".chart-box").forEach((box) => {
        if (box._redraw && box.clientWidth && Math.abs(box.clientWidth - box._drawnWidth) > 8) { box._drawnWidth = box.clientWidth; box._redraw(); }
      });
    }, 150);
  });

  return { line: redrawable(line), bars: redrawable(bars), scatter: redrawable(scatter), doughnut: redrawable(doughnut), PALETTE, STATUS_COLORS };
})();
