import { route, state } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { getMeal, getMealAllocations, getMealAttendance, getMealChanges, getMealWishes, isUpcomingMeal, saveMyAttendance } from "../../services/meals.js";
import { getSharedFoodPreferences } from "../../services/preferences.js";
import { getRecipe } from "../../services/recipes.js";
import { foodImage, sectionHead, tabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { enumLabel, escapeHtml, plural, qtyLabel, todayISO } from "../../utils/format.js";
import { changeList } from "./meal-changes.js";
import { eatingPreferences, preferenceSection } from "./meal-preferences.js";
import { bindWishes, wishForm, wishRow } from "./wishes.js";

export function renderMeal() {

  tabbar("meals");

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Meal"), label: "Loading meal…" }, async () => {

    const [meal, allocations, attendance, stock, wishes, changes, preferences] = await Promise.all([
      getMeal(mealId),
      getMealAllocations(mealId),
      getMealAttendance(mealId),
      getFoodStock(),
      getMealWishes(mealId),
      getMealChanges(mealId),
      getSharedFoodPreferences()
    ]);
    const recipe = meal.recipe_id ? await getRecipe(meal.recipe_id) : null;

    return { meal, recipe, allocations, attendance, stock: stock.available, wishes, changes, preferences };

  }, showMeal);

}

// A picture for the kind of meal, on the meal colour
const MEAL_PICTURES = { BREAKFAST: "🍳", LUNCH: "🥪", DINNER: "🍲", SNACK: "🍎" };

function showMeal({ meal, recipe, allocations, attendance, stock, wishes, changes, preferences }, isCurrent) {

  // Attendance and reservations can only change while the meal is planned; wishes and recipes while it is still to come
  const planned = meal.status === "PLANNED";
  const upcoming = isUpcomingMeal(meal);
  const canFinish = planned && meal.meal_date <= todayISO();
  const reserved = reservedFoods(allocations, stock);
  const eaters = eatingPreferences(preferences, attendance);

  paint(`
    ${topbar("Meal", planned ? `<button class="pill" data-go="edit-meal" data-id="${meal.meal_id}">Edit</button>` : "")}
    ${mealHero(meal, recipe, attendance, reserved)}

    ${planned ? `
      <button class="btn ${canFinish ? "btn-primary" : "btn-soft"} mb8" data-go="finish-meal" data-id="${meal.meal_id}" ${canFinish ? "" : "disabled"}>Mark finished</button>
      ${canFinish ? "" : '<p class="tiny mb16">You can mark the meal finished from its day onwards.</p>'}` : ""}

    ${sectionHead("What members want")}
    <div class="list-card" id="wishes">
      ${wishes.map(wish => wishRow(wish, eaters)).join("") || `<p class="muted wish-empty">${upcoming ? "Nobody has asked for anything yet." : "No wishes for this meal."}</p>`}
      ${upcoming ? wishForm() : ""}
    </div>
    ${upcoming ? `<button class="btn btn-outline mt12" data-go="meal-ideas" data-id="${meal.meal_id}">${recipe ? "Find a different recipe" : "Find recipes"}</button>` : ""}

    ${sectionHead("Who is eating")}
    <div class="card">${attendanceSection(attendance, planned)}</div>

    ${sectionHead("Food preferences")}
    ${preferenceSection(eaters, reserved, recipe)}

    ${sectionHead("Reserved food", planned && reserved.length ? `<button class="pill" data-go="reserve-food" data-id="${meal.meal_id}">Edit</button>` : "")}
    ${reservedList(reserved, planned ? meal.meal_id : null)}

    ${sectionHead("Changes")}
    ${changeList(changes)}`);

  if (planned) {
    bindAttendance(meal, isCurrent);
  }

  bindWishes($("#wishes"), meal.meal_id, isCurrent);

}

