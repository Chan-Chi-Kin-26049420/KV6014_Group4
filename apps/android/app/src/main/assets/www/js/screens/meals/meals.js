import { route } from "../../data/state.js";
import { compareMeals, getMeals } from "../../services/meals.js";
import { getRecipes } from "../../services/recipes.js";
import { ICONS } from "../../ui/assets.js";
import { header, mealNavigation, sectionHead, tabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addDaysISO, dateFromISO, enumLabel, escapeHtml, shortDateLabel, todayISO } from "../../utils/format.js";

const STRIP_DAYS = 3;

const MEAL_EMOJI = { BREAKFAST: "🍳", LUNCH: "🥪", DINNER: "🍲", SNACK: "🍎" };

export function renderMeals() {

  tabbar("meals");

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

function dayPlan(date, meals, recipeNames) {

  const dayMeals = meals.filter(meal => meal.meal_date === date).sort(compareMeals);

  return `
    ${sectionHead(dayName(date), `<button class="link" data-go="add-meal" data-date="${date}">Add</button>`)}
    ${dayMeals.length
      ? `<div class="meal-list">${dayMeals.map(meal => mealCard(meal, recipeNames)).join("")}</div>`
      : `<div class="meal-list empty-day"><p class="muted">Nothing planned.</p></div>`}`;

}

function pastMeals(meals, recipeNames) {

  const today = todayISO();
  const past = meals.filter(meal => meal.meal_date < today).sort(compareMeals).reverse();
  const dates = [...new Set(past.map(meal => meal.meal_date))];

  return dates.map(date => {
    const dayMeals = past.filter(meal => meal.meal_date === date);
    return `
      ${sectionHead(shortDateLabel(date), `<span class="tiny">${dayMeals.length} ${dayMeals.length === 1 ? "meal" : "meals"}</span>`)}
      <div class="meal-list">${dayMeals.map(meal => mealCard(meal, recipeNames)).join("")}</div>`;
  }).join("")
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

function dayStrip(start, selectedDate, meals) {

  const today = todayISO();
  const days = Array.from({ length: STRIP_DAYS }, (_, index) => addDaysISO(start, index));
  const mealCounts = new Map();

  for (const meal of meals) {
    mealCounts.set(meal.meal_date, (mealCounts.get(meal.meal_date) || 0) + 1);
  }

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
        const count = mealCounts.get(key) || 0;
        // Tapping the chosen day again goes back to all three days
        return `<button class="day ${selected ? "active" : ""} ${count ? "has" : ""}" data-go="meals" data-start="${start}" ${selected ? "" : `data-date="${key}"`} aria-pressed="${selected}" ${key === today ? 'aria-current="date"' : ""}><span>${name}</span>${date.getDate()} ${date.toLocaleDateString(undefined, { month: "short" })}<span>${count ? `${count} ${count === 1 ? "meal" : "meals"}` : "No meals"}</span></button>`;
      }).join("")}
    </div>`;

}

function mealCard(meal, recipeNames) {

  const recipeName = meal.recipe_id ? recipeNames.get(meal.recipe_id) || "Linked recipe" : "";
  const status = meal.status === "COMPLETED"
    ? '<span class="tag ok">Completed</span>'
    : meal.status === "CANCELLED" ? '<span class="tag">Cancelled</span>' : "";

  return `
    <button class="meal-card" data-go="meal" data-id="${meal.meal_id}">
      <span class="meal-emoji" aria-hidden="true">${MEAL_EMOJI[meal.meal_type] || "🍽️"}</span>
      <div class="meal-card-body">
        <p class="meal-type">${enumLabel(meal.meal_type)}</p>
        <strong>${escapeHtml(meal.description)}</strong>
        <p class="meal-meta">${eatingLabel(meal.attending_count)}${recipeName ? ` · ${escapeHtml(recipeName)}` : ""}</p>
      </div>
      <span class="meal-card-end">${status}<span class="chev" aria-hidden="true">${ICONS.chevron}</span></span>
    </button>`;

}

function eatingLabel(count = 0) {

  return count === 1 ? "1 person eating" : `${count} people eating`;

}

function bindMeals() {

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
