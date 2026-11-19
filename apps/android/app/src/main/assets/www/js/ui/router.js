import { route, state } from "../data/state.js";
import { renderEditAccount } from "../screens/account/edit-account.js";
import { renderFoodPreferences } from "../screens/account/food-preferences.js";
import { renderHouseholds } from "../screens/account/households.js";
import { renderInvite } from "../screens/account/invite.js";
import { renderLogin } from "../screens/account/login.js";
import { renderManageHousehold } from "../screens/account/manage-household.js";
import { renderMembers } from "../screens/account/members.js";
import { renderNotifications } from "../screens/account/notifications.js";
import { renderProfile } from "../screens/account/profile.js";
import { renderAddFood } from "../screens/food/add-food.js";
import { renderConvertFood } from "../screens/food/convert-food.js";
import { renderEditFood } from "../screens/food/edit-food.js";
import { renderFood } from "../screens/food/food-detail.js";
import { renderFoodHistory } from "../screens/food/food-history.js";
import { renderInventory } from "../screens/food/inventory.js";
import { renderShortFood } from "../screens/food/short-food.js";
import { renderUseFood } from "../screens/food/use-food.js";
import { renderHome } from "../screens/home.js";
import { renderAddMeal } from "../screens/meals/add-meal.js";
import { renderEditMeal } from "../screens/meals/edit-meal.js";
import { renderFinishMeal } from "../screens/meals/finish-meal.js";
import { renderMeal } from "../screens/meals/meal-detail.js";
import { renderMealHistory } from "../screens/meals/meal-history.js";
import { renderMealIdeas } from "../screens/meals/meal-ideas.js";
import { renderMealWishes } from "../screens/meals/meal-wishes.js";
import { renderMeals } from "../screens/meals/meals.js";
import { renderPlanMeal } from "../screens/meals/plan-meal.js";
import { renderReserveFood } from "../screens/meals/reserve-food.js";
import { renderAddRecipe } from "../screens/recipes/add-recipe.js";
import { renderRecipe } from "../screens/recipes/recipe-detail.js";
import { renderRecipeIdeas } from "../screens/recipes/recipe-ideas.js";
import { renderRecipes } from "../screens/recipes/recipes.js";
import { renderAddShoppingItem } from "../screens/shopping/add-shopping-item.js";
import { renderAddShoppingPlan, renderEditShoppingPlan } from "../screens/shopping/plan-form.js";
import { renderShoppingPlan } from "../screens/shopping/shopping-plan.js";
import { renderShoppingTrip } from "../screens/shopping/shopping-trip.js";
import { renderShopping } from "../screens/shopping/shopping.js";
import { renderUpdates } from "../screens/updates/updates.js";
import { topbar } from "./components.js";
import { screenElement } from "./dom.js";

const SCREENS = {
  home: renderHome,
  inventory: renderInventory,
  food: renderFood,
  "food-history": renderFoodHistory,
  "edit-food": renderEditFood,
  "use-food": renderUseFood,
  "short-food": renderShortFood,
  "add-food": renderAddFood,
  "convert-food": renderConvertFood,
  meals: renderMeals,
  meal: renderMeal,
  "meal-wishes": renderMealWishes,
  "meal-history": renderMealHistory,
  "add-meal": renderAddMeal,
  "edit-meal": renderEditMeal,
  "reserve-food": renderReserveFood,
  "meal-ideas": renderMealIdeas,
  "plan-meal": renderPlanMeal,
  "finish-meal": renderFinishMeal,
  recipes: renderRecipes,
  recipe: renderRecipe,
  "add-recipe": renderAddRecipe,
  "recipe-ideas": renderRecipeIdeas,
  shopping: renderShopping,
  "shopping-plan": renderShoppingPlan,
  "add-shopping-item": renderAddShoppingItem,
  "add-shopping-plan": renderAddShoppingPlan,
  "edit-shopping-plan": renderEditShoppingPlan,
  "shopping-trip": renderShoppingTrip,
  updates: renderUpdates,
  profile: renderProfile,
  "edit-account": renderEditAccount,
  notifications: renderNotifications,
  "food-preferences": renderFoodPreferences,
  "manage-household": renderManageHousehold,
  members: renderMembers,
  invite: renderInvite
};

export function render() {

  // Restore default spacing
  screenElement.classList.remove("no-tabs");

  if (!state.user) {
    return renderLogin();
  }

  if (route.name === "households" || !state.household) {
    return renderHouseholds();
  }

  const screen = SCREENS[route.name];

  if (screen) {
    screen();
  } else {
    renderMissingScreen();
  }

}

function renderMissingScreen() {

  screenElement.innerHTML = `
    ${topbar("Not found")}
    <section class="card">
      <p class="muted">This screen is not available. It may be an old link.</p>
      <button class="btn btn-primary mt16" type="button" data-go="home">Go home</button>
    </section>`;

}
