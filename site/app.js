"use strict";
/* 화면은 data/prices.json 만 읽는다. 가격 수집은 GitHub Actions가 맡는다. */
const DIAPER_STAGES = {1: "1단계 신생아", 2: "2단계 소형", 3: "3단계 중형", 4: "4단계 대형", 5: "5단계 특대형", 6: "6단계 점보형", 7: "7단계", 8: "8단계", 9: "9단계"};
const FORMULA_STAGES = {0: "프레", 1: "1단계", 2: "2단계", 3: "3단계", 4: "4단계", 5: "5단계"};
const STALE_HOURS = 30;
const PAGE = 20;
const DEFAULTS = {
  tab: "diaper",
  diaper: {stage: 1, form: "", brand: "", mall: "", sort: "unit", q: ""},
  formula: {stage: 1, form: "", brand: "", mall: "", sort: "unit", q: ""},
  deal: {kind: ""},
  favs: {"f|압타밀|프로푸트라 듀오어드밴스||1": null},
};
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const won = (n) => Math.round(n).toLocaleString("ko-KR") + "원";
const safeUrl = (u) => (/^https:\/\//.test(u || "") ? u : "#");
const day = (iso) => { const d = new Date(iso); return `${d.getMonth() + 1}월 ${d.getDate()}일`; };

let data = {items: [], sources: [], updated: null};
let history = {};
let groups = [];
let shown = PAGE;
const opened = new Set();
let state = loadState();

function loadState() {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem("dff-state")) || {}; } catch { /* 저장소를 못 쓰는 브라우저 */ }
  const merge = (k) => ({...DEFAULTS[k], ...(saved[k] || {})});
  return {
    tab: ["diaper", "formula", "deal", "fav"].includes(saved.tab) ? saved.tab : DEFAULTS.tab,
    diaper: {...merge("diaper"), q: ""}, formula: {...merge("formula"), q: ""}, deal: merge("deal"),
    favs: saved.favs || {...DEFAULTS.favs},
  };
}
function saveState() {
  try { localStorage.setItem("dff-state", JSON.stringify(state)); } catch { /* 위와 같음 */ }
}

function makeGroups(items) {
  const map = new Map();
  for (const item of items) {
    if (!item.rank) continue;
    if (!map.has(item.key)) map.set(item.key, []);
    map.get(item.key).push(item);
  }
  return [...map.entries()].map(([key, list]) => {
    list.sort((a, b) => a.unit - b.unit || a.price - b.price);
    return {key, best: list[0], list};
  });
}

const unitText = (item) => (item.kind === "diaper" ? `${won(item.unit)}/매` : `100g당 ${won(item.unit)}`);
const packText = (item) => {
  if (!item.qty) return "";
  if (item.kind === "diaper") return `${item.qty.toLocaleString("ko-KR")}매`;
  return item.cans > 1 ? `${item.grams}g x ${item.cans}개` : `${item.grams}g 1개`;
};
function titleOf(item) {
  const line = item.line === "일반" ? "" : item.line;
  const stage = item.kind === "diaper" ? `${item.stage}단계` : FORMULA_STAGES[item.stage];
  return [item.brand, line, item.kind === "diaper" ? item.form : item.edition, stage].filter(Boolean).join(" ");
}
const avgCut = (item) => (item.avg && item.price < item.avg ? Math.round((1 - item.price / item.avg) * 100) : 0);

function badges(item) {
  const out = [];
  if (item.low && item.price <= item.low && item.days >= 14) out.push(["mint", `역대 최저가 (${item.days}일 추적)`]);
  if (avgCut(item) >= 3) out.push(["mint", `평균보다 ${avgCut(item)}% 저렴`]);
  if (item.posted) out.push(["info", `핫딜 ${day(item.posted)} 등록`]);
  if (item.kind === "diaper" && /여아용|남아용/.test(item.gender)) out.push(["", item.gender]);
  if (item.kind === "formula" && item.type !== "일반") out.push(["", item.type === "특수" ? "특수분유" : "산양분유"]);
  if (item.stick) out.push(["", "스틱형"]);
  if (item.check) out.push(["warn", "구성 확인"]);
  if (/해외|독일/.test(item.edition || "") && item.price > 198000) out.push(["warn", "관세 확인"]);
  return out.length ? `<div class="badges">${out.map(([t, s]) => `<span class="pill ${t}">${esc(s)}</span>`).join("")}</div>` : "";
}
const link = (item, cls, text) =>
  `<a class="${cls}" href="${esc(safeUrl(item.buy || item.url))}" target="_blank" rel="noopener noreferrer" aria-label="${esc(item.name)} ${esc(text)}">${esc(text)}</a>`;
