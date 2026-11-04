import { route, state } from "../data/state.js";
import { renderHouseholds, renderInvite, renderLogin } from "../screens/account.js";
import { renderAddFood } from "../screens/add-food.js";
import { renderAddMeal } from "../screens/add-meal.js";
import { renderAddRecipe } from "../screens/add-recipe.js";
import { renderManageHousehold } from "../screens/manage-household.js";
import { renderHome } from "../screens/home.js";
import { renderFood, renderInventory } from "../screens/inventory.js";
import { renderMeal, renderMeals } from "../screens/meals.js";
import { renderProfile } from "../screens/profile.js";
import { renderRecipe, renderRecipes } from "../screens/recipes.js";
import { renderShopping } from "../screens/shopping.js";
import { renderUpdates } from "../screens/updates.js";
import { householdSwitcher } from "./components.js";
import { screenElement } from "./dom.js";

export function render() {

  // Restore default spacing
  screenElement.classList.remove("no-tabs");

  if (!state.user) return renderLogin();

  // Display household selection when either navigated to households or no household selected yet
  if (route.name === "households" || !state.household) return renderHouseholds();

  const screens = {
    home: renderHome,
    inventory: renderInventory,
    food: renderFood,
    "add-food": renderAddFood,
    meals: renderMeals,
    "add-meal": renderAddMeal,
    "add-recipe": renderAddRecipe,
    meal: renderMeal,
    recipes: renderRecipes,
    recipe: renderRecipe,
    shopping: renderShopping,
    updates: renderUpdates,
    "manage-household": renderManageHousehold,
    profile: renderProfile,
    invite: renderInvite
  };

  (screens[route.name] || renderHome)();

  // Add household switcher to the top of the screen
  screenElement.insertAdjacentHTML("afterbegin", householdSwitcher());

}
