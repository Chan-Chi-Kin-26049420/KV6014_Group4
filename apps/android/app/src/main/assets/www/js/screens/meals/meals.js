import { route } from "../../data/state.js";
import { compareMeals, getMeals } from "../../services/meals.js";
import { getRecipes } from "../../services/recipes.js";
import { ICONS } from "../../ui/assets.js";
import { header, mealNavigation, tabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addDaysISO, dateFromISO, enumLabel, escapeHtml, plural, shortDateLabel, todayISO } from "../../utils/format.js";

export function renderMeals() {

  tabbar("meals");

  // A chosen date shows that day; otherwise upcoming meals, or past meals when asked
  const selectedDate = route.params.date || "";
  const showPast = !selectedDate && route.params.view === "past";
  const frame = `
    ${header("Meals", `<button class="pill" data-go="add-meal" data-date="${escapeHtml(selectedDate || todayISO())}">${ICONS.plus} Add meal</button>`)}
    ${mealNavigation("meals")}`;

  loadScreen({ frame, label: "Loading meals…" }, async () => {

    const [meals, recipes] = await Promise.all([getMeals(), getRecipes()]);
    return { meals, recipes };

  }, data => showMeals(frame, { selectedDate, showPast }, data));

}

function showMeals(frame, { selectedDate, showPast }, { meals, recipes }) {

  const today = todayISO();
  const shown = meals
    .filter(meal => selectedDate ? meal.meal_date === selectedDate : showPast ? meal.meal_date < today : meal.meal_date >= today)
    .sort(compareMeals);

  // Past meals read from the most recent backwards
  if (showPast) {
    shown.reverse();
  }

  const dates = [...new Set(shown.map(meal => meal.meal_date))];
  const recipeNames = new Map(recipes.map(recipe => [recipe.recipe_id, recipe.name]));
  const title = selectedDate
    ? `${plural(shown.length, "meal")} on ${shortDateLabel(selectedDate)}`
    : plural(shown.length, showPast ? "past meal" : "upcoming meal");
  const switchView = selectedDate || showPast
    ? '<button class="link" data-go="meals">Show upcoming</button>'
    : '<button class="link" data-go="meals" data-view="past">Show past meals</button>';

  paint(`
    ${frame}
    ${dayStrip(selectedDate, meals)}

    <div class="date-picker" id="date-picker" hidden>
      <div class="field"><label for="meal-date">Go to a date</label><input id="meal-date" type="date" value="${escapeHtml(selectedDate)}"></div>
    </div>

    <div class="meal-view row between gap8"><strong>${title}</strong>${switchView}</div>

    ${dates.map(date => `
      <div class="section-head"><h2>${shortDateLabel(date)}</h2></div>
      <div class="meal-list">${shown.filter(meal => meal.meal_date === date).map(meal => mealCard(meal, recipeNames)).join("")}</div>`).join("")
      || `<p class="card muted mt16">${emptyText(selectedDate, showPast)}</p>`}`);

  bindMeals();

}

function emptyText(selectedDate, showPast) {

  if (selectedDate) {
    return "No meals for this date.";
  }

  return showPast ? "No past meals yet." : "No upcoming meals. Add a meal to get started.";

}

// Three days at a time, starting today; past meals are under "Show past meals"
const STRIP_DAYS = 3;

function dayStrip(selectedDate, meals) {

  const today = todayISO();
  const latestStart = selectedDate && selectedDate > today ? selectedDate : today;
  const start = latestStart > addDaysISO(today, STRIP_DAYS - 1) ? latestStart : today;
  const days = Array.from({ length: STRIP_DAYS }, (_, index) => addDaysISO(start, index));
  const mealDates = new Set(meals.filter(meal => meal.status === "PLANNED").map(meal => meal.meal_date));
  const earlier = start > today ? (addDaysISO(start, -STRIP_DAYS) < today ? today : addDaysISO(start, -STRIP_DAYS)) : "";
  const heading = `${shortDateLabel(days[0])} to ${shortDateLabel(days[STRIP_DAYS - 1])}`;

  return `
    <div class="week-heading">
      <button class="icon-btn ghost" ${earlier ? `data-go="meals" data-date="${earlier}"` : "disabled"} aria-label="Earlier days">${ICONS.back}</button>
      <strong>${heading}</strong>
      <button class="icon-btn ghost" data-go="meals" data-date="${addDaysISO(start, STRIP_DAYS)}" aria-label="Later days">${ICONS.forward}</button>
      <button class="icon-btn blue" id="pick-date" aria-label="Choose a date" aria-expanded="false">${ICONS.calendar}</button>
    </div>
    <div class="calendar">
      ${days.map(key => {
        const date = dateFromISO(key);
        const name = key === today ? "Today" : key === addDaysISO(today, 1) ? "Tomorrow" : date.toLocaleDateString(undefined, { weekday: "long" });
        return `<button class="day ${selectedDate === key ? "active" : ""} ${mealDates.has(key) ? "has" : ""}" data-go="meals" data-date="${key}" aria-pressed="${selectedDate === key}" ${key === today ? 'aria-current="date"' : ""}><span>${name}</span>${date.getDate()} ${date.toLocaleDateString(undefined, { month: "short" })}<span>${mealDates.has(key) ? "Meals planned" : "&nbsp;"}</span></button>`;
      }).join("")}
    </div>`;

}

function mealCard(meal, recipeNames) {

  const recipeName = meal.recipe_id ? recipeNames.get(meal.recipe_id) || "Linked recipe" : "";

  return `
    <button class="meal-card" data-go="meal" data-id="${meal.meal_id}">
      <span class="meal-emoji" aria-hidden="true">${ICONS.meals}</span>
      <div class="meal-card-body">
        <p class="tiny meal-type-pill">${enumLabel(meal.meal_type)}</p>
        <strong>${escapeHtml(meal.description)}</strong>
        <p class="tiny mt8">${recipeName ? escapeHtml(recipeName) : "View meal and reserved food"}</p>
      </div>
      <span class="pill">${enumLabel(meal.status)}</span>
    </button>`;

}

function bindMeals() {

  // The calendar icon shows or hides the date picker
  const toggle = $("#pick-date");
  const picker = $("#date-picker");

  toggle.onclick = () => {
    picker.hidden = !picker.hidden;
    toggle.setAttribute("aria-expanded", String(!picker.hidden));
    if (!picker.hidden) {
      $("#meal-date").focus();
    }
  };

  $("#meal-date").onchange = event => go("meals", { date: event.target.value }, false);

}