const buyText = (item) => (item.buy ? `${item.mall}에서 구매` : item.posted ? "핫딜 보러 가기" : "가격 이력과 구매");

function groupRow(group, rank) {
  const b = group.best;
  const isOpen = opened.has(group.key);
  const fav = group.key in state.favs;
  const savedUnit = state.favs[group.key];
  let favNote = "";
  if (state.tab === "fav" && savedUnit) {
    const diff = Math.round(b.unit - savedUnit);
    favNote = `<p class="meta">찜할 때 ${won(savedUnit)}, ${diff === 0 ? "지금도 같아요" : diff < 0 ? `지금 ${won(-diff)} 내렸어요` : `지금 ${won(diff)} 올랐어요`}</p>`;
  }
  const others = group.list.slice(1, 13);
  const past = (history[group.key] || []).slice(-6).reverse();
  return `<article class="row"><div class="top"><span class="rank">${rank}</span><div><h2>${esc(titleOf(b))}</h2>
    <p class="meta">${esc([packText(b), b.mall].filter(Boolean).join(", "))}</p>${favNote}${badges(b)}</div>
    <div class="price"><strong>${unitText(b)}</strong><small>${won(b.price)}</small></div></div>
    <div class="actions">${link(b, "buy", buyText(b))}
    <button type="button" class="ghost star" data-fav="${esc(group.key)}" aria-pressed="${fav}">${fav ? "★ 찜함" : "☆ 찜"}</button>
    <button type="button" class="ghost" data-open="${esc(group.key)}" aria-expanded="${isOpen}">${isOpen ? "접기" : others.length ? `다른 구성 ${group.list.length - 1}개` : "자세히"}</button></div>
    ${isOpen ? `<div class="more"><p class="meta">${esc(b.name)}</p>
      ${b.low ? `<p class="meta">역대 최저 ${won(b.low)}${b.avg ? `, 평균 ${won(b.avg)}` : ""}</p>` : ""}
      ${b.buy ? `<p class="meta">${`<a href="${esc(safeUrl(b.url))}" target="_blank" rel="noopener noreferrer">가격 변동 그래프 보기</a>`}</p>` : ""}
      ${others.length ? `<h3>다른 구성</h3><ul>${others.map((o) => `<li><span>${esc([packText(o), o.mall, o.kind === "diaper" && o.gender !== "공용" ? o.gender : "", o.posted ? "핫딜" : "", o.check ? "구성 확인" : ""].filter(Boolean).join(", "))}</span><span class="nowrap">${unitText(o)}, ${won(o.price)} ${link(o, "", "보기")}</span></li>`).join("")}</ul>` : ""}
      ${past.length > 1 ? `<h3>최저 단가 변화</h3><ul>${past.map(([d, u]) => `<li><span>${esc(d.slice(5).replace("-", "월 "))}일부터</span><span class="nowrap">${won(u)}</span></li>`).join("")}</ul>` : ""}
    </div>` : ""}</article>`;
}

const chip = (label, active, name, value) =>
  `<button type="button" class="chip" data-set="${name}" data-value="${esc(value)}" aria-pressed="${active}">${esc(label)}</button>`;
