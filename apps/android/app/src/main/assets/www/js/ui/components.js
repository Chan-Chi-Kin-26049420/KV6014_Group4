import { state } from "../data/state.js";
import { escapeHtml, qtyLabel } from "../utils/format.js";
import { ICONS, emoji, photoImg, photoStyle } from "./assets.js";
import { screenElement, tabbarElement, toastElement } from "./dom.js";

// Page layout

export function householdSwitcher() {

  const name = escapeHtml(state.household.display_name);

  return `
    <button class="household-switch" data-go="households" aria-label="${name} — switch household">
      <span class="hs-home" aria-hidden="true">${ICONS.home}</span><span class="hs-name">${name}</span><span class="hs-switch">Switch ▾</span>
    </button>`;

}

// Titles are HTML, so callers escape any user text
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

// Forms and detail flows use the full screen without the tab bar
export function hideTabbar() {

  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");

}

export function sectionHead(title, action = "") {

  return `<div class="section-head"><h2>${escapeHtml(title)}</h2>${action}</div>`;

}

export function heroStats(stats) {

  return `<div class="hero-stats ${stats.length === 3 ? "three" : ""}">${stats.map(([value, label]) => `<div class="hero-stat"><strong>${value}</strong><span>${label}</span></div>`).join("")}</div>`;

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

  return `<div class="thumb" style="${photoStyle(name)}">${photoImg(name)}<span class="thumb-emoji" aria-hidden="true">${emoji(name)}</span></div>`;

}

export function statusTag(storage) {

  let label = storage.food_state === "COOKED" ? "Cooked" : "Raw";
  let tone = "ok";

  // Show the state that most needs attention
  if (storage.status === "CONSUMED") {
    label = "Consumed";
  } else if (storage.status === "DISCARDED") {
    label = "Discarded";
    tone = "warn";
  } else if (storage.is_leftover) {
    label = "Leftover";
    tone = "soon";
  } else if (storage.is_opened) {
    label = "Opened";
    tone = "soon";
  }

  return `<span class="tag ${tone}">${label}</span>`;

}

function foodRow(storage) {

  const name = escapeHtml(storage.name);

  return `
    <button class="food-row food-link" data-go="food" data-id="${storage.storage_id}">
      ${foodImage(storage.name)}
      <span class="food-row-body">
        <span class="row between gap8"><span class="food-name">${name}</span>${statusTag(storage)}</span>
        <span class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)} · ${escapeHtml(storage.storage_location || "No location")}</span>
      </span>
      <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
    </button>`;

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

  return `
    <div class="loading-placeholder" role="status">
      <p class="muted mb12">${escapeHtml(label)}</p>
      <div class="skeleton skeleton-line" aria-hidden="true"></div>
      <div class="skeleton skeleton-line" aria-hidden="true"></div>
    </div>`;

}
