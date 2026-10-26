import { state } from "../data/state.js";
import { nameOf } from "../services/food.js";
import { ICONS, emoji, photoImg, photoStyle } from "./assets.js";
import { tabbarElement, toastElement } from "./dom.js";
import { escapeHtml, qtyLabel } from "../utils/format.js";

export function householdSwitcher() {
  return `<button class="household-switch" data-go="households"><span>${escapeHtml(state.household.display_name)}</span><span>Switch ▾</span></button>`;
}

export function header(title, right = "") {
  return `<div class="row between mb16"><h1>${title}</h1><div class="row gap8">${right}</div></div>`;
}

export function topbar(title, right = "") {
  return `<div class="topbar"><button class="icon-btn" data-act="back">${ICONS.back}</button><h2>${title}</h2>${right || '<span></span>'}</div>`;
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
  tabbarElement.innerHTML = tabs.map(([id, label, icon]) => 
    `<button class="tab ${id === active ? "active" : ""}" 
      data-go="${id}"><span class="tab-icon">${icon}</span>
      <span>${label}</span>
     </button>`).join("");
  
}

export function foodImage(name) {
  return `<div class="thumb" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>`;
}

export function foodRow(storage) {
  return `<button class="food-row food-link" data-go="food" data-id="${storage.storage_id}">
    ${foodImage(nameOf(storage))}
      <div>
        <div class="food-name">${escapeHtml(nameOf(storage))}</div>
        <div class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)} · ${escapeHtml(storage.storage_location || "No location")}</div>
      </div>
      <span class="pill">Details</span>
    </button>`;
}

export function toast(message) {
  toastElement.hidden = false;
  toastElement.textContent = message;
  clearTimeout(toastElement._timer);
  toastElement._timer = setTimeout(() => { toastElement.hidden = true; }, 3500);
}

export function mealNavigation(active) {
  return `<div class="tabs-mini">
    <button class="${active === "meals" ? "on" : ""}" data-go="meals">Meals</button>
    <button class="${active === "recipes" ? "on" : ""}" data-go="recipes">Recipes</button>
  </div>`;
}