const select = (name, label, options, current) =>
  `<label><span class="sr">${label}</span><select data-set="${name}">${options.map(([v, t]) => `<option value="${esc(v)}"${v === current ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>`;

function renderFilters() {
  const box = $("filters");
  if (state.tab === "fav") { box.innerHTML = ""; return; }
  if (state.tab === "deal") {
    box.innerHTML = `<div class="chips">${[["", "전체"], ["diaper", "기저귀"], ["formula", "분유"]].map(([v, t]) => chip(t, state.deal.kind === v, "kind", v)).join("")}</div>`;
    return;
  }
  const f = state[state.tab];
  const mine = groups.filter((g) => g.best.kind === state.tab);
  const names = state.tab === "diaper" ? DIAPER_STAGES : FORMULA_STAGES;
  const stages = [...new Set(mine.map((g) => g.best.stage))].sort((a, b) => a - b);
  const forms = state.tab === "diaper"
    ? [["", "밴드와 팬티"], ["밴드", "밴드"], ["팬티", "팬티"], ["일자형", "일자형"]]
    : [["", "전체 종류"], ["일반", "일반"], ["산양", "산양"], ["특수", "특수"]];
  const count = {};
  mine.forEach((g) => { count[g.best.brand] = (count[g.best.brand] || 0) + 1; });
  const brands = Object.keys(count).sort((a, b) => count[b] - count[a]);
  const malls = [...new Set(mine.flatMap((g) => g.list.map((i) => i.mall)))].sort();
  if (f.brand && !brands.includes(f.brand)) f.brand = "";
  if (f.mall && !malls.includes(f.mall)) f.mall = "";
  box.innerHTML = `<div class="chips" aria-label="단계">${stages.map((s) => chip(names[s], f.stage === s, "stage", s)).join("")}</div>
    <div class="chips" aria-label="종류">${forms.map(([v, t]) => chip(t, f.form === v, "form", v)).join("")}</div>
    <div class="tools"><label style="display:contents"><span class="sr">제품 검색</span><input type="search" id="q" placeholder="제품 이름 검색 (예: 네이처메이드)" value="${esc(f.q)}"></label>
    ${select("brand", "브랜드", [["", "모든 브랜드"], ...brands.map((b) => [b, b])], f.brand)}
    ${select("mall", "쇼핑몰", [["", "모든 쇼핑몰"], ...malls.map((m) => [m, m])], f.mall)}
    ${select("sort", "정렬", [["unit", "단가 낮은 순"], ["price", "총액 낮은 순"], ["cut", "평균 대비 할인 순"]], f.sort)}</div>`;
}

function filtered() {
  const f = state[state.tab];
  const words = f.q.toLowerCase().split(/\s+/).filter(Boolean);
  const pool = data.items.filter((i) => i.rank && i.kind === state.tab && i.stage === f.stage
    && (state.tab === "diaper" ? (f.form ? i.form === f.form : i.form !== "일자형") : (!f.form || i.type === f.form))
    && (!f.brand || i.brand === f.brand) && (!f.mall || i.mall === f.mall)
    && words.every((w) => `${i.brand} ${i.line} ${i.name}`.toLowerCase().includes(w)));
  const out = makeGroups(pool);
  if (f.sort === "price") {
    out.forEach((g) => { g.list.sort((a, b) => a.price - b.price); g.best = g.list[0]; });
    out.sort((a, b) => a.best.price - b.best.price);
  } else if (f.sort === "cut") out.sort((a, b) => avgCut(b.best) - avgCut(a.best) || a.best.unit - b.best.unit);
  else out.sort((a, b) => a.best.unit - b.best.unit);
  return out;
}

function renderView() {
  const view = $("view");
  if (state.tab === "deal") {
    const deals = data.items.filter((i) => i.posted && (!state.deal.kind || i.kind === state.deal.kind)).sort((a, b) => (a.posted < b.posted ? 1 : -1));
    view.innerHTML = deals.length ? `<p class="count">최근 14일 핫딜 ${deals.length}개, 최신순. 이미 끝난 딜이 있을 수 있어요.</p><div class="list">${deals.slice(0, shown).map((d) =>
      `<article class="row"><div class="top"><span class="rank" aria-hidden="true">🔥</span><div><h2>${esc(d.name)}</h2><p class="meta">${esc(d.mall)}, ${day(d.posted)}</p>${d.check ? badges({check: true, kind: ""}) : ""}</div>
      <div class="price"><strong>${d.price ? won(d.price) : "가격 확인"}</strong><small>${d.unit ? unitText(d) : ""}</small></div></div><div class="actions">${link(d, "buy", "핫딜 보러 가기")}</div></article>`).join("")}</div>
      ${deals.length > shown ? `<button type="button" class="wide" data-more>더 보기 (${deals.length - shown}개 남음)</button>` : ""}`
      : `<p class="empty">최근 14일 안에 올라온 핫딜이 없어요.</p>`;
    return;
  }
  if (state.tab === "fav") {
    const keys = Object.keys(state.favs);
    const have = groups.filter((g) => keys.includes(g.key)).sort((a, b) => a.key.localeCompare(b.key));
    const lost = keys.filter((k) => !have.some((g) => g.key === k));
    view.innerHTML = (have.length ? `<p class="count">찜한 제품 ${have.length}개의 지금 최저가</p><div class="list">${have.map((g) => groupRow(g, "★")).join("")}</div>` : "")
      + (lost.length ? `<p class="count">지금은 가격을 찾지 못한 제품</p><div class="list">${lost.map((k) => { const [t, brand, line, x, s] = k.split("|"); return `<article class="row"><h2>${esc([brand, line === "일반" ? "" : line, x, t === "f" ? FORMULA_STAGES[s] : `${s}단계`].filter(Boolean).join(" "))}</h2><div class="actions"><button type="button" class="ghost" data-fav="${esc(k)}">찜 해제</button></div></article>`; }).join("")}</div>` : "")
      || `<p class="empty">아직 찜한 제품이 없어요. 목록에서 찜 버튼을 눌러 보세요.</p>`;
    return;
  }
  const list = filtered();
  const f = state[state.tab];
  const names = state.tab === "diaper" ? DIAPER_STAGES : FORMULA_STAGES;
  view.innerHTML = list.length
    ? `<p class="count">${esc(names[f.stage] || "")} 제품 ${list.length}종</p><div class="list">${list.slice(0, shown).map((g, i) => groupRow(g, i + 1)).join("")}</div>
       ${list.length > shown ? `<button type="button" class="wide" data-more>더 보기 (${list.length - shown}종 남음)</button>` : ""}`
    : `<p class="empty">조건에 맞는 제품이 없어요. 브랜드나 검색어를 바꿔 보세요.</p>`;
}

function renderStatus() {
  const box = $("alert");
  if (!data.updated) return;
  const d = new Date(data.updated);
  const pad = (n) => String(n).padStart(2, "0");
  $("updated").textContent = `${day(data.updated)} ${pad(d.getHours())}:${pad(d.getMinutes())} 수집`;
  const old = data.sources.filter((s) => !s.ok_at || Date.now() - new Date(s.ok_at) > STALE_HOURS * 3600e3);
  box.hidden = !old.length;
  if (old.length) box.textContent = `자동 수집이 늦어지고 있어요: ${old.map((s) => `${s.label} 마지막 확인 ${s.ok_at ? day(s.ok_at) : "없음"}`).join(", ")}. 구매 전에 가격을 꼭 확인해 주세요.`;
  $("sources").innerHTML = `<ul>${data.sources.map((s) => `<li>${esc(s.label)}: ${s.count.toLocaleString("ko-KR")}개, 마지막 확인 ${s.ok_at ? day(s.ok_at) : "없음"}</li>`).join("")}</ul>`;
}
function render() {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tab === state.tab)));
  renderFilters();
  renderView();
}
function change() { shown = PAGE; saveState(); render(); }

async function load(manual) {
  const before = data.updated;
  const get = async (name) => {
    const res = await fetch(`data/${name}?t=${Date.now()}`, {cache: "no-store"});
    if (!res.ok) throw new Error(res.status);
    return res.json();
  };
  try {
    data = await get("prices.json");
    history = await get("history.json").catch(() => ({}));
    groups = makeGroups(data.items);
    renderStatus();
    render();
    if (manual) {
      const label = $("updated");
      label.textContent = before === data.updated ? "이미 최신이에요" : "새 가격을 불러왔어요";
      setTimeout(renderStatus, 1800);
    }
  } catch {
    $("alert").hidden = false;
    $("alert").textContent = "가격을 불러오지 못했어요. 인터넷 연결을 확인하고 다시 눌러 주세요.";
    if (!before) $("updated").textContent = "다시 시도";
  }
}

document.addEventListener("click", (e) => {
  const t = e.target.closest("button");
  if (!t) return;
  if (t.id === "refresh") return load(true);
  if (t.dataset.tab) { state.tab = t.dataset.tab; return change(); }
  if (t.dataset.set) {
    const v = t.dataset.value;
    state[state.tab][t.dataset.set] = t.dataset.set === "stage" ? Number(v) : v;
    const scroll = t.parentElement.scrollLeft, index = [...document.querySelectorAll("#filters .chips")].indexOf(t.parentElement);
    change();
    const row = document.querySelectorAll("#filters .chips")[index];
    if (row) { row.scrollLeft = scroll; row.querySelector(`[data-value="${CSS.escape(v)}"]`)?.focus({preventScroll: true}); }
    return;
  }
  if (t.dataset.fav) {
    const key = t.dataset.fav;
    if (key in state.favs) delete state.favs[key];
    else state.favs[key] = groups.find((g) => g.key === key)?.best.unit ?? null;
    saveState(); return renderView();
  }
  if (t.dataset.open) {
    const key = t.dataset.open;
    if (!opened.delete(key)) opened.add(key);
    return renderView();
  }
  if ("more" in t.dataset) { shown += PAGE; renderView(); }
});
document.addEventListener("change", (e) => {
  if (e.target.matches("select[data-set]")) { state[state.tab][e.target.dataset.set] = e.target.value; change(); }
});
document.addEventListener("input", (e) => {
  if (e.target.id === "q") { state[state.tab].q = e.target.value; shown = PAGE; renderView(); }
});
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && data.updated && Date.now() - new Date(data.updated) > 3600e3) load(false);
});
load(false);
