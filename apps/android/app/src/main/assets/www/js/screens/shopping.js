import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, foodRow, emptyState } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenElement } from "../ui/dom.js";

export function renderShopping() {
  tabbar("shopping");
  const stock = availableStorage();
  const opened = stock.filter(storage => storage.is_opened || storage.is_leftover);
  screenElement.innerHTML = `${header("Shopping & pantry check")}
    <section class="hero shopping-hero">${ICONS.leaf}<div class="hero-kicker">${ICONS.shopping}<span>Before you buy</span></div><h2>Shop your kitchen first.</h2><p>Check quantities and planned meals before adding more.</p><div class="hero-stats three"><div class="hero-stat"><strong>${stock.length}</strong><span>at home</span></div><div class="hero-stat"><strong>${state.unplanned.length}</strong><span>food to plan</span></div><div class="hero-stat"><strong>${state.meals.filter(meal => meal.status === "PLANNED").length}</strong><span>meals planned</span></div></div></section>
    ${stock.length ? "" : emptyState("Start with what you have", "Record food at home before checking what to buy.", "Add food at home", "add-food")}
    <div class="section-head"><h2>Opened & leftovers</h2><button class="link" data-go="inventory">See all</button></div>
    <div class="food-list">${opened.slice(0, 3).map(foodRow).join("") || '<p class="card muted">No opened food or leftovers recorded.</p>'}</div>
    <div class="section-head"><h2>Food still to plan</h2><button class="link" data-go="meals">Meals ›</button></div>
    <div class="food-list">${state.unplanned.slice(0, 3).map(foodRow).join("") || '<p class="card muted">No unreserved food.</p>'}</div>
    <button class="btn btn-primary mt16 mb16" data-go="inventory">Check inventory</button>
    <p class="muted">Shopping lists are not available yet.</p>`;
}
