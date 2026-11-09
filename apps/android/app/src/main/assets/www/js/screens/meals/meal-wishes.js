import { route } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { getMeal, getMealAllocations, getMealAttendance, getMealWishes, isUpcomingMeal } from "../../services/meals.js";
import { getSharedFoodPreferences } from "../../services/preferences.js";
import { getRecipe } from "../../services/recipes.js";
import { sectionHead, tabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { reservedFoods } from "./meal-detail.js";
import { eatingPreferences, preferenceSection } from "./meal-preferences.js";
import { bindWishes, wishForm, wishRow } from "./wishes.js";

// What members would like for a meal, the food preferences of those eating, and recipe ideas for both
export function renderMealWishes() {

  tabbar("meals");

  const mealId = route.params.id;

  loadScreen({ frame: topbar("What members want"), label: "Loading wishes…" }, async () => {

    const [meal, allocations, attendance, stock, wishes, preferences] = await Promise.all([
      getMeal(mealId),
      getMealAllocations(mealId),
      getMealAttendance(mealId),
      getFoodStock(),
      getMealWishes(mealId),
      getSharedFoodPreferences()
    ]);
    const recipe = meal.recipe_id ? await getRecipe(meal.recipe_id) : null;

    return { meal, recipe, reserved: reservedFoods(allocations, stock.available), eaters: eatingPreferences(preferences, attendance), wishes };

  }, showWishes);

}

function showWishes({ meal, recipe, reserved, eaters, wishes }, isCurrent) {

  // Wishes and recipes can only change while the meal is still to come
  const upcoming = isUpcomingMeal(meal);

  paint(`
    ${topbar("What members want")}
    <p class="muted mb16">${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}</p>

    <div class="list-card" id="wishes">
      ${wishes.map(wish => wishRow(wish, eaters)).join("") || `<p class="muted wish-empty">${upcoming ? "Nobody has asked for anything yet." : "No wishes for this meal."}</p>`}
      ${upcoming ? wishForm() : ""}
    </div>
    ${upcoming ? `<button class="btn btn-outline mt12" data-go="meal-ideas" data-id="${meal.meal_id}">${recipe ? "Find a different recipe" : "Find recipes"}</button>` : ""}

    ${sectionHead("Food preferences")}
    ${preferenceSection(eaters, reserved, recipe)}`);

  bindWishes($("#wishes"), meal.meal_id, isCurrent);

}
