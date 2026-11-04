import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, foodRow, emptyState } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenElement } from "../ui/dom.js";
import { compareMeals, escapeHtml, mealLabel, todayISO } from "../utils/format.js";

export function renderHome() {
  tabbar("home");
  const stock = availableStorage();
  const unplanned = state.unplanned;
  const opened = stock.filter(item => item.is_opened || item.is_leftover);
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  const nextMeal = planned.filter(meal => meal.meal_date >= todayISO())
    .sort(compareMeals)[0];
  const recipe = state.recipes.find(item => item.recipe_id === nextMeal?.recipe_id) || state.recipes[0];
  screenElement.innerHTML = `
    ${header("FoodPlan", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`)}
    ${state.invitations.length ? `<button class="btn btn-soft mb16" data-go="households">View ${state.invitations.length} household invitation${state.invitations.length === 1 ? "" : "s"}</button>` : ""}
    <section class="hero">${ICONS.leaf}<div class="hero-kicker">${ICONS.leafSmall}<span>Good food, well used</span></div>
      <h2>Make the most of what you already have.</h2><p>Plan meals around your food and keep good food out of the bin.</p>
      <div class="hero-stats"><div class="hero-stat"><strong>${unplanned.length}</strong><span>food to plan</span></div><div class="hero-stat"><strong>${opened.length}</strong><span>opened / leftover</span></div><div class="hero-stat"><strong>${planned.length}</strong><span>meals planned</span></div><div class="hero-stat"><strong>${stock.length}</strong><span>in stock</span></div></div>
    </section>
    <button class="btn btn-soft mt16" data-go="updates">Write a food or meal update</button>
    <div class="section-head"><h2>Food to plan</h2><button class="link" data-go="inventory">See all</button></div>
    <div class="food-list">${unplanned.slice(0, 3).map(foodRow).join("") || emptyState("No food waiting for a plan", "Add food or review your existing meal reservations.", "Add food to your household", "add-food")}</div>
    <div class="section-head"><h2>Opened & leftovers</h2><button class="link" data-go="inventory">Inventory ›</button></div>
    <div class="food-list">${opened.slice(0, 2).map(foodRow).join("") || '<p class="card muted">No opened food or leftovers recorded.</p>'}</div>
    <div class="section-head"><h2>Next meal</h2><button class="link" data-go="meals">View meals ›</button></div>
    ${nextMeal ? `<button class="meal-card next-meal" data-go="meal" data-id="${nextMeal.meal_id}"><span class="meal-emoji">${ICONS.meals}</span><div class="meal-card-body"><strong>${escapeHtml(nextMeal.description)}</strong><p class="tiny">${escapeHtml(nextMeal.meal_date)} · ${mealLabel(nextMeal.meal_type)}</p></div><span>›</span></button>` : '<button class="meal-card next-meal" data-go="add-meal"><span>Plan your next meal</span><span>＋</span></button>'}
    <button class="mini-hero recipe-day mt16" data-go="${recipe ? "recipe" : "recipes"}" ${recipe ? `data-id="${recipe.recipe_id}"` : ""}><div class="body"><strong>${recipe ? "From your recipes" : "Your recipe collection"}</strong><p class="food-meta">${recipe ? escapeHtml(recipe.name) : "Save recipes to use in your meal plan"} ›</p></div></button>
    <button class="mini-hero mt16" data-go="shopping">${ICONS.leaf}<h2>Check the kitchen first</h2><p class="muted">Review food and reservations before buying more.</p><span class="link mt8">Open shopping check ${ICONS.chevron}</span></button>`;
}
