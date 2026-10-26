import { route, state } from "../data/state.js";
import { renderHouseholds, renderInvite, renderLogin } from "../screens/account.js";
import { renderAddFood } from "../screens/add-food.js";
import { renderPlan } from "../screens/home.js";
import { renderFood, renderPantry } from "../screens/inventory.js";
import { renderMeal, renderMealPlan } from "../screens/meals.js";
import { renderFamily } from "../screens/profile.js";
import { renderRecipe, renderRecipes } from "../screens/recipes.js";
import { renderShopping } from "../screens/shopping.js";
import { householdSwitcher } from "./components.js";
import { screenElement } from "./dom.js";

export function render() {

  // Restore default spacing
  screenElement.classList.remove("no-tabs");

  if (!state.user) return renderLogin();

  // Display household selection when either navigated to households or no household selected yet
  if (route.name === "households" || !state.household) return renderHouseholds();

  const screens = {
    plan: renderPlan,
    pantry: renderPantry,
    food: renderFood,
    "add-food": renderAddFood,
    meals: renderMealPlan,
    meal: renderMeal,
    recipes: renderRecipes,
    recipe: renderRecipe,
    shopping: renderShopping,
    family: renderFamily,
    invite: renderInvite
  };

  (screens[route.name] || renderPlan)();

  // Add household switcher to the top of the screen
  screenElement.insertAdjacentHTML("afterbegin", householdSwitcher());

}
