import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, foodRow } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenEl } from "../ui/dom.js";

export function renderPlan() {
  tabbar("plan");
  const stock = availableStorage();
  const unplanned = state.unplanned;
  const opened = stock.filter(item => item.is_opened || item.is_leftover);
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  screenEl.innerHTML = `
    ${header("FoodPlan", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`)}
    <section class="banner">${ICONS.leaf}<h3>Make the most of what you have</h3>
      <div class="stats"><div><strong>${unplanned.length}</strong><span>with food to plan</span></div><div><strong>${opened.length}</strong><span>opened / leftover</span></div><div><strong>${planned.length}</strong><span>meals planned</span></div></div>
    </section>
    <div class="section-head"><h2>Food to plan</h2><button class="link" data-go="pantry">See inventory</button></div>
    <div class="card">${unplanned.slice(0, 5).map(foodRow).join("") || '<p class="muted">No unreserved food. Add food or review your planned meals.</p>'}</div>
    <div class="section-head"><h2>Opened & leftovers</h2></div>
    <div class="card mb16">${opened.slice(0, 4).map(foodRow).join("") || '<p class="muted">No opened food or leftovers recorded.</p>'}</div>
    <button class="btn btn-primary mb8" data-go="meals">Plan a meal</button>
    <button class="btn btn-soft" data-go="recipes">View household recipes</button>`;
}
