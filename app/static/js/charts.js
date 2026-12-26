/**
 * CareerPilot AI — Placement Analytics Charts
 * Uses Chart.js when loaded, with a clean built-in Canvas fallback when offline.
 */
document.addEventListener("DOMContentLoaded", () => {
  const instances = [];
  let cachedData = null;

  function themeColors() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    return {
      text: isLight ? "#334155" : "#cbd5e1",
      grid: isLight ? "rgba(15,23,42,0.08)" : "rgba(148,163,184,0.14)",
      bg: isLight ? "#ffffff" : "#111a2e",
      palette: ["#60a5fa", "#fbbf24", "#22d3ee", "#34d399", "#f87171"],
    };
  }

  function destroyCharts() {
    while (instances.length) {
      const ch = instances.pop();
      if (ch && typeof ch.destroy === "function") ch.destroy();
    }
  }

  function sizeCanvas(canvas) {
    const rect = canvas.parentElement.getBoundingClientRect();
    const w = Math.max(260, Math.floor(rect.width));
    const h = 250;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  function drawEmpty(canvas, message) {
    const { ctx, w, h } = sizeCanvas(canvas);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = themeColors().text;
    ctx.font = "500 13px Inter, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(message, w / 2, h / 2);
  }

  function fallbackDoughnut(canvas, labels, values, colors) {
    const total = values.reduce((a, b) => a + b, 0);
    if (!total) return drawEmpty(canvas, "Add applications to see status chart");
    const { ctx, w, h } = sizeCanvas(canvas);
    const cx = Math.min(w * 0.34, 130);
    const cy = h / 2;
    const r = Math.min(82, cy - 18);
    let angle = -Math.PI / 2;
    values.forEach((v, i) => {
      if (!v) return;
      const slice = (v / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, r, angle, angle + slice);
      ctx.closePath();
      ctx.fillStyle = colors[i % colors.length];
      ctx.fill();
      angle += slice;
    });
    ctx.beginPath();
    ctx.arc(cx, cy, r * 0.56, 0, Math.PI * 2);
    ctx.fillStyle = themeColors().bg;
    ctx.fill();
    ctx.fillStyle = themeColors().text;
    ctx.font = "700 18px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(String(total), cx, cy + 6);
    ctx.textAlign = "left";
    ctx.font = "500 12px Inter, sans-serif";
    labels.forEach((lbl, i) => {
      const lx = cx + r + 28;
      const ly = 56 + i * 32;
      ctx.fillStyle = colors[i % colors.length];
      ctx.fillRect(lx, ly - 9, 10, 10);
      ctx.fillStyle = themeColors().text;
      ctx.fillText(`${lbl}: ${values[i]}`, lx + 18, ly);
    });
  }

  function fallbackBar(canvas, labels, values, color, maxValOverride) {
    if (!labels.length || values.every((v) => v === 0)) {
      return drawEmpty(canvas, "Log activity to see chart");
    }
    const { ctx, w, h } = sizeCanvas(canvas);
    const tc = themeColors();
    const padL = 38, padB = 38, padT = 18, padR = 16;
    const cw = w - padL - padR;
    const ch = h - padT - padB;
    const maxV = maxValOverride || Math.max(1, ...values) * 1.15;
    ctx.strokeStyle = tc.grid;
    for (let i = 0; i <= 4; i++) {
      const y = padT + (ch / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
    }
    const slot = cw / labels.length;
    const bw = Math.min(36, slot * 0.6);
    labels.forEach((lbl, i) => {
      const bh = (values[i] / maxV) * ch;
      const x = padL + i * slot + (slot - bw) / 2;
      const y = padT + ch - bh;
      ctx.fillStyle = color;
      ctx.fillRect(x, y, bw, bh);
      ctx.fillStyle = tc.text;
      ctx.font = "500 10px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(String(lbl).length > 10 ? String(lbl).slice(0, 9) + "…" : String(lbl), x + bw / 2, h - 14);
      ctx.fillText(String(values[i]), x + bw / 2, Math.max(padT + 10, y - 5));
    });
  }

  function fallbackLine(canvas, labels, scores) {
    if (!labels.length) return drawEmpty(canvas, "Record mock interviews to see trend");
    const { ctx, w, h } = sizeCanvas(canvas);
    const tc = themeColors();
    const padL = 38, padB = 38, padT = 20, padR = 20;
    const cw = w - padL - padR;
    const ch = h - padT - padB;
    ctx.strokeStyle = tc.grid;
    for (let i = 0; i <= 4; i++) {
      const y = padT + (ch / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
    }
    ctx.beginPath();
    scores.forEach((val, i) => {
      const x = padL + (scores.length === 1 ? cw / 2 : (i / (scores.length - 1)) * cw);
      const y = padT + ch - (val / 100) * ch;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.strokeStyle = "#22d3ee";
    ctx.lineWidth = 2.5;
    ctx.stroke();
    scores.forEach((val, i) => {
      const x = padL + (scores.length === 1 ? cw / 2 : (i / (scores.length - 1)) * cw);
      const y = padT + ch - (val / 100) * ch;
      ctx.beginPath();
      ctx.arc(x, y, 4.5, 0, Math.PI * 2);
      ctx.fillStyle = "#6366f1";
      ctx.fill();
      ctx.fillStyle = tc.text;
      ctx.font = "600 10px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(`${val}%`, x, y - 10);
      ctx.fillText(String(labels[i]).slice(5, 10), x, h - 14);
    });
  }

  function renderAll() {
    if (!cachedData) return;
    destroyCharts();
    const tc = themeColors();
    const badge = document.getElementById("chart-engine-badge");
    document.getElementById("total-weekly-hours").textContent = `${cachedData.weekly_prep.total_hours}h total`;

    const cStatus = document.getElementById("chart-status");
    const cWeekly = document.getElementById("chart-weekly");
    const cSkills = document.getElementById("chart-skills");
    const cInterviews = document.getElementById("chart-interviews");

    if (typeof window.Chart === "undefined") {
      badge.textContent = "Local Canvas Charts";
      fallbackDoughnut(cStatus, cachedData.application_status.labels, cachedData.application_status.values, tc.palette);
      fallbackBar(cWeekly, cachedData.weekly_prep.labels, cachedData.weekly_prep.values, "#6366f1");
      fallbackBar(cSkills, cachedData.skills.labels, cachedData.skills.progress, "#22d3ee", 100);
      fallbackLine(cInterviews, cachedData.interviews.labels, cachedData.interviews.scores);
      return;
    }

    badge.textContent = "Chart.js Live";
    const baseOpts = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: tc.text } } },
    };

    instances.push(
      new Chart(cStatus, {
        type: "doughnut",
        data: {
          labels: cachedData.application_status.labels,
          datasets: [{ data: cachedData.application_status.values, backgroundColor: tc.palette, borderWidth: 0 }],
        },
        options: baseOpts,
      })
    );

    instances.push(
      new Chart(cWeekly, {
        type: "bar",
        data: {
          labels: cachedData.weekly_prep.labels,
          datasets: [{ label: "Hours", data: cachedData.weekly_prep.values, backgroundColor: "#6366f1", borderRadius: 6 }],
        },
        options: {
          ...baseOpts,
          scales: {
            x: { ticks: { color: tc.text }, grid: { display: false } },
            y: { beginAtZero: true, ticks: { color: tc.text }, grid: { color: tc.grid } },
          },
        },
      })
    );

    instances.push(
      new Chart(cSkills, {
        type: "bar",
        data: {
          labels: cachedData.skills.labels,
          datasets: [
            { label: "Current %", data: cachedData.skills.progress, backgroundColor: "#22d3ee", borderRadius: 6 },
            { label: "Target %", data: cachedData.skills.target, backgroundColor: "rgba(99,102,241,0.35)", borderRadius: 6 },
          ],
        },
        options: {
          ...baseOpts,
          scales: {
            x: { ticks: { color: tc.text }, grid: { display: false } },
            y: { beginAtZero: true, max: 100, ticks: { color: tc.text }, grid: { color: tc.grid } },
          },
        },
      })
    );

    instances.push(
      new Chart(cInterviews, {
        type: "line",
        data: {
          labels: cachedData.interviews.labels,
          datasets: [{ label: "Score %", data: cachedData.interviews.scores, borderColor: "#22d3ee", backgroundColor: "rgba(34,211,238,0.16)", fill: true, tension: 0.32 }],
        },
        options: {
          ...baseOpts,
          scales: {
            x: { ticks: { color: tc.text }, grid: { display: false } },
            y: { beginAtZero: true, max: 100, ticks: { color: tc.text }, grid: { color: tc.grid } },
          },
        },
      })
    );
  }

  CP.api("/api/analytics")
    .then((data) => {
      cachedData = data;
      // Wait briefly if Chart.js CDN script is still loading
      setTimeout(renderAll, 200);
    })
    .catch((err) => CP.toast(err.message, "error"));

  window.addEventListener("cp:themechange", renderAll);
  window.addEventListener("resize", () => {
    if (typeof window.Chart === "undefined") renderAll();
  });
});
