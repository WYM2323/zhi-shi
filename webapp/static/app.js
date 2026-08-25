/* 饮食健康管理 · 前端逻辑（手动操作流：上传 → 开始计算 → 生成报告） */
"use strict";

const $ = (sel) => document.querySelector(sel);

const state = {
  mode: "单餐",
  preset: "均衡",
  mealType: "午餐",
  presets: [],
  estimate: null,
  file: null,
  estimating: false,
};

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
  dz.onclick = () => input.click();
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
}

function handleFile(file) {
  state.file = file;
  state.estimate = null;
  $("#img-preview").src = URL.createObjectURL(file);
  $("#preview-row").classList.remove("hidden");
  $("#est-area").classList.add("hidden");
  $("#report").classList.add("hidden");
  const btn = $("#btn-calc");
  btn.disabled = false;
  btn.textContent = "开始计算";
  toast("已选择照片，点「开始计算」");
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
    fd.append("file", state.file);
    const j = await fetchJSON("/api/estimate", { method: "POST", body: fd });
    state.estimate = j.result;
    renderEstimate(j.result);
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

function renderEstimate(est) {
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
  $("#est-area").classList.remove("hidden");
  $("#report").classList.add("hidden");
  $("#btn-calc").disabled = false;
  $("#btn-calc").textContent = "重新计算";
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

  $("#record-wrap").classList.toggle("hidden", state.mode !== "单餐");
  $("#report").classList.remove("hidden");
}

function recordMeal() {
  if (!state.estimate) return;
  fetchJSON("/api/record", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ meal_type: state.mealType, actual: state.estimate }),
  })
    .then((j) => {
      if (j.ok) { toast("✔ " + j.message); loadToday(); }
      else toast("✖ " + j.message);
    })
    .catch((e) => toast("✖ " + e.message));
}

/* ---------- 今日三餐 ---------- */
async function loadToday() {
  try {
    const j = await fetchJSON("/api/today");
    const by = j.by_meal || {};
    const order = ["早餐", "午餐", "晚餐", "加餐"];
    let html = '<div class="note">今日已记录：</div><table class="today-table"><thead><tr><th>餐次</th><th>热量</th><th>蛋白质</th><th>脂肪</th><th>碳水</th></tr></thead><tbody>';
    let any = false;
    order.forEach((mt) => {
      const t = by[mt];
      if (!t || !t.calories) return;
      any = true;
      html += `<tr><td><b>${mt}</b></td><td>${t.calories.toFixed(0)} kcal</td><td>${t.protein.toFixed(1)}g</td><td>${t.fat.toFixed(1)}g</td><td>${t.carb.toFixed(1)}g</td></tr>`;
    });
    html += "</tbody></table>";
    if (!any) html = '<p class="note">今天还没有记录 —— 切换到「单餐」模式，计算并“记录到今日”即可。</p>';
    $("#today-body").innerHTML = html;
  } catch (e) {
    $("#today-body").innerHTML = `<p class="note">加载失败：${e.message}</p>`;
  }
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
  setupUpload();
  setupGuide();
  $("#btn-calc").onclick = estimatePhoto;
  $("#btn-report").onclick = genReport;
  $("#btn-record").onclick = recordMeal;
  $("#btn-reset").onclick = () => {
    state.estimate = null;
    $("#report").classList.add("hidden");
    $("#est-area").classList.add("hidden");
    $("#preview-row").classList.add("hidden");
    $("#btn-calc").textContent = "开始计算";
    toast("已重置，可重新上传");
    updateReportReady();
  };

  // 餐次切换：事件委托，稳
  $("#meal-chips").addEventListener("click", (e) => {
    const chip = e.target.closest(".chip");
    if (!chip) return;
    state.mealType = chip.dataset.meal;
    document.querySelectorAll("#meal-chips .chip").forEach((x) => x.classList.toggle("active", x === chip));
    toast("餐次：已切换为 " + state.mealType);
  });
  // 模式切换
  $("#mode-seg").addEventListener("click", (e) => {
    const b = e.target.closest(".seg-btn");
    if (!b) return;
    setMode(b.dataset.mode, b);
  });

  try {
    const j = await fetchJSON("/api/presets");
    state.presets = j.presets;
    renderPresets();
  } catch (e) {
    toast("✖ 加载目标失败：" + e.message);
  }
}

document.addEventListener("DOMContentLoaded", init);
