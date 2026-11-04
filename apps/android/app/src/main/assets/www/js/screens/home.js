import { getFoodStock, openedStorage } from "../services/food.js";
import { getInvitations } from "../services/households.js";
import { getMeals, nextPlannedMeal, plannedMeals } from "../services/meals.js";
import { getRecipes } from "../services/recipes.js";
import { ICONS } from "../ui/assets.js";
import { addFoodButton, emptyState, foodList, header, heroStats, mutedCard, sectionHead, tabbar } from "../ui/components.js";
import { loadScreen, paint } from "../ui/screen.js";
import { enumLabel, escapeHtml, plural } from "../utils/format.js";

export function renderHome() {

  tabbar("home");

  const frame = header("FoodPlan", addFoodButton());

  loadScreen({ frame, label: "Loading your household…" }, async () => {

    const [stock, meals, recipes, invitations] = await Promise.all([
      getFoodStock({ unplanned: true }),
      getMeals(),
      getRecipes(),
      getInvitations()
    ]);

    return { stock, meals, recipes, invitations };

  }, data => showHome(frame, data));

}

function showHome(frame, { stock, meals, recipes, invitations }) {

  const opened = openedStorage(stock.available);
  const nextMeal = nextPlannedMeal(meals);
  const recipe = recipes.find(item => item.recipe_id === nextMeal?.recipe_id) || recipes[0];

  paint(`
    ${frame}
    ${invitations.length ? `<button class="btn btn-soft mb16" data-go="households">View ${plural(invitations.length, "household invitation")}</button>` : ""}

    <section class="hero">
      ${ICONS.leaf}
      <div class="hero-kicker">${ICONS.leafSmall}<span>Good food, well used</span></div>
      <h2>Make the most of what you already have.</h2>
      <p>Plan meals around your food and keep good food out of the bin.</p>
      ${heroStats([
        [stock.unplanned.length, "food to plan"],
        [opened.length, "opened / leftover"],
        [plannedMeals(meals).length, "meals planned"],
        [stock.available.length, "in stock"]
      ])}
    </section>

    <button class="btn btn-soft mt16" data-go="updates">Write a food or meal update</button>

    ${sectionHead("Food to plan", '<button class="link" data-go="inventory">See all</button>')}
    ${foodList(stock.unplanned.slice(0, 3), emptyState("No food waiting for a plan", "Add food or review your existing meal reservations.", "Add food to your household", "add-food"))}

    ${sectionHead("Opened & leftovers", '<button class="link" data-go="inventory">Inventory ›</button>')}
    ${foodList(opened.slice(0, 2), mutedCard("No opened food or leftovers recorded."))}

    ${sectionHead("Next meal", '<button class="link" data-go="meals">View meals ›</button>')}
    ${nextMealCard(nextMeal)}
    ${recipeCard(recipe)}

    <button class="mini-hero mt16" data-go="shopping">
      ${ICONS.leaf}
      <h2>Check the kitchen first</h2>
      <p class="muted">Review food and reservations before buying more.</p>
      <span class="link mt8">Open shopping check ${ICONS.chevron}</span>
    </button>`);

}

function nextMealCard(meal) {

  if (!meal) {
    return '<button class="meal-card next-meal" data-go="add-meal"><span>Plan your next meal</span><span>＋</span></button>';
  }

  return `
    <button class="meal-card next-meal" data-go="meal" data-id="${meal.meal_id}">
      <span class="meal-emoji">${ICONS.meals}</span>
      <div class="meal-card-body"><strong>${escapeHtml(meal.description)}</strong><p class="tiny">${escapeHtml(meal.meal_date)} · ${enumLabel(meal.meal_type)}</p></div>
      <span>›</span>
    </button>`;

}

// Show the next meal's recipe, otherwise any saved recipe
function recipeCard(recipe) {

  return `
    <button class="mini-hero recipe-day mt16" data-go="${recipe ? "recipe" : "recipes"}" ${recipe ? `data-id="${recipe.recipe_id}"` : ""}>
      <div class="body">
        <strong>${recipe ? "From your recipes" : "Your recipe collection"}</strong>
        <p class="food-meta">${recipe ? escapeHtml(recipe.name) : "Save recipes to use in your meal plan"} ›</p>
      </div>
    </button>`;

}
