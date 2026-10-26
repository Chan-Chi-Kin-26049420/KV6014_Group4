import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, foodRow } from "../ui/components.js";
import { screenElement } from "../ui/dom.js";

export function renderShopping() {
  tabbar("shopping");
  const opened = availableStorage().filter(storage => storage.is_opened || storage.is_leftover);
  screenElement.innerHTML = `${header("Shopping & pantry check")}
    <section class="banner"><h3>Check what you have before you shop</h3><p class="banner-note">Use what's already open and avoid duplicates.</p></section>
    <div class="section-head"><h2>Opened & leftovers</h2><button class="link" data-go="inventory">See all</button></div>
    <div class="food-list">${opened.slice(0, 3).map(foodRow).join("") || '<p class="card muted">No opened food or leftovers recorded.</p>'}</div>
    <div class="section-head"><h2>Food still to plan</h2><button class="link" data-go="meals">Meals ›</button></div>
    <div class="food-list">${state.unplanned.slice(0, 3).map(foodRow).join("") || '<p class="card muted">No unreserved food.</p>'}</div>
    <button class="btn btn-primary mt16 mb16" data-go="inventory">Check inventory</button>
    <p class="muted">Shopping lists are not available yet.</p>`;
}
