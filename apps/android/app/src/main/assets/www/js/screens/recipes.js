import { route, state } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, topbar, tabbar, householdSwitcher, toast } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenEl } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml, plural } from "../utils/format.js";

// ===== 食譜 =====
// 列表頁可直接新增食譜；詳情頁顯示步驟。
// 食譜只儲存名稱、步驟、份數，不儲存食材清單，所以它和庫存是"軟關聯"：
// 預留食材仍在 meal 詳情頁手動完成。

const RECIPE_EMOJI = ["🍲", "🥗", "🍳", "🍜", "🥘", "🍛", "🥣"];

export function renderRecipes() {
  tabbar("meals");
  screenEl.innerHTML = `${householdSwitcher()}
    ${header("Recipes", "", "Cook together")}
    <section class="mini-hero">
      ${ICONS.leaf}
      <p class="eyebrow">Household cookbook</p>
      <h2>Turn what you have into something good.</h2>
      <p class="muted">${state.recipes.length ? `${plural(state.recipes.length, "recipe")} saved for your household.` : "Save the meals you love so they are easy to plan again."}</p>
    </section>

    ${state.recipes.length ? `<div class="card card-list">${state.recipes.map((recipe, index) =>
      `<button class="recipe-card" data-go="recipe" data-id="${recipe.recipe_id}">
        <span class="recipe-thumb">${RECIPE_EMOJI[index % RECIPE_EMOJI.length]}</span>
        <span class="grow"><span class="food-name">${escapeHtml(recipe.name)}</span><span class="food-meta">${recipe.servings} servings</span><span class="food-meta">${escapeHtml(recipe.instructions.slice(0, 70))}${recipe.instructions.length > 70 ? "…" : ""}</span></span>
        <span class="chev" style="margin-top:20px">${ICONS.chevron}</span>
      </button>`).join("")}</div>` : `<section class="empty mb16">
        <div class="meal-emoji" style="margin:0 auto 10px;width:52px;height:52px;font-size:25px">🍲</div>
        <h3>No recipes yet</h3><p class="muted mt4">Add your first household recipe below.</p>
      </section>`}

    <details class="card mt16 details-card" ${state.recipes.length ? "" : "open"}>
      <summary>Add a recipe ${ICONS.chevron}</summary>
      <form id="recipe-form" class="mt16">
        <div class="field"><label for="recipe-name">Recipe name</label><input id="recipe-name" name="recipeName" required maxlength="200" placeholder="e.g. Spinach omelette"></div>
        <div class="field"><label for="recipe-instructions">Instructions</label><textarea id="recipe-instructions" name="instructions" required placeholder="Write the steps for your household."></textarea></div>
        <div class="field"><label for="recipe-servings">Servings</label><input id="recipe-servings" name="servings" type="number" min="1" step="1" value="2" required></div>
        <p class="error" role="alert" hidden></p>
        <button class="btn btn-primary" type="submit">${ICONS.plus}Save recipe</button>
      </form>
    </details>`;

  // 新增食譜：source_type 固定為 USER，表示是家庭自己建立的。
  // 建立成功後同時更新本地 state.recipes，再跳到詳情頁，不必重新請求列表。
  const form = $("#recipe-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const recipe = await apiRequest(householdPath("/recipes"), { method: "POST", body: {
        name: form.recipeName.value.trim(),
        instructions: form.instructions.value.trim(),
        servings: Number(form.servings.value),
        source_type: "USER"
      } });
      state.recipes.push(recipe);
      toast("Recipe saved.");
      go("recipe", { id: recipe.recipe_id });
    });
  };
}

export function renderRecipe() {
  tabbar("meals");
  // 詳情資料直接從已載入的 state.recipes 裡取，按索引迴圈分配 emoji。
  const recipe = state.recipes.find(item => item.recipe_id === route.params.id);
  if (!recipe) return go("recipes", {}, false);
  const index = state.recipes.indexOf(recipe);

  screenEl.innerHTML = `${topbar(escapeHtml(recipe.name))}
    <section class="mini-hero">
      ${ICONS.leaf}
      <div class="row gap12"><span class="recipe-thumb" style="background:#fff">${RECIPE_EMOJI[index % RECIPE_EMOJI.length]}</span>
        <div><p class="eyebrow">Household recipe</p><h2 style="max-width:100%">${escapeHtml(recipe.name)}</h2><p class="muted mt4">${recipe.servings} servings</p></div>
      </div>
    </section>
    <section class="card mb16"><h2 class="mb8">Instructions</h2><p class="recipe-instructions">${escapeHtml(recipe.instructions)}</p></section>
    <div class="tip mb16"><strong>${ICONS.leafSmall} Plan it in</strong>Add this recipe to a meal so the ingredients have a future use.</div>
    <button class="btn btn-primary" data-go="meals">Choose a meal</button>`;
}
