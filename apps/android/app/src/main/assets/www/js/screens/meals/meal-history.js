import { route } from "../../data/state.js";
import { getMeal, getMealChanges } from "../../services/meals.js";
import { tabbar, topbar } from "../../ui/components.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { changeList } from "./meal-changes.js";

// Everything that changed about a meal, newest first
export function renderMealHistory() {

  tabbar("meals");

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Changes"), label: "Loading changes…" }, async () => {

    const [meal, changes] = await Promise.all([getMeal(mealId), getMealChanges(mealId)]);

    return { meal, changes };

  }, ({ meal, changes }) => paint(`
    ${topbar("Changes")}
    <p class="muted mb16">${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}</p>
    ${changeList(changes)}`));

}
