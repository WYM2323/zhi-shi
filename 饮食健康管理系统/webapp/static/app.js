/* 饮食健康管理 · 前端逻辑（几何扁平线条风；背景线条跟随鼠标） */
"use strict";

const $ = (sel) => document.querySelector(sel);

const state = {
  mode: "单餐",
  preset: "均衡",
  mealType: "午餐",
  presets: [],
  estimate: null,
  model_result: null,
  file: null,
  estimating: false,
  date: null,
};

function localToday() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

async function fetchJSON(url, opts = {}) {
  const res = await fetch(url, opts);
  if (!res.ok) {
    let msg = `请求失败(${res.status})`;
    try {
      const j = await res.json();
      msg = j.detail || msg;
    } catch (e) { /* ignore */ }
    throw new Error(msg);
  }
  return res.json();
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 2600);
}

/* ---------- 背景线条动画：全屏交织网络 + 闪动；夜间=霓虹护眼配色 ---------- */
function isNight() { return document.documentElement.classList.contains("night"); }
const NEON = ["#22d3ee", "#f472b6", "#a78bfa", "#34d399", "#fbbf24"];

function setupBgLines() {
  const cv = document.getElementById("bg-lines");
  const ctx = cv.getContext("2d");
  let W = 0, H = 0;
  function resize() {
    W = cv.width = window.innerWidth;
    H = cv.height = window.innerHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  const N = 88;                      // 粒子数量（毛玻璃背景下更密集的网络）
  const MAX = 150;                   // 粒子间最大连线距离
  const LINK_MAX = 110;              // 鼠标最大连线距离
  const parts = [];
  for (let i = 0; i < N; i++) {
    parts.push({
      x: Math.random() * W,
      y: Math.random() * H,
      vx: (Math.random() - 0.5) * 0.3,
      vy: (Math.random() - 0.5) * 0.3,
      phase: Math.random() * Math.PI * 2,
      speed: 0.6 + Math.random() * 1.4,
      green: Math.random() < 0.25,   // 日间用绿色点缀
      hue: NEON[i % NEON.length],    // 夜间霓虹色
    });
  }
  const mouse = { x: -9999, y: -9999 };
  document.addEventListener("mousemove", (e) => { mouse.x = e.clientX; mouse.y = e.clientY; });
  document.addEventListener("mouseleave", () => { mouse.x = -9999; mouse.y = -9999; });

  function tick(t) {
    ctx.clearRect(0, 0, W, H);
    const time = t * 0.001;
    const night = isNight();
    ctx.lineWidth = night ? 1.2 : 1;
    if (night) { ctx.shadowBlur = 6; } else { ctx.shadowBlur = 0; }

    // 粒子缓慢漂移，越界回绕
    for (const p of parts) {
      p.x += p.vx; p.y += p.vy;
      if (p.x < -20) p.x = W + 20; else if (p.x > W + 20) p.x = -20;
      if (p.y < -20) p.y = H + 20; else if (p.y > H + 20) p.y = -20;
    }

    // 粒子间连线：距离越近越亮，透明度随时间闪动（交织 + 忽明忽暗）
    for (let i = 0; i < N; i++) {
      const a = parts[i];
      const twA = 0.5 + 0.5 * Math.sin(time * a.speed + a.phase);
      for (let j = i + 1; j < N; j++) {
        const b = parts[j];
        const dx = a.x - b.x, dy = a.y - b.y;
        const d2 = dx * dx + dy * dy;
        if (d2 > MAX * MAX) continue;
        const d = Math.sqrt(d2);
        const twJ = 0.5 + 0.5 * Math.sin(time * (a.speed + b.speed) * 0.5 + (a.phase + b.phase) * 0.5);
        const alpha = (1 - d / MAX) * 0.5 * (0.35 + 0.65 * twA * twJ);
        if (night) {
          ctx.globalAlpha = Math.min(1, alpha * 1.15);
          ctx.shadowColor = a.hue;
          ctx.strokeStyle = a.hue;
        } else {
          ctx.globalAlpha = 1;
          ctx.strokeStyle = (a.green || b.green)
            ? `rgba(15,157,88,${alpha.toFixed(3)})`
            : `rgba(17,17,17,${alpha.toFixed(3)})`;
        }
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
    }

    // 鼠标作为节点：与附近粒子连线并闪动
    if (mouse.x > -1000) {
      for (const p of parts) {
        const dx = p.x - mouse.x, dy = p.y - mouse.y;
        const d2 = dx * dx + dy * dy;
        if (d2 > LINK_MAX * LINK_MAX) continue;
        const d = Math.sqrt(d2);
        const alpha = (1 - d / LINK_MAX) * 0.65 * (0.5 + 0.5 * Math.sin(time * p.speed + p.phase));
        if (night) {
          ctx.globalAlpha = Math.min(1, alpha * 1.2);
          ctx.shadowColor = "#22d3ee";
          ctx.strokeStyle = "#22d3ee";
        } else {
          ctx.globalAlpha = 1;
          ctx.strokeStyle = `rgba(15,157,88,${alpha.toFixed(3)})`;
        }
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(mouse.x, mouse.y);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      ctx.fillStyle = night ? "#67e8f9" : "rgba(15,157,88,0.95)";
      ctx.beginPath();
      ctx.arc(mouse.x, mouse.y, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.globalAlpha = 1;
    ctx.shadowBlur = 0;
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

/* ---------- 目标与模式 ---------- */
function renderPresets() {
  const box = $("#preset-chips");
  box.innerHTML = "";
  const names = [...state.presets.map((p) => p.name), "自定义"];
  names.forEach((name) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "chip" + (name === state.preset ? " active" : "");
    b.textContent = name;
    b.onclick = () => setPreset(name, b);
    box.appendChild(b);
  });
}

function setPreset(name, btn) {
  state.preset = name;
  document.querySelectorAll("#preset-chips .chip").forEach((c) => c.classList.remove("active"));
  if (btn) btn.classList.add("active");
  $("#custom-box").classList.toggle("hidden", name !== "自定义");
}

function setMode(mode, btn) {
  state.mode = mode;
  document.querySelectorAll("#mode-seg .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
  const single = mode === "单餐";
  $("#card-input").classList.toggle("hidden", !single);
  $("#card-today").classList.toggle("hidden", single);
  $("#report").classList.add("hidden");
  if (!single) loadToday();
  updateReportReady();
}

function updateReportReady() {
  const btn = $("#btn-report");
  const ready = state.mode === "三餐" || (state.estimate && !state.estimating);
  btn.disabled = !ready;
}

/* ---------- 上传与计算（手动） ---------- */
function setupUpload() {
  const dz = $("#dropzone");
  const input = $("#file-input");
  const inputCam = $("#file-input-cam");
  // 点击整个区域 → 相册/文件选择；拍照按钮 → 直接调相机
  dz.onclick = () => input.click();
  $("#btn-take").onclick = (e) => { e.stopPropagation(); inputCam.click(); };
  $("#btn-pick").onclick = (e) => { e.stopPropagation(); input.click(); };
  ["dragenter", "dragover"].forEach((ev) =>
    dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((ev) =>
    dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", (e) => {
    if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
  });
  input.onchange = () => {
    if (input.files.length) handleFile(input.files[0]);
  };
  inputCam.onchange = () => {
    if (inputCam.files.length) handleFile(inputCam.files[0]);
  };
}

function handleFile(file) {
  state.file = file;
  state.estimate = null;
  $("#img-preview").src = URL.createObjectURL(file);
  $("#preview-row").classList.remove("hidden");
  $("#est-area").classList.add("hidden");
  $("#record-wrap-input").classList.add("hidden");
  $("#report").classList.add("hidden");
  const btn = $("#btn-calc");
  btn.disabled = false;
  btn.textContent = "开始计算";
  toast("已选择照片，点「开始计算」");
}

async function compressImage(file) {
  /* 上传前压缩：最长边 1280、JPEG 0.85（手机拍照 3MB+ → 约几百 KB，更快更省流量） */
  try {
    const img = await createImageBitmap(file, { imageOrientation: "from-image" });
    const maxW = 1280;
    const scale = Math.min(1, maxW / Math.max(img.width, img.height));
    const w = Math.max(1, Math.round(img.width * scale));
    const h = Math.max(1, Math.round(img.height * scale));
    const cv = document.createElement("canvas");
    cv.width = w; cv.height = h;
    cv.getContext("2d").drawImage(img, 0, 0, w, h);
    const blob = await new Promise((res) => cv.toBlob(res, "image/jpeg", 0.85));
    if (blob) return new File([blob], "photo.jpg", { type: "image/jpeg" });
  } catch (e) { /* 压缩失败则用原图 */ }
  return file;
}

async function estimatePhoto() {
  if (!state.file || state.estimating) return;
  state.estimating = true;
  updateReportReady();
  const btn = $("#btn-calc");
  btn.disabled = true;
  btn.textContent = "计算中…（首次需加载模型，约 1-2 分钟）";
  try {
    const fd = new FormData();
    fd.append("file", await compressImage(state.file));
    const j = await fetchJSON("/api/estimate", { method: "POST", body: fd });
    state.estimate = j.result;
    state.model_result = j.model_result || j.result;
    renderEstimate(j.result, j);
    toast("✔ 计算完成，可生成报告");
  } catch (e) {
    toast("✖ " + e.message);
    btn.disabled = false;
    btn.textContent = "开始计算";
  } finally {
    state.estimating = false;
    updateReportReady();
  }
}

function renderEstValues(est) {
  const items = [
    ["热量", est.calories.toFixed(0), "kcal"],
    ["蛋白质", est.protein.toFixed(1), "g"],
    ["脂肪", est.fat.toFixed(1), "g"],
    ["碳水", est.carb.toFixed(1), "g"],
    ["质量", est.mass.toFixed(0), "g"],
  ];
  $("#est-grid").innerHTML = items
    .map(([k, v, u]) => `<div class="est-item"><div class="v">${v}</div><div class="k">${k} (${u})</div></div>`)
    .join("");
}

function renderEstimate(est, meta) {
  renderEstValues(est);
  $("#est-area").classList.remove("hidden");
  $("#record-wrap-input").classList.remove("hidden");
  $("#report").classList.add("hidden");
  $("#btn-calc").disabled = false;
  $("#btn-calc").textContent = "重新计算";

  // 食物库候选点选 + 低置信度提示
  const chipsEl = $("#match-chips");
  const hintEl = $("#est-hint");
  const revertBtn = $("#btn-use-model");
  const ms = (meta && meta.matches) || [];
  revertBtn.classList.add("hidden");
  if (ms.length) {
    chipsEl.innerHTML = ms.map((m, i) =>
      `<button class="chip" type="button" data-mi="${i}">`
      + `${m.name} ×${m.servings}份</button>`).join("");
    chipsEl.classList.remove("hidden");
    chipsEl.querySelectorAll("[data-mi]").forEach((b) => {
      b.onclick = () => {
        const m = ms[parseInt(b.dataset.mi, 10)];
        state.estimate = m.values;
        renderEstValues(m.values);
        chipsEl.querySelectorAll(".chip").forEach((c) => c.classList.toggle("active", c === b));
        $("#btn-use-model").classList.remove("hidden");
        toast("已按食物库计：" + m.name);
        updateReportReady();
      };
    });
  } else {
    chipsEl.classList.add("hidden");
  }

  if (meta && meta.hint) {
    hintEl.textContent = (ms.length ? "🔍 " : "⚠️ ") + meta.hint;
    hintEl.classList.toggle("warn", ms.length === 0);
    hintEl.classList.remove("hidden");
  } else {
    hintEl.classList.add("hidden");
  }
}

/* ---------- 报告 ---------- */
async function genReport() {
  const btn = $("#btn-report");
  btn.disabled = true;
  btn.textContent = "生成中…";
  try {
    const custom = {
      custom_calories: parseFloat($("#c-cal").value) || 0,
      custom_protein: parseFloat($("#c-pro").value) || 0,
      custom_fat: parseFloat($("#c-fat").value) || 0,
      custom_carb: parseFloat($("#c-carb").value) || 0,
    };
    const body = {
      mode: state.mode,
      preset: state.preset,
      meal_type: state.mealType,
      actual: state.mode === "单餐" ? state.estimate : null,
      date: state.date,
      ...custom,
    };
    const j = await fetchJSON("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!j.ok) { toast("✖ " + j.message); return; }
    renderReport(j);
  } catch (e) {
    toast("✖ " + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "生成对照报告";
    updateReportReady();
  }
}

function renderReport(j) {
  const rows = j.items
    .map((it) => {
      const cls = it.status === "偏高 ↑" ? "high" : it.status === "偏低 ↓" ? "low" : it.status === "达标 ✓" ? "ok" : "na";
      return `<tr>
        <td><b>${it.name}</b></td><td>${it.target}</td><td>${it.actual}</td>
        <td><span class="tag ${cls}">${it.status}</span></td>
        <td class="advice">${it.advice}</td>
      </tr>`;
    })
    .join("");
  $("#report-rows").innerHTML = rows;
  const v = $("#verdict");
  const hasHigh = j.items.some((it) => it.status === "偏高 ↑");
  v.textContent = j.verdict + (j.note ? "　" + j.note : "");
  v.classList.toggle("good", !hasHigh);

  const g = {};
  j.items.forEach((it) => {
    if (it.name === "蛋白质(g)") g.p = it.actual * 4;
    if (it.name === "脂肪(g)") g.f = it.actual * 9;
    if (it.name === "碳水(g)") g.c = it.actual * 4;
  });
  const tot = (g.p || 0) + (g.f || 0) + (g.c || 0);
  if (tot > 0) {
    const pp = ((g.p / tot) * 100).toFixed(1);
    const fp = ((g.f / tot) * 100).toFixed(1);
    const cp = ((g.c / tot) * 100).toFixed(1);
    $("#donut").style.background = `conic-gradient(#1a73e8 0 ${pp}%, #f59e0b ${pp}% ${Number(pp) + Number(fp)}%, #0f9d58 ${Number(pp) + Number(fp)}% 100%)`;
    $("#legend").innerHTML = `
      <span><span class="dot" style="background:#1a73e8"></span>蛋白质 ${pp}%</span>
      <span><span class="dot" style="background:#f59e0b"></span>脂肪 ${fp}%</span>
      <span><span class="dot" style="background:#0f9d58"></span>碳水 ${cp}%</span>`;
  } else {
    $("#donut").style.background = "#e5e7eb";
    $("#legend").innerHTML = "<span>暂无数据</span>";
  }

  $("#record-wrap-input").classList.remove("hidden");
  $("#report").classList.remove("hidden");
}

function recordMeal() {
  if (!state.estimate) return;
  fetchJSON("/api/record", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ meal_type: state.mealType, actual: state.estimate, date: state.date }),
  })
    .then((j) => {
      if (j.ok) { toast("✔ " + j.message); loadToday(); }
      else toast("✖ " + j.message);
    })
    .catch((e) => toast("✖ " + e.message));
}

/* ---------- 今日三餐：列表 / 删除 / 清空 / 保存 ---------- */
async function loadToday() {
  try {
    const j = await fetchJSON(`/api/today?date=${encodeURIComponent(state.date)}`);
    const meals = j.meals || [];
    const order = ["早餐", "午餐", "晚餐", "加餐"];
    if (!meals.length) {
      $("#today-body").innerHTML = '<p class="note">今天还没有记录 —— 切换到「单餐」模式，计算并“记录到今日”即可。</p>';
      return;
    }
    let html = '<table class="today-table"><thead><tr><th>餐次</th><th>食物</th><th>热量</th><th>蛋白质</th><th>脂肪</th><th>碳水</th><th></th></tr></thead><tbody>';
    meals.forEach((m) => {
      html += `<tr>
        <td><b>${m.meal_type}</b></td><td>${m.food_name}</td>
        <td>${m.calories.toFixed(0)} kcal</td><td>${m.protein.toFixed(1)}g</td>
        <td>${m.fat.toFixed(1)}g</td><td>${m.carb.toFixed(1)}g</td>
        <td><button class="mini-btn" type="button" data-del="${m.id}"><svg class="ic"><use href="#i-trash"/></svg>删除</button></td>
      </tr>`;
    });
    html += "</tbody></table>";
    $("#today-body").innerHTML = html;
    $("#today-body").querySelectorAll("[data-del]").forEach((b) => {
      b.onclick = async () => {
        try {
          const r = await fetchJSON("/api/meal/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ meal_id: parseInt(b.dataset.del, 10) }),
          });
          toast(r.message);
          loadToday();
        } catch (e) { toast("✖ " + e.message); }
      };
    });
  } catch (e) {
    $("#today-body").innerHTML = `<p class="note">加载失败：${e.message}</p>`;
  }
}

async function clearToday() {
  if (!confirm("确定清除所选日期的三餐记录吗？")) return;
  try {
    const j = await fetchJSON("/api/record/clear", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: state.date }),
    });
    toast("✔ " + j.message);
    loadToday();
  } catch (e) {
    toast("✖ " + e.message);
  }
}

async function saveSnapshot() {
  try {
    const j = await fetchJSON("/api/snapshot/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: state.date }),
    });
    if (j.ok) {
      toast("✔ " + j.message);
      renderSaved(j.snapshot);
    } else toast("✖ " + j.message);
  } catch (e) {
    toast("✖ " + e.message);
  }
}

function renderSaved(snap) {
  if (!snap) {
    $("#saved-body").textContent = "暂无保存记录";
    return;
  }
  $("#saved-body").innerHTML =
    `${snap.date}：热量 <b>${snap.calories.toFixed(0)}</b> kcal · ` +
    `蛋白质 <b>${snap.protein.toFixed(1)}</b>g · 脂肪 <b>${snap.fat.toFixed(1)}</b>g · ` +
    `碳水 <b>${snap.carb.toFixed(1)}</b>g`;
}

async function loadSaved() {
  try {
    const j = await fetchJSON(`/api/snapshot/get?date=${encodeURIComponent(state.date)}`);
    renderSaved(j.snapshot);
  } catch (e) { /* 忽略 */ }
}

/* ---------- 新手引导 ---------- */
function setupGuide() {
  const overlay = $("#guide-overlay");
  if (!localStorage.getItem("diet_guide_seen")) overlay.classList.remove("hidden");
  $("#btn-guide-close").onclick = () => {
    overlay.classList.add("hidden");
    localStorage.setItem("diet_guide_seen", "1");
  };
  $("#btn-help").onclick = () => overlay.classList.remove("hidden");
}

/* ---------- init ---------- */
async function init() {
  setupBgLines();
  setupUpload();
  setupGuide();
  $("#btn-calc").onclick = estimatePhoto;
  $("#btn-report").onclick = genReport;
  $("#btn-record-now").onclick = recordMeal;
  $("#btn-use-model").onclick = () => {
    if (!state.model_result) return;
    state.estimate = state.model_result;
    renderEstValues(state.estimate);
    // 候选 chips 保留显示（取消高亮），可随时再点选
    const chipsEl = $("#match-chips");
    chipsEl.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    const h = $("#est-hint");
    h.textContent = "已改用模型原始估算结果（可在上方候选里重新点选食材）";
    h.classList.remove("warn");
    h.classList.remove("hidden");
    $("#btn-use-model").classList.add("hidden");
    updateReportReady();
    toast("已改用模型估算");
  };
  $("#btn-clear").onclick = clearToday;
  $("#btn-snapshot").onclick = saveSnapshot;
  $("#btn-reset").onclick = () => {
    state.estimate = null;
    $("#report").classList.add("hidden");
    $("#est-area").classList.add("hidden");
    $("#record-wrap-input").classList.add("hidden");
    $("#preview-row").classList.add("hidden");
    $("#btn-calc").textContent = "开始计算";
    toast("已重置，可重新上传");
    updateReportReady();
  };

  $("#meal-chips").addEventListener("click", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip) return;
    state.mealType = chip.dataset.meal;
    document.querySelectorAll("#meal-chips .chip").forEach((x) => x.classList.toggle("active", x === chip));
    toast("餐次：已切换为 " + state.mealType);
  });
  $("#mode-seg").addEventListener("click", (e) => {
    const b = e.target.closest(".seg-btn");
    if (!b) return;
    setMode(b.dataset.mode, b);
  });

  // 夜间模式切换（设置区按钮）
  const themeBtn = $("#btn-theme");
  function syncThemeUi() {
    const night = document.documentElement.classList.contains("night");
    document.getElementById("theme-icon").setAttribute("href", night ? "#i-sun" : "#i-moon");
    document.getElementById("theme-label").textContent = night ? "日间模式" : "夜间模式";
  }
  themeBtn.onclick = () => {
    const night = document.documentElement.classList.toggle("night");
    try { localStorage.setItem("diet_theme", night ? "night" : "day"); } catch (e) { /* ignore */ }
    syncThemeUi();
    toast(night ? "🌙 已切换夜间模式" : "☀️ 已切换日间模式");
  };
  syncThemeUi();

  // 日期系统：默认当天，可手动切换查看历史
  state.date = localToday();
  const dateInput = $("#date-input");
  dateInput.value = state.date;
  const applyDate = (d) => {
    state.date = d;
    dateInput.value = d;
    $("#date-hint").textContent = d === localToday() ? "今天" : "查看历史记录";
    $("#report").classList.add("hidden");
    loadToday();
    loadSaved();
    toast("已切换到 " + d);
  };
  dateInput.onchange = () => applyDate(dateInput.value);
  $("#btn-today").onclick = () => applyDate(localToday());

  loadSaved();
  try {
    const j = await fetchJSON("/api/presets");
    state.presets = j.presets;
    renderPresets();
  } catch (e) {
    toast("✖ 加载目标失败：" + e.message);
  }
}

document.addEventListener("DOMContentLoaded", init);
