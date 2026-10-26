import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, foodRow } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenElement } from "../ui/dom.js";
import { escapeHtml, mealLabel, todayISO } from "../utils/format.js";

export function renderHome() {
  tabbar("home");
  const stock = availableStorage();
  const unplanned = state.unplanned;
  const opened = stock.filter(item => item.is_opened || item.is_leftover);
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  const nextMeal = planned.filter(meal => meal.meal_date >= todayISO())
    .sort((first, second) => first.meal_date.localeCompare(second.meal_date))[0];
  const recipe = state.recipes.find(item => item.recipe_id === nextMeal?.recipe_id) || state.recipes[0];
  screenElement.innerHTML = `
    ${header("FoodPlan", `<button class="icon-btn" data-go="add-food">${ICONS.plus}</button>`)}
    <section class="banner">${ICONS.leaf}<h3>Let's transform how we eat and fight food waste.</h3>
      <div class="stats"><div><strong>${unplanned.length}</strong><span>food to plan</span></div><div><strong>${opened.length}</strong><span>opened / leftover</span></div><div><strong>${planned.length}</strong><span>meals planned</span></div></div>
    </section>
    <div class="section-head"><h2>Food to plan</h2><button class="link" data-go="inventory">See all</button></div>
    <div class="food-list">${unplanned.slice(0, 3).map(foodRow).join("") || '<p class="card muted">No unreserved food. Add food or review your meals.</p>'}</div>
    <div class="section-head"><h2>Opened & leftovers</h2><button class="link" data-go="inventory">Inventory ›</button></div>
    <div class="food-list">${opened.slice(0, 2).map(foodRow).join("") || '<p class="card muted">No opened food or leftovers recorded.</p>'}</div>
    <div class="section-head"><h2>Next meal</h2><button class="link" data-go="meals">View meals ›</button></div>
    ${nextMeal ? `<button class="card next-meal" data-go="meal" data-id="${nextMeal.meal_id}"><span class="meal-symbol">${ICONS.meals}</span><div><strong>${escapeHtml(nextMeal.description)}</strong><p class="tiny">${escapeHtml(nextMeal.meal_date)} · ${mealLabel(nextMeal.meal_type)}</p></div><span>›</span></button>` : '<button class="card next-meal" data-go="add-meal"><span>Plan your next meal</span><span>＋</span></button>'}
    <button class="hero-card recipe-day mt12" data-go="${recipe ? "recipe" : "recipes"}" ${recipe ? `data-id="${recipe.recipe_id}"` : ""}><div class="body"><strong>${recipe ? "From your recipes" : "Your recipe collection"}</strong><p class="food-meta">${recipe ? escapeHtml(recipe.name) : "Save recipes to use in your meal plan"} ›</p></div></button>`;
}
