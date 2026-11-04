import { route, state } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { getMeal, getMealAllocations, getMealAttendance, saveMyAttendance } from "../../services/meals.js";
import { getRecipe } from "../../services/recipes.js";
import { sectionHead, tabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { enumLabel, escapeHtml, qtyLabel, todayISO } from "../../utils/format.js";

export function renderMeal() {

  tabbar("meals");

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Meal"), label: "Loading meal…" }, async () => {

    const [meal, allocations, attendance, stock] = await Promise.all([
      getMeal(mealId),
      getMealAllocations(mealId),
      getMealAttendance(mealId),
      getFoodStock()
    ]);
    const recipe = meal.recipe_id ? await getRecipe(meal.recipe_id) : null;

    return { meal, recipe, allocations, attendance, stock: stock.available };

  }, showMeal);

}

function showMeal({ meal, recipe, allocations, attendance, stock }, isCurrent) {

  // Attendance and reservations can only change while the meal is planned
  const planned = meal.status === "PLANNED";
  const canFinish = planned && meal.meal_date <= todayISO();

  paint(`
    ${topbar(escapeHtml(meal.description))}
    <div class="row between gap8 mb16"><p class="muted">${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type))}</p><span class="tag blue">${enumLabel(meal.status)}</span></div>

    ${planned ? `
      <div class="food-actions">
        <button class="btn btn-soft" data-go="reserve-food" data-id="${meal.meal_id}">Reserve food</button>
        <button class="btn ${canFinish ? "btn-primary" : "btn-soft"}" data-go="finish-meal" data-id="${meal.meal_id}" ${canFinish ? "" : "disabled"}>Mark finished</button>
      </div>
      ${canFinish ? "" : '<p class="tiny mb16">You can mark the meal finished on its day.</p>'}` : ""}

    ${recipe || meal.remarks ? `
      <section class="card mb16">
        ${recipe ? `<button class="link" data-go="recipe" data-id="${recipe.recipe_id}">Recipe: ${escapeHtml(recipe.name)}</button>` : ""}
        ${meal.remarks ? `<p class="recipe-instructions mt8">${escapeHtml(meal.remarks)}</p>` : ""}
      </section>` : ""}

    ${sectionHead("Who is eating")}
    <div class="card">${attendanceSection(attendance, planned)}</div>

    ${sectionHead("Reserved food")}
    <div class="card">${allocationList(allocations, stock)}</div>`);

  if (planned) {
    bindAttendance(meal, isCurrent);
  }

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

// Reserved food may have been used up since, so it is not always in the available stock
function allocationList(allocations, stock) {

  const stockById = new Map(stock.map(storage => [storage.storage_id, storage]));

  return `
    <div id="allocations">
      ${allocations.map(allocation => {
        const storage = stockById.get(allocation.storage_id);
        return `<p class="row between gap8 mb8"><span>${escapeHtml(storage?.name || "Food record")}</span><strong>${escapeHtml(qtyLabel(allocation.allocated_quantity, storage?.unit))}</strong></p>`;
      }).join("") || '<p class="muted">No food reserved yet.</p>'}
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