// The meal at a glance: what, when, and how far the plan has got
function mealHero(meal, recipe, attendance, reserved) {

  const eating = attendance.filter(response => response.attendance_status === "ATTENDING").length;

  return `
    <section class="food-hero meal-hero">
      <div class="visual"><span class="big-emoji" aria-hidden="true">${MEAL_PICTURES[meal.meal_type] || "🍽️"}</span><span class="hero-tag"><span class="tag ${meal.status === "PLANNED" ? "blue" : meal.status === "COMPLETED" ? "ok" : ""}">${enumLabel(meal.status)}</span></span></div>
      <div class="hero-copy">
        <h2>${escapeHtml(meal.description)}</h2>
        <p class="muted mt4">${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type))}</p>
        <dl class="facts">
          <div><dt>Recipe</dt><dd>${recipe ? `<button class="link" data-go="recipe" data-id="${recipe.recipe_id}">${escapeHtml(recipe.name)}</button>` : "Not chosen yet"}</dd></div>
          <div><dt>Eating</dt><dd>${eating === 1 ? "1 person" : `${eating} people`}</dd></div>
          <div><dt>Reserved</dt><dd>${reserved.length ? plural(reserved.length, "food") : "Nothing yet"}</dd></div>
          ${meal.remarks ? `<div><dt>Remarks</dt><dd>${escapeHtml(meal.remarks)}</dd></div>` : ""}
        </dl>
      </div>
    </section>`;

}

// Two clear answers that save straight away; the chosen one is highlighted
function attendanceSection(responses, editable) {

  const mine = responses.find(response => response.user_id === state.user.user_id)?.attendance_status;
  const attending = responses.filter(response => response.attendance_status === "ATTENDING").length;
  const answer = (status, label) => `<button class="attendance-choice ${mine === status ? "on" : ""}" type="button" data-attendance="${status}" aria-pressed="${mine === status}">${label}</button>`;

  return `
    <div id="attendance">
      <p class="muted mb12">${attending === 1 ? "1 person" : `${attending} people`} eating at home${mine ? "" : ". You have not answered yet."}</p>
      ${editable ? `
        <div class="attendance-choices" role="group" aria-label="Are you eating at home?">
          ${answer("ATTENDING", "Eating at home")}
          ${answer("NOT_ATTENDING", "Not eating at home")}
        </div>
        ${formError()}` : `<p class="muted">Your answer: ${mine ? enumLabel(mine) : "No answer"}</p>`}
    </div>`;

}

// One line per food, adding up any separate reservations of it; reserved food may have been used up since,
// so it is not always in the available stock
function reservedFoods(allocations, stock) {

  const stockById = new Map(stock.map(storage => [storage.storage_id, storage]));
  const foods = new Map();

  for (const allocation of allocations) {
    const storage = stockById.get(allocation.storage_id);
    const food = foods.get(allocation.storage_id) || { name: storage?.name || "Food no longer at home", unit: storage?.unit, quantity: 0 };
    food.quantity += Number(allocation.allocated_quantity);
    foods.set(allocation.storage_id, food);
  }

  return [...foods.values()];

}

// Changing the food is one list, opened from the section's Edit, or Reserve food while there is none
function reservedList(foods, mealId) {

  return `
    <div class="list-card" id="allocations">
      ${foods.map(food => `
        <div class="reserved-row">
          ${foodImage(food.name)}
          <span>${escapeHtml(food.name)}</span><strong>${escapeHtml(qtyLabel(food.quantity, food.unit))}</strong>
        </div>`).join("") || `
        <div class="reserved-empty">
          <p class="muted">No food reserved yet.</p>
          ${mealId ? `<button class="btn btn-soft" data-go="reserve-food" data-id="${mealId}">Reserve food</button>` : ""}
        </div>`}
    </div>`;

}

function bindAttendance(meal, isCurrent) {

  const section = $("#attendance");

  section.querySelectorAll("[data-attendance]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {
      await saveMyAttendance(meal.meal_id, button.dataset.attendance);
      reloadScreen(isCurrent);
    }, section.querySelector(".error"));
  });

}
