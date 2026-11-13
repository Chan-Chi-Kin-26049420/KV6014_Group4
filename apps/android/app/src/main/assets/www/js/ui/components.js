import { state } from "../data/state.js";
import { escapeHtml, qtyLabel } from "../utils/format.js";
import { ICONS, emoji, tintStyle } from "./assets.js";
import { screenElement, tabbarElement, toastElement } from "./dom.js";

// Page layout

export function householdSwitcher() {

  const name = escapeHtml(state.household.display_name);

  return `
    <button class="household-switch" data-go="households" aria-label="${name} — switch household">
      <span class="hs-home" aria-hidden="true">${ICONS.home}</span><span class="hs-name">${name}</span><span class="hs-switch">Switch ▾</span>
    </button>`;

}

export function header(title, right = "") {

  return `<header class="page-header"><div class="page-heading"><h1>${title}</h1></div><div class="header-actions">${right}</div></header>`;

}

export function topbar(title, right = "") {

  return `<div class="topbar"><button class="icon-btn" data-act="back" aria-label="Go back">${ICONS.back}</button><h2>${title}</h2>${right || '<span class="topbar-spacer"></span>'}</div>`;

}

export function tabbar(active) {

  const tabs = [
    ["home", "Home", ICONS.home],
    ["inventory", "Inventory", ICONS.inventory],
    ["meals", "Meals", ICONS.meals],
    ["shopping", "Shopping", ICONS.shopping],
    ["profile", "Profile", ICONS.profile]
  ];

  tabbarElement.hidden = false;
  tabbarElement.innerHTML = tabs.map(([id, label, icon]) => `
    <button class="tab ${id === active ? "active" : ""}" data-go="${id}" ${id === active ? 'aria-current="page"' : ""}>
      <span class="tab-icon">${icon}</span>
      <span>${label}</span>
    </button>`).join("");

}

export function hideTabbar() {

  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");

}

export function sectionHead(title, action = "") {

  return `<div class="section-head"><h2>${escapeHtml(title)}</h2>${action}</div>`;

}

// A row in a list card that opens another page
export function linkRow(route, label, extra = "", id = "") {

  return `<button class="profile-link" data-go="${route}"${id ? ` data-id="${id}"` : ""}><span>${escapeHtml(label)}</span><span class="row gap8">${extra}<span class="chev">${ICONS.chevron}</span></span></button>`;

}

export function mealNavigation(active) {

  return `
    <div class="tabs-mini">
      <button class="${active === "meals" ? "on" : ""}" data-go="meals">Meals</button>
      <button class="${active === "recipes" ? "on" : ""}" data-go="recipes">Recipes</button>
    </div>`;

}

export function addFoodButton() {

  return `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`;

}

// Food records carry their item name from the food service

export function foodImage(name) {

  return `<div class="thumb" style="${tintStyle(name)}"><span class="thumb-emoji" aria-hidden="true">${emoji(name)}</span></div>`;

}

// Every state that applies is shown, such as both "Leftover" and "Cooked"
export function statusTags(storage) {

  const tags = [];

  if (storage.status !== "AVAILABLE") {
    tags.push(["", storage.status === "CONSUMED" ? "Used up" : "Discarded"]);
  } else {
    if (storage.is_leftover) {
      tags.push(["soon", "Leftover"]);
    }
    if (storage.is_opened) {
      tags.push(["soon", "Opened"]);
    }
    if (storage.food_state === "COOKED") {
      tags.push(["ok", "Cooked"]);
    }
    if (storage.is_converted) {
      tags.push(["blue", "Converted"]);
    }
    if (storage.frozen_at) {
      tags.push(["frozen", "Frozen"]);
    }
    if (!tags.length) {
      tags.push(["ok", "Unopened"]);
    }
  }

  return `<span class="tags">${tags.map(([tone, label]) => `<span class="tag ${tone}">${label}</span>`).join("")}</span>`;

}

function foodRow(storage) {

  const name = escapeHtml(storage.name);

  return `
    <button class="food-row food-link" data-go="food" data-id="${storage.storage_id}">
      ${foodImage(storage.name)}
      <span class="food-row-body">
        <span class="row between gap8"><span class="food-name">${name}</span>${statusTags(storage)}</span>
        <span class="food-meta">${amountLabel(storage)}</span>
        <span class="tiny">${escapeHtml(storage.storage_location || "No location")}</span>
      </span>
      <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
    </button>`;

}

function amountLabel(storage) {

  const total = Number(storage.current_quantity);
  const reserved = Number(storage.allocated_quantity);

  if (!reserved) {
    return qtyLabel(total, storage.unit);
  }

  if (reserved >= total) {
    return `${qtyLabel(total, storage.unit)}, all reserved for meals`;
  }

  return `${qtyLabel(total - reserved, storage.unit)} free of ${qtyLabel(total, storage.unit)}`;

}

export function fridgeNote(title, lines, tone = "") {

  return `
    <section class="fridge-note ${tone}" aria-label="${escapeHtml(title)}">
      <h2>${escapeHtml(title)}</h2>
      <ul>${lines.map(noteLine).join("")}</ul>
    </section>`;

}

function noteLine({ label, value, tone = "", go = "", id = "", view = "" }) {

  const content = `<span class="note-label">${escapeHtml(label)}</span><span class="note-value">${escapeHtml(value)}</span>`;

  if (!go) {
    return `<li class="${tone}"><span class="note-line">${content}</span></li>`;
  }

  return `<li class="${tone}"><button class="note-line" data-go="${go}" ${id ? `data-id="${escapeHtml(id)}"` : ""} ${view ? `data-view="${escapeHtml(view)}"` : ""}>${content}</button></li>`;

}

export function summaryBanner(title, stats, tone = "") {

  return `
    <section class="summary-banner${tone ? ` ${escapeHtml(tone)}` : ""}" aria-label="${escapeHtml(title)}">
      <h2>${escapeHtml(title)}</h2>
      <dl>${stats.map(([number, label]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(number)}</dd></div>`).join("")}</dl>
    </section>`;

}

export function foodList(records, empty) {

  return `<div class="food-list">${records.map(foodRow).join("") || empty}</div>`;

}

// Feedback

export function toast(message) {

  toastElement.hidden = false;
  toastElement.textContent = message;
  clearTimeout(toastElement._timer);
  toastElement._timer = setTimeout(() => {
    toastElement.hidden = true;
  }, 3500);

}

export function emptyState(title, text, actionLabel, actionRoute) {

  return `
    <section class="card empty-state">
      <h2>${escapeHtml(title)}</h2>
      <p class="muted mt8">${escapeHtml(text)}</p>
      <button class="btn btn-soft mt16" data-go="${escapeHtml(actionRoute)}">${escapeHtml(actionLabel)}</button>
    </section>`;

}

export function mutedCard(text) {

  return `<p class="card muted">${escapeHtml(text)}</p>`;

}

export function loadingPlaceholder(label) {

  const row = `
    <div class="skeleton-row">
      <div class="skeleton skeleton-thumb"></div>
      <div class="skeleton-lines"><div class="skeleton skeleton-line"></div><div class="skeleton skeleton-line"></div></div>
    </div>`;

  return `
    <div class="loading-placeholder" role="status">
      <p class="muted mb12">${escapeHtml(label)}</p>
      <div class="skeleton-card" aria-hidden="true">${row.repeat(3)}</div>
    </div>`;

}
