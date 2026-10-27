import { route, state } from "../data/state.js";
import { renderHouseholds, renderInvite, renderLogin } from "../screens/account.js";
import { renderAddFood } from "../screens/add-food.js";
import { renderPlan } from "../screens/home.js";
import { renderFood, renderPantry } from "../screens/inventory.js";
import { renderMeal, renderMealPlan } from "../screens/meals.js";
import { renderFamily } from "../screens/profile.js";
import { renderRecipe, renderRecipes } from "../screens/recipes.js";
import { renderShopping } from "../screens/shopping.js";
import { screenEl } from "../ui/dom.js";

// 路由分發器：根據 route.name 決定呼叫哪個 render 函式。
// 所有頁面函式都只做一件事：往 #screen 寫 HTML，然後綁定這一頁需要的事件。
export function render() {
  // 每次渲染先清掉"無底部導航"的標記，具體頁面需要時會重新加上。
  screenEl.classList.remove("no-tabs");
  // 未登入：無論 hash 是什麼，都只顯示登入/註冊頁。
  if (!state.user) return renderLogin();
  // 已登入但還沒選 household：強制回到 household 選擇頁。
  if (route.name === "households" || !state.household) return renderHouseholds();
  const screens = {
    plan: renderPlan, pantry: renderPantry, food: renderFood, "add-food": renderAddFood,
    meals: renderMealPlan, meal: renderMeal, recipes: renderRecipes, recipe: renderRecipe,
    shopping: renderShopping, family: renderFamily, invite: renderInvite
  };
  (screens[route.name] || renderPlan)();
}
