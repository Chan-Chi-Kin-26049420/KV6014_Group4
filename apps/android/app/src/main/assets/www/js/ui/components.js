import { state } from "../data/state.js";
import { nameOf } from "../services/food.js";
import { ICONS, emoji, photoImg, photoStyle } from "./assets.js";
import { tabbarEl, toastEl } from "./dom.js";
import { escapeHtml, qtyLabel, addedLabel } from "../utils/format.js";

// ===== 共用 UI 元件 =====
// 這些函式只返回 HTML 字串，不直接操作 DOM（除了 toast）。
// 頁面把元件拼進 innerHTML，再統一綁定事件，結構清晰也方便複用。

// 全域提示條：重複呼叫會重置計時器，3.5 秒後自動消失。
export function toast(message) {
  toastEl.hidden = false;
  toastEl.textContent = message;
  clearTimeout(toastEl._timer);
  toastEl._timer = setTimeout(() => { toastEl.hidden = true; }, 3500);
}

// 一級頁面的大標題（左標題 + 右操作按鈕 + 上方小字 eyebrow）。
export function header(title, right = "", eyebrow = "") {
  return `<header class="page-header">
    <div class="page-heading">${eyebrow ? `<p class="eyebrow">${escapeHtml(eyebrow)}</p>` : ""}<h1>${title}</h1></div>
    <div class="header-actions">${right}</div>
  </header>`;
}

// 二級頁面的頂部欄：返回按鈕 + 居中標題 + 可選右側操作。
export function topbar(title, right = "") {
  return `<header class="topbar"><button class="icon-btn" data-act="back" aria-label="Go back">${ICONS.back}</button><h2>${title}</h2>${right || '<span class="topbar-spacer"></span>'}</header>`;
}

// 底部 5 個主導航；active 決定哪個高亮，aria-current 讓螢幕閱讀器知道目前頁。
export function tabbar(active) {
  const tabs = [
    ["plan", "Home", ICONS.plan],
    ["pantry", "Inventory", ICONS.recipes],
    ["meals", "Meals", ICONS.meals],
    ["shopping", "Shop", ICONS.shopping],
    ["family", "Family", ICONS.profile]
  ];
  tabbarEl.hidden = false;
  tabbarEl.innerHTML = tabs.map(([id, label, icon]) =>
    `<button class="tab ${id === active ? "active" : ""}" data-go="${id}" ${id === active ? 'aria-current="page"' : ""}>${icon}<span>${label}</span></button>`
  ).join("");
}

export function animateScreen() {}

export function foodThumb(name) {
  return `<div class="thumb" style="${photoStyle(name)}">${photoImg(name)}<span class="thumb-emoji" aria-hidden="true">${emoji(name)}</span></div>`;
}

// 食物狀態標籤。優先順序從上到下：
// 已吃掉/已丟棄是最終狀態；然後才是剩菜、已開封、已煮熟、新鮮。
export function foodStatus(storage) {
  if (storage.status === "CONSUMED") return { label: "Used", tone: "" };
  if (storage.status === "DISCARDED") return { label: "Discarded", tone: "warn" };
  if (storage.is_leftover) return { label: "Leftover", tone: "warn" };
  if (storage.is_opened) return { label: "Opened", tone: "soon" };
  if (storage.food_state === "COOKED") return { label: "Cooked", tone: "soon" };
  return { label: "Fresh", tone: "ok" };
}

export function statusTag(storage) {
  const status = foodStatus(storage);
  return `<span class="tag ${status.tone}">${status.label}</span>`;
}

// 列表行：左邊縮圖，中間名稱/數量/位置，右邊箭頭。
// data-go + data-id 由全域點選處理器識別，點選後跳到食物詳情。
export function foodRow(storage) {
  const name = nameOf(storage);
  return `<button class="food-row food-link" data-go="food" data-id="${storage.storage_id}">
    ${foodThumb(name)}
    <span class="food-row-body">
      <span class="row between gap8"><span class="food-name">${escapeHtml(name)}</span>${statusTag(storage)}</span>
      <span class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)} · ${escapeHtml(storage.storage_location || "No location")}</span>
    </span>
    <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
  </button>`;
}

// 網格卡片：用於 Inventory 的兩列布局，比 foodRow 展示更大的圖片。
export function foodCard(storage) {
  const name = nameOf(storage);
  return `<button class="food-card" data-go="food" data-id="${storage.storage_id}">
    ${foodThumb(name)}
    <span class="food-card-body">
      <span class="food-name">${escapeHtml(name)}</span>
      <span class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)}</span>
      <span class="row between gap8 food-card-foot">${statusTag(storage)}<span class="tiny">${escapeHtml(storage.storage_location || "—")}</span></span>
    </span>
  </button>`;
}

// 區塊標題，右側可選一個"檢視全部"連結。
export function sectionHead(title, linkLabel = "", linkRoute = "") {
  return `<div class="section-head"><h2>${escapeHtml(title)}</h2>${linkLabel
    ? `<button class="link" data-go="${linkRoute}">${escapeHtml(linkLabel)} ${ICONS.chevron}</button>`
    : ""}</div>`;
}

// 頂部"目前家庭 + Switch"按鈕；點選回到家庭選擇頁。
export function householdSwitcher() {
  const name = state.household?.display_name || "Household";
  return `<button class="household-switch" data-go="households" aria-label="${escapeHtml(`${name} — switch household`)}">
    <span class="hs-home" aria-hidden="true">${ICONS.plan}</span>
    <span class="hs-name">${escapeHtml(name)}</span>
    <span class="hs-switch">Switch</span>
  </button>`;
}

// 空狀態：標題 + 說明 + 可選操作按鈕，可選顯示冰箱插畫。
export function emptyState({ title, text, actionLabel = "", actionGo = "", fridge = false }) {
  const action = actionLabel
    ? `<button class="btn btn-primary mt16" data-go="${actionGo}">${ICONS.plus}${escapeHtml(actionLabel)}</button>`
    : "";
  return `<section class="empty">${fridge ? `<div class="fridge">${ICONS.fridge}</div>` : ""}
    <h3>${escapeHtml(title)}</h3><p class="muted">${escapeHtml(text)}</p>${action}</section>`;
}

// 載入骨架屏：資料還沒回來時先佔位，避免頁面突然跳動。
export function skeletonGrid(count = 4) {
  return `<div class="food-grid">${Array.from({ length: count }).map(() =>
    `<div class="skeleton-card"><div class="skeleton skeleton-photo"></div><div class="skeleton skeleton-line w80"></div><div class="skeleton skeleton-line w50"></div></div>`
  ).join("")}</div>`;
}

export function skeletonList(count = 3) {
  return `<div class="card card-pad">${Array.from({ length: count }).map(() =>
    `<div class="skeleton-row"><div class="skeleton skeleton-thumb"></div><div class="grow"><div class="skeleton skeleton-line w70"></div><div class="skeleton skeleton-line w40 mt8"></div></div></div>`
  ).join("")}</div>`;
}

// 兩個小資訊塊，用於食物詳情的"位置 / 狀態 / 預留 / 剩菜"。
export function infoTile(label, value) {
  return `<div class="info-tile"><span>${escapeHtml(label)}</span><strong>${value}</strong></div>`;
}

export function addedMeta(storage) {
  return `<span class="tiny">${addedLabel(storage.created_at)}</span>`;
}
