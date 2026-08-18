/* UrbanPulse dashboard — vanilla JS, no build step. Talks to the FastAPI backend. */
(() => {
  "use strict";

  const $ = (id) => document.getElementById(id);
  let ZONES = [];
  let METRIC = "trip_count";
  let SELECTED = null;
  let lastAlerts = [];

  /* ---------- helpers ---------- */
  const fmt = (v, d = 1) => (v === null || v === undefined || isNaN(v)) ? "—" : Number(v).toFixed(d);
  async function api(path, opts) {
    const resp = await fetch(path, opts);
    if (!resp.ok) throw new Error(`${path} -> ${resp.status}`);
    return resp.json();
  }

  /* ---------- map ---------- */
  function project(lat, lon) {
    // NYC bounding box -> SVG viewbox 0..100 (lon -> x, lat -> y inverted)
    const lonMin = -74.30, lonMax = -73.68, latMin = 40.48, latMax = 40.93;
    const x = ((lon - lonMin) / (lonMax - lonMin)) * 100;
    const y = (1 - (lat - latMin) / (latMax - latMin)) * 100;
    return [x, y];
  }

  function metricRange(zones, metric) {
    const vals = zones.map((z) => z[metric]).filter((v) => v !== undefined);
    if (!vals.length) return [0, 1];
    return [Math.min(...vals), Math.max(...vals)];
  }

  function colorFor(value, lo, hi) {
    if (value === undefined || value === null) return "#333c49";
    const t = hi > lo ? (value - lo) / (hi - lo) : 0.5;
    // blue -> yellow -> red
    const r = Math.round(60 + t * 195);
    const g = Math.round(140 + (0.5 - Math.abs(t - 0.5)) * 160);
    const b = Math.round(220 - t * 180);
    return `rgb(${r},${g},${b})`;
  }

  function renderMap() {
    const svg = $("map");
    svg.innerHTML = "";
    const [lo, hi] = metricRange(ZONES, METRIC);
    for (const z of ZONES) {
      const [x, y] = project(z.lat, z.lon);
      const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
      const hub = z.hub_score || 0.3;
      c.setAttribute("cx", x.toFixed(2));
      c.setAttribute("cy", y.toFixed(2));
      c.setAttribute("r", (1.2 + hub * 2.2).toFixed(2));
      c.setAttribute("class", "zone-dot" + (z.zone_id === SELECTED ? " selected" : ""));
      c.setAttribute("fill", colorFor(z[METRIC], lo, hi));
      c.addEventListener("click", () => selectZone(z.zone_id));
      const t = document.createElementNS("http://www.w3.org/2000/svg", "title");
      t.textContent = `${z.name} (${z.zone_id}) — ${METRIC}: ${fmt(z[METRIC])}`;
      c.appendChild(t);
      svg.appendChild(c);
    }
    renderLegend(lo, hi);
  }

  function renderLegend(lo, hi) {
    const legend = $("legend");
    legend.innerHTML = "";
    for (const t of [0, 0.25, 0.5, 0.75, 1]) {
      const val = lo + t * (hi - lo);
      const span = document.createElement("span");
      span.innerHTML = `<span class="swatch" style="background:${colorFor(val, lo, hi)}"></span>${fmt(val, 0)}`;
      legend.appendChild(span);
    }
    const label = document.createElement("span");
    label.textContent = METRIC === "trip_count" ? "trips/hour" : "µg/m³";
    legend.appendChild(label);
  }

  /* ---------- zone detail ---------- */
  function drawHistory(rows) {
    const canvas = $("history-chart");
    const ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height, pad = 30;
    ctx.clearRect(0, 0, W, H);
    if (!rows.length) return;
    const trips = rows.map((r) => r.trip_count);
    const pm = rows.map((r) => r.pm25_mean);
    const maxT = Math.max(...trips, 1);
    const maxP = Math.max(...pm.filter((v) => v != null), 1);
    const x = (i) => pad + (i / Math.max(rows.length - 1, 1)) * (W - pad * 2);
    const yT = (v) => H - pad - (v / maxT) * (H - pad * 2);
    const yP = (v) => H - pad - (v / maxP) * (H - pad * 2);

    // axes
    ctx.strokeStyle = "#2b3342"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad, pad); ctx.lineTo(pad, H - pad); ctx.lineTo(W - pad, H - pad); ctx.stroke();

    // trips (area)
    ctx.beginPath();
    ctx.moveTo(x(0), H - pad);
    trips.forEach((v, i) => ctx.lineTo(x(i), yT(v)));
    ctx.lineTo(x(trips.length - 1), H - pad);
    ctx.closePath();
    ctx.fillStyle = "rgba(76,201,240,0.18)"; ctx.fill();
    ctx.strokeStyle = "#4cc9f0"; ctx.lineWidth = 1.6;
    ctx.beginPath(); trips.forEach((v, i) => i ? ctx.lineTo(x(i), yT(v)) : ctx.moveTo(x(i), yT(v))); ctx.stroke();

    // pm2.5 (line)
    ctx.strokeStyle = "#d29922"; ctx.lineWidth = 1.4;
    ctx.beginPath();
    pm.forEach((v, i) => v == null ? null : (i ? ctx.lineTo(x(i), yP(v)) : ctx.moveTo(x(i), yP(v))));
    ctx.stroke();

    // labels
    ctx.fillStyle = "#8b96a5"; ctx.font = "10px sans-serif";
    ctx.fillText("trips/h", pad + 4, pad + 8);
    ctx.fillStyle = "#4cc9f0"; ctx.fillRect(pad + 50, pad + 1, 10, 3);
    ctx.fillStyle = "#d29922"; ctx.fillRect(pad + 90, pad + 1, 10, 3);
    ctx.fillStyle = "#8b96a5";
    ctx.fillText("pm25", pad + 104, pad + 8);
  }

  async function selectZone(zoneId) {
    SELECTED = zoneId;
    renderMap();
    const zone = ZONES.find((z) => z.zone_id === zoneId);
    $("zone-title").textContent = zone ? `${zone.name} (${zoneId})` : zoneId;
    $("zone-meta").textContent = zone
      ? `${zone.borough} · ${zone.profile} · hub score ${fmt(zone.hub_score, 2)} · trips ${fmt(zone.trip_count, 0)}/h · PM2.5 ${fmt(zone.pm25_mean)}`
      : "";
    try {
      const hist = await api(`/api/zones/${zoneId}/history?hours=48`);
      drawHistory(hist);
    } catch (e) { $("zone-meta").textContent = "No history available."; }
    try {
      const fc = await api(`/api/zones/${zoneId}/forecast?horizon=y_h1`);
      $("forecast-box").innerHTML =
        `Forecast next hour (1h): <b style="color:var(--accent)">${fmt(fc.forecast_trip_count)}</b> trips ` +
        `<span class="muted">(interval ${fmt(fc.interval[0])}–${fmt(fc.interval[1])}, ${fc.model_backend})</span>`;
    } catch (e) { $("forecast-box").textContent = "No forecast model registered yet — run scripts/train_models.py."; }
    $("btn-decide").disabled = false;
    $("decision-box").innerHTML = "";
  }

  /* ---------- alerts ---------- */
  function renderAlerts() {
    const list = $("alert-list");
    list.innerHTML = "";
    $("alert-count").textContent = lastAlerts.length;
    for (const a of lastAlerts) {
      const li = document.createElement("li");
      li.dataset.severity = a.severity || "low";
      li.innerHTML = `<div class="alert-title">${a.severity?.toUpperCase()} · ${a.zone_id}</div>
        <div class="alert-sub">${a.start_utc} → ${a.end_utc} · score ${fmt(a.peak_score, 2)} · ${a.reason || "multivariate outlier"}</div>`;
      list.appendChild(li);
    }
  }

  function loadAlerts() {
    api("/api/alerts?limit=30").then((data) => {
      const existing = new Set(lastAlerts.map((a) => a.alert_id));
      for (const a of data.alerts || []) {
        if (!existing.has(a.alert_id)) lastAlerts.unshift(a);
      }
      lastAlerts = lastAlerts.slice(0, 50);
      renderAlerts();
    }).catch(() => {});
  }

  function connectWebSocket() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws/alerts`);
    ws.onopen = () => { $("ws-state").textContent = "live"; $("conn-dot").classList.add("live"); };
    ws.onclose = () => { $("ws-state").textContent = "reconnecting…"; $("conn-dot").classList.remove("live");
      setTimeout(connectWebSocket, 4000); };
    ws.onerror = () => ws.close();
    ws.onmessage = (ev) => {
      try {
        const alert = JSON.parse(ev.data);
        if (!lastAlerts.some((a) => a.alert_id === alert.alert_id)) {
          lastAlerts.unshift(alert);
          lastAlerts = lastAlerts.slice(0, 50);
          renderAlerts();
        }
      } catch (_) {}
    };
  }

  /* ---------- models / drift / status ---------- */
  async function loadOps() {
    try {
      const m = await api("/api/metrics/forecasting");
      const tbody = document.querySelector("#model-table tbody");
      tbody.innerHTML = "";
      for (const [name, info] of Object.entries(m.models || {})) {
        const tr = document.createElement("tr");
        const mae = info.metrics?.mae;
        const cov = info.metrics?.interval_coverage;
        tr.innerHTML = `<td>${name}</td><td>${info.stage}</td><td>${fmt(mae, 2)}</td><td>${cov != null ? (cov * 100).toFixed(0) + "%" : "—"}</td>`;
        tbody.appendChild(tr);
      }
      if (!tbody.children.length) tbody.innerHTML = `<tr><td colspan="4" class="muted">No models yet — run training.</td></tr>`;
    } catch (_) {}
    try {
      const d = await api("/api/drift");
      $("drift-box").innerHTML = d.n_drifted
        ? `<span class="status-bad">⚠ ${d.n_drifted} feature(s) drifting: ${d.drifted_features.join(", ")}</span>`
        : `<span class="status-ok">✓ No feature drift detected (${d.n_features} features checked)</span>`;
    } catch (_) { $("drift-box").textContent = "Drift report not available yet."; }
    try {
      const s = await api("/api/status");
      if (s.error) { $("status-box").textContent = "Pipeline: not run yet."; return; }
      const q = s.quality || {};
      const ok = Object.values(q).every((x) => x.ok);
      $("status-box").innerHTML =
        `Pipeline ${s.generated_at_utc || "?"} · sources: ${Object.entries(s.sources || {}).map(([k, v]) => `${k}=${v}`).join(", ")} · ` +
        `quality <span class="${ok ? "status-ok" : "status-bad"}">${ok ? "PASS" : "FAIL"}</span>`;
      $("footer-status").textContent = `UrbanPulse · city=${s.city} · period ${s.period?.start} +${s.period?.days}d`;
    } catch (_) { $("status-box").textContent = "Pipeline: not run yet."; }
  }

  /* ---------- copilot ---------- */
  function copilotMsg(who, text, cites) {
    const log = $("copilot-log");
    const div = document.createElement("div");
    div.className = `msg ${who}`;
    div.innerHTML = `<div class="who">${who === "user" ? "you" : "copilot"}</div><div class="body"></div>`;
    div.querySelector(".body").textContent = text;
    if (cites && cites.length) {
      const c = document.createElement("div");
      c.className = "cites";
      c.textContent = "sources: " + cites.map((x) => `${x.doc} § ${x.section}`).join(" · ");
      div.appendChild(c);
    }
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  $("copilot-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const input = $("copilot-input");
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    copilotMsg("user", q);
    try {
      const r = await api("/api/copilot/ask", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });
      copilotMsg("bot", r.answer, r.citations);
    } catch (e) { copilotMsg("bot", `Error: ${e.message}`); }
  });

  /* ---------- actions ---------- */
  $("btn-refresh").addEventListener("click", init);
  $("btn-replay").addEventListener("click", async () => {
    const btn = $("btn-replay");
    btn.disabled = true; btn.textContent = "Replaying…";
    try {
      const r = await api("/api/stream/replay?hours=24", { method: "POST" });
      btn.textContent = `Replayed ${r.published} events · ${r.processed.alerts} alerts`;
      loadAlerts();
    } catch (e) { btn.textContent = `Replay failed: ${e.message}`; }
    setTimeout(() => { btn.disabled = false; btn.textContent = "Replay stream (24h)"; }, 5000);
  });

  $("btn-decide").addEventListener("click", async () => {
    const box = $("decision-box");
    box.innerHTML = "Computing constrained recommendations…";
    const relevant = lastAlerts.filter((a) => a.zone_id === SELECTED);
    const body = relevant.length ? { alerts: relevant.slice(0, 3) } : {};
    try {
      const r = await api("/api/decide", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const plans = r.plans || [];
      if (!plans.length) { box.textContent = "No applicable interventions."; return; }
      box.innerHTML = plans.map((p) => `
        <div class="rec"><b>${p.anomaly_kind}</b> · budget $${fmt(p.total_cost_usd, 0)}
        ${(p.recommendations || []).map((rec) =>
          `<div>→ ${rec.label} <span class="muted">($${fmt(rec.cost_usd, 0)}, eff ${fmt(rec.effectiveness, 2)}, delay ${rec.deployment_delay_minutes}m)</span><br>
          <span class="muted">${rec.rationale}</span></div>`).join("")}
        ${(p.rejected || []).length ? `<div class="muted">rejected: ${p.rejected.map((x) => x.label).join(", ")}</div>` : ""}
        </div>`).join("");
    } catch (e) { box.textContent = `Decision engine: ${e.message}`; }
  });

  document.querySelectorAll(".metric-toggle .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".metric-toggle .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      METRIC = chip.dataset.metric;
      renderMap();
    });
  });

  /* ---------- init ---------- */
  async function init() {
    try {
      const data = await api("/api/zones");
      ZONES = data.zones || [];
      renderMap();
      loadOps();
      loadAlerts();
    } catch (e) {
      $("footer-status").textContent = `API unreachable: ${e.message} — run scripts/serve.py`;
    }
  }

  init();
  connectWebSocket();
})();
