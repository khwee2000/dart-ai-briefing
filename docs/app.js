const PAGE_SIZE = 50;
const SIGNALS = ["부정", "주의", "긍정", "중립"];
const MARKETS = ["전체", "KOSPI", "KOSDAQ"];

const state = {
  data: null,
  market: "전체",
  signals: new Set(),
  q: "",
  minImportance: 2,
  category: "",
  shown: PAGE_SIZE,
};

const $ = (id) => document.getElementById(id);
const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const signalOf = (item) => (item.ai && item.ai.signal) || item.signal;
const fmt = (n) => n.toLocaleString("ko-KR");

async function getJSON(path) {
  const res = await fetch(path, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

async function init() {
  let index;
  try {
    index = await getJSON("data/index.json");
  } catch {
    $("list").innerHTML = `<p class="empty">데이터를 불러오지 못했어요.</p>`;
    return;
  }

  const badge = $("mode-badge");
  badge.hidden = false;
  const select = $("date-select");

  if (index.mode === "sample" || !index.latest) {
    badge.textContent = "샘플 데이터";
    $("sample-note").hidden = false;
    select.innerHTML = `<option>샘플</option>`;
    select.disabled = true;
    await load("data/sample.json");
  } else {
    badge.textContent = "실데이터";
    badge.classList.add("live");
    select.innerHTML = index.dates.map((d) => `<option value="${d}">${d}</option>`).join("");
    const fromHash = location.hash.slice(1);
    const initial = index.dates.includes(fromHash) ? fromHash : index.latest;
    select.value = initial;
    select.addEventListener("change", () => {
      location.hash = select.value;
      load(`data/${select.value}.json`);
    });
    await load(`data/${initial}.json`);
  }

  buildControls();
}

async function load(path) {
  $("list").innerHTML = `<p class="empty">불러오는 중…</p>`;
  try {
    state.data = await getJSON(path);
  } catch {
    $("list").innerHTML = `<p class="empty">해당 날짜 데이터가 없어요.</p>`;
    return;
  }
  const cats = [...new Set(state.data.items.map((i) => i.category))].sort();
  $("category").innerHTML =
    `<option value="">모든 유형</option>` + cats.map((c) => `<option>${esc(c)}</option>`).join("");
  $("category").value = cats.includes(state.category) ? state.category : "";
  state.shown = PAGE_SIZE;
  renderStats();
  render();
}

function buildControls() {
  $("market-chips").innerHTML = MARKETS.map(
    (m) => `<button class="chip" data-market="${m}" aria-pressed="${m === state.market}">${m}</button>`
  ).join("");
  $("market-chips").addEventListener("click", (e) => {
    const m = e.target.dataset.market;
    if (!m) return;
    state.market = m;
    $("market-chips").querySelectorAll(".chip").forEach((b) => b.setAttribute("aria-pressed", b.dataset.market === m));
    rerender();
  });

  $("signal-chips").innerHTML = SIGNALS.map(
    (s) => `<button class="chip" data-signal="${s}" aria-pressed="false">${s}</button>`
  ).join("");
  $("signal-chips").addEventListener("click", (e) => {
    const s = e.target.dataset.signal;
    if (!s) return;
    state.signals.has(s) ? state.signals.delete(s) : state.signals.add(s);
    e.target.setAttribute("aria-pressed", state.signals.has(s));
    rerender();
  });

  $("q").addEventListener("input", (e) => { state.q = e.target.value.trim(); rerender(); });
  $("importance").addEventListener("change", (e) => { state.minImportance = Number(e.target.value); rerender(); });
  $("category").addEventListener("change", (e) => { state.category = e.target.value; rerender(); });
  $("more").addEventListener("click", () => { state.shown += PAGE_SIZE; render(); });
}

function rerender() {
  state.shown = PAGE_SIZE;
  render();
}

function filtered() {
  const q = state.q.toLowerCase();
  return state.data.items.filter((i) =>
    i.importance >= state.minImportance &&
    (state.market === "전체" || i.market === state.market) &&
    (!state.signals.size || state.signals.has(signalOf(i))) &&
    (!state.category || i.category === state.category) &&
    (!q || i.corp_name.toLowerCase().includes(q) || i.report_nm.toLowerCase().includes(q))
  );
}

function renderStats() {
  const s = state.data.stats;
  const sig = s.signals;
  $("stats").innerHTML = `
    <div class="stat"><div class="label">전체 공시</div><div class="value">${fmt(s.total)}</div></div>
    <div class="stat"><div class="label">핵심 공시</div><div class="value">${fmt(s.key)}</div></div>
    <div class="stat"><div class="label">AI 요약</div><div class="value">${fmt(s.summarized)}</div></div>
    <div class="stat"><div class="label">신호 분포</div>
      <div class="split">
        <span class="sig-긍정" title="긍정">▲ ${fmt(sig["긍정"] || 0)}</span>
        <span class="sig-부정" title="부정">▼ ${fmt(sig["부정"] || 0)}</span>
        <span class="sig-주의" title="주의">! ${fmt(sig["주의"] || 0)}</span>
      </div>
    </div>`;
}

function card(i) {
  const sig = signalOf(i);
  const title = i.url
    ? `<a href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.report_nm)}</a>`
    : esc(i.report_nm);
  let ai = "";
  if (i.ai) {
    const bullets = (i.ai.bullets || []).map((b) => `<li>${esc(b)}</li>`).join("");
    const figs = (i.ai.key_figures || [])
      .map((f) => `<div class="figure"><div class="label">${esc(f.label)}</div><div class="value">${esc(f.value)}</div></div>`)
      .join("");
    ai = `
      <div class="ai">
        <div class="ai-head"><span class="ai-label">AI</span>${esc(i.ai.headline)}</div>
        ${bullets ? `<ul>${bullets}</ul>` : ""}
        ${figs ? `<div class="figures">${figs}</div>` : ""}
        ${i.ai.signal_reason ? `<p class="reason">판단 근거: ${esc(i.ai.signal_reason)}</p>` : ""}
      </div>`;
  }
  return `
    <article class="card imp-${i.importance}">
      <div class="card-head">
        <span class="corp">${esc(i.corp_name)}</span>
        <span class="tag">${esc(i.market)}</span>
        <span class="tag">${esc(i.category)}</span>
        ${i.is_correction ? `<span class="tag">정정</span>` : ""}
        <span class="signal sig-${sig}">${sig}</span>
      </div>
      <p class="report">${title}</p>
      ${ai}
    </article>`;
}

function render() {
  const items = filtered();
  $("result-count").textContent = `${fmt(items.length)}건 · ${state.data.date} 기준 · 생성 ${state.data.generated_at.slice(11, 16)}`;
  $("list").innerHTML = items.length
    ? items.slice(0, state.shown).map(card).join("")
    : `<p class="empty">조건에 맞는 공시가 없어요.</p>`;
  $("more").hidden = items.length <= state.shown;
}

init();
