import { route } from "../../data/state.js";
import { compareMeals, getMeals } from "../../services/meals.js";
import { getRecipes } from "../../services/recipes.js";
import { ICONS } from "../../ui/assets.js";
import { header, mealNavigation, tabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addDaysISO, dateFromISO, enumLabel, escapeHtml, shortDateLabel, todayISO } from "../../utils/format.js";

// Three days at a time; past meals are under "Show past meals"
const STRIP_DAYS = 3;

export function renderMeals() {

  tabbar("meals");

  // The plan shows three days from a start day; tapping one of them shows only that day
  const today = todayISO();
  const showPast = route.params.view === "past";
  const start = route.params.start && route.params.start > today ? route.params.start : today;
  const selectedDate = !showPast && route.params.date && route.params.date >= start ? route.params.date : "";
  const frame = `
    ${header("Meals", `<button class="pill" data-go="add-meal" data-date="${escapeHtml(selectedDate || start)}">${ICONS.plus} Add meal</button>`)}
    ${mealNavigation("meals")}`;

  loadScreen({ frame, label: "Loading meals…" }, async () => {

    const [meals, recipes] = await Promise.all([getMeals(), getRecipes()]);
    return { meals, recipes };

  }, data => showMeals(frame, { start, selectedDate, showPast }, data));

}

function showMeals(frame, { start, selectedDate, showPast }, { meals, recipes }) {

  const recipeNames = new Map(recipes.map(recipe => [recipe.recipe_id, recipe.name]));
  const days = showPast ? [] : selectedDate ? [selectedDate] : Array.from({ length: STRIP_DAYS }, (_, index) => addDaysISO(start, index));

  paint(`
    ${frame}
    ${dayStrip(start, selectedDate, meals)}

    <div class="date-picker" id="date-picker" hidden>
      <div class="field"><label for="meal-date">Go to a date</label><input id="meal-date" type="date" min="${todayISO()}" value="${escapeHtml(selectedDate)}"></div>
    </div>

    ${showPast ? pastMeals(meals, recipeNames) : days.map(date => dayPlan(date, meals, recipeNames)).join("")}

    <div class="meal-view row between gap8 mt16">
      ${showPast
        ? '<button class="link" data-go="meals">Back to the plan</button>'
        : '<button class="link" data-go="meals" data-view="past">Show past meals</button>'}
    </div>`);

  bindMeals();

}

// One day of the plan: its meals in meal order, or a way to add one
function dayPlan(date, meals, recipeNames) {

  const dayMeals = meals.filter(meal => meal.meal_date === date).sort(compareMeals);

  return `
    <div class="section-head"><h2>${dayName(date)}</h2></div>
    ${dayMeals.length
      ? `<div class="meal-list">${dayMeals.map(meal => mealCard(meal, recipeNames)).join("")}</div>`
      : `<div class="meal-list empty-day"><p class="muted">Nothing planned.</p><button class="link" data-go="add-meal" data-date="${date}">Add meal</button></div>`}`;

}

// Past meals, the most recent first
function pastMeals(meals, recipeNames) {

  const today = todayISO();
  const past = meals.filter(meal => meal.meal_date < today).sort(compareMeals).reverse();
  const dates = [...new Set(past.map(meal => meal.meal_date))];

  return dates.map(date => `
    <div class="section-head"><h2>${shortDateLabel(date)}</h2></div>
    <div class="meal-list">${past.filter(meal => meal.meal_date === date).map(meal => mealCard(meal, recipeNames)).join("")}</div>`).join("")
    || '<p class="card muted mt16">No past meals yet.</p>';

}

function dayName(date) {

  const today = todayISO();

  if (date === today) {
    return `Today, ${shortDateLabel(date)}`;
  }

  if (date === addDaysISO(today, 1)) {
    return `Tomorrow, ${shortDateLabel(date)}`;
  }

  return shortDateLabel(date);

}

// [<] three days [>] [calendar]; the arrows move the days without choosing one
function dayStrip(start, selectedDate, meals) {

  const today = todayISO();
  const days = Array.from({ length: STRIP_DAYS }, (_, index) => addDaysISO(start, index));
  const mealDates = new Set(meals.filter(meal => meal.status === "PLANNED").map(meal => meal.meal_date));
  const earlier = start > today ? (addDaysISO(start, -STRIP_DAYS) < today ? today : addDaysISO(start, -STRIP_DAYS)) : "";
  const heading = `${shortDateLabel(days[0])} to ${shortDateLabel(days[STRIP_DAYS - 1])}`;

  return `
    <div class="week-heading">
      <button class="icon-btn ghost" ${earlier ? `data-go="meals" data-start="${earlier}"` : "disabled"} aria-label="Earlier days">${ICONS.back}</button>
      <strong>${heading}</strong>
      <button class="icon-btn ghost" data-go="meals" data-start="${addDaysISO(start, STRIP_DAYS)}" aria-label="Later days">${ICONS.forward}</button>
      <button class="icon-btn" id="pick-date" aria-label="Choose a date" aria-expanded="false">${ICONS.calendar}</button>
    </div>
    <div class="calendar">
      ${days.map(key => {
        const date = dateFromISO(key);
        const name = key === today ? "Today" : key === addDaysISO(today, 1) ? "Tomorrow" : date.toLocaleDateString(undefined, { weekday: "long" });
        const selected = selectedDate === key;
        // Tapping the chosen day again goes back to all three days
        return `<button class="day ${selected ? "active" : ""} ${mealDates.has(key) ? "has" : ""}" data-go="meals" data-start="${start}" ${selected ? "" : `data-date="${key}"`} aria-pressed="${selected}" ${key === today ? 'aria-current="date"' : ""}><span>${name}</span>${date.getDate()} ${date.toLocaleDateString(undefined, { month: "short" })}<span>${mealDates.has(key) ? "Meals planned" : "&nbsp;"}</span></button>`;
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
        <p class="tiny mt8">${eatingLabel(meal.attending_count)}${recipeName ? `, ${escapeHtml(recipeName)}` : ""}</p>
      </div>
      <span class="pill">${enumLabel(meal.status)}</span>
    </button>`;

}

function eatingLabel(count = 0) {

  return count === 1 ? "1 person eating" : `${count} people eating`;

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

  // A chosen date starts the three days and is shown on its own
  $("#meal-date").onchange = event => {
    if (event.target.value) {
      go("meals", { start: event.target.value, date: event.target.value }, false);
    }
  };

}
