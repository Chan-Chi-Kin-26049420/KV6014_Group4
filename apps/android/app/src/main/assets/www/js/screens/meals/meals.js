import { route } from "../../data/state.js";
import { compareMeals, getMeals } from "../../services/meals.js";
import { getRecipes } from "../../services/recipes.js";
import { ICONS } from "../../ui/assets.js";
import { header, mealNavigation, tabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addDaysISO, dateFromISO, enumLabel, escapeHtml, plural, shortDateLabel, startOfWeekISO, todayISO } from "../../utils/format.js";

export function renderMeals() {

  tabbar("meals");

  // An empty date shows every planned date
  const selectedDate = route.params.date || "";
  const frame = `
    ${header("Meals", `<button class="pill" data-go="add-meal" data-date="${escapeHtml(selectedDate || todayISO())}">＋ Add meal</button>`)}
    ${mealNavigation("meals")}`;

  loadScreen({ frame, label: "Loading meals…" }, async () => {

    const [meals, recipes] = await Promise.all([getMeals(), getRecipes()]);
    return { meals, recipes };

  }, data => showMeals(frame, selectedDate, data));

}

function showMeals(frame, selectedDate, { meals, recipes }) {

  const shown = meals
    .filter(meal => !selectedDate || meal.meal_date === selectedDate)
    .sort(compareMeals);
  const dates = [...new Set(shown.map(meal => meal.meal_date))];
  const recipeNames = new Map(recipes.map(recipe => [recipe.recipe_id, recipe.name]));

  paint(`
    ${frame}
    ${weekCalendar(selectedDate, meals)}

    <div class="date-filter">
      <div class="field"><label for="meal-date">Choose date</label><input id="meal-date" type="date" value="${escapeHtml(selectedDate)}"></div>
      <button class="link" data-go="meals">All dates</button>
    </div>
    <div class="tip">${selectedDate ? shortDateLabel(selectedDate) : "All planned dates"} · ${plural(shown.length, "meal")}</div>

    ${dates.map(date => `
      <div class="section-head"><h2>${shortDateLabel(date)}</h2></div>
      <div class="meal-list">${shown.filter(meal => meal.meal_date === date).map(meal => mealCard(meal, recipeNames)).join("")}</div>`).join("")
      || `<p class="card muted mt16">${selectedDate ? "No meals for this date." : "No meals yet. Add a meal to get started."}</p>`}`);

  $("#meal-date").onchange = event => go("meals", { date: event.target.value }, false);

}

// Seven days from Monday, marking days that already have meals
function weekCalendar(selectedDate, meals) {

  const today = todayISO();
  const weekStart = startOfWeekISO(selectedDate || today);
  const mealDates = new Set(meals.map(meal => meal.meal_date));
  const days = Array.from({ length: 7 }, (_, index) => addDaysISO(weekStart, index));

  return `
    <div class="week-heading">
      <button class="icon-btn ghost" data-go="meals" data-date="${addDaysISO(weekStart, -7)}" aria-label="Previous week">‹</button>
      <div><strong>Plan once, eat well</strong><p class="tiny">${dateFromISO(weekStart).toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p></div>
      <button class="icon-btn ghost" data-go="meals" data-date="${addDaysISO(weekStart, 7)}" aria-label="Next week">›</button>
    </div>
    <div class="calendar">
      ${days.map(key => {
        const date = dateFromISO(key);
        return `<button class="day ${selectedDate === key ? "active" : ""} ${mealDates.has(key) ? "has" : ""}" data-go="meals" data-date="${key}" aria-label="${shortDateLabel(key)}" aria-pressed="${selectedDate === key}" ${key === today ? 'aria-current="date"' : ""}><span>${date.toLocaleDateString(undefined, { weekday: "short" })}</span>${date.getDate()}<span>${key === today ? "Today" : "·"}</span></button>`;
      }).join("")}
    </div>`;

}

function mealCard(meal, recipeNames) {

  const recipeName = meal.recipe_id ? recipeNames.get(meal.recipe_id) || "Linked recipe" : "";

  return `
    <button class="meal-card" data-go="meal" data-id="${meal.meal_id}">
      <span class="meal-emoji" aria-hidden="true">${ICONS.meals}</span>
      <div class="meal-card-body">
        <p class="tiny meal-type meal-type-pill">${enumLabel(meal.meal_type)}</p>
        <strong>${escapeHtml(meal.description)}</strong>
        <p class="tiny mt8">${recipeName ? escapeHtml(recipeName) : "View meal and reserved food"}</p>
      </div>
      <span class="pill">${enumLabel(meal.status)}</span>
    </button>`;

}
