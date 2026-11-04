import { ATTENDANCE_STATUSES } from "../../data/options.js";
import { route, state } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { allocateFood, getMeal, getMealAllocations, getMealAttendance, saveMyAttendance } from "../../services/meals.js";
import { getRecipe } from "../../services/recipes.js";
import { header, tabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, selectField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { enumLabel, escapeHtml, qtyLabel } from "../../utils/format.js";

export function renderMeal() {

  tabbar("meals");

  const mealId = route.params.id;

  loadScreen({ frame: header("Meal"), label: "Loading meal…" }, async () => {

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
  const editable = meal.status === "PLANNED";

  paint(`
    ${header(escapeHtml(meal.description))}
    <p class="muted mb16">${meal.meal_date} · ${enumLabel(meal.meal_type)} · ${meal.status}</p>

    ${recipe || meal.remarks ? `
      <section class="card mb16">
        ${recipe ? `<button class="link" data-go="recipe" data-id="${recipe.recipe_id}">Recipe: ${escapeHtml(recipe.name)}</button>` : ""}
        ${meal.remarks ? `<p class="recipe-instructions mt8">${escapeHtml(meal.remarks)}</p>` : ""}
      </section>` : ""}

    <div class="card mb16"><h2 class="mb8">Attendance</h2>${attendanceSection(attendance, editable)}</div>
    <div class="card mb16"><h2 class="mb8">Reserved food</h2>${allocationList(allocations, stock)}</div>
    ${editable ? allocationForm(stock) : ""}

    <button class="btn btn-soft mt16" data-go="meals" data-date="${meal.meal_date}">Back to meals</button>`);

  if (editable) {
    bindMealForms(meal, isCurrent);
  }

}

function attendanceSection(responses, editable) {

  const mine = responses.find(response => response.user_id === state.user.user_id);
  const attending = responses.filter(response => response.attendance_status === "ATTENDING").length;
  const myResponse = mine ? enumLabel(mine.attendance_status) : "No response";

  return `
    <div id="attendance">
      <p class="muted mb12">${attending} attending · Your response: ${myResponse}</p>
      ${editable ? `
        <form id="attendance-form">
          ${selectField("Your attendance", { id: "attendance-status", name: "status", value: mine?.attendance_status, options: ATTENDANCE_STATUSES })}
          ${formError()}
          <button class="btn btn-soft mt12" type="submit">Save attendance</button>
        </form>` : ""}
    </div>`;

}

// Reserved food may have been used up since, so it is not always in the available stock
function allocationList(allocations, stock) {

  const stockById = new Map(stock.map(storage => [storage.storage_id, storage]));

  return `
    <div id="allocations">
      ${allocations.map(allocation => {
        const storage = stockById.get(allocation.storage_id);
        return `<p class="mb8">${escapeHtml(storage?.name || "Food record")} · ${escapeHtml(qtyLabel(allocation.allocated_quantity, storage?.unit))}</p>`;
      }).join("") || '<p class="muted">No food reserved.</p>'}
    </div>`;

}

function allocationForm(stock) {

  const storageOptions = stock.map(storage => [storage.storage_id, `${storage.name} (${storage.unit})`]);

  return `
    <form id="allocation-form" class="card">
      <h2 class="mb16">Reserve food</h2>
      ${selectField("Food", { id: "allocation-storage", name: "storage", options: storageOptions, placeholder: "Choose food", required: true })}
      ${inputField("Quantity in the selected food’s unit", { id: "allocation-quantity", name: "quantity", type: "number", required: true, attributes: 'min="0.01" step="0.01"' })}
      ${formError()}
      <button class="btn btn-primary mt16" type="submit">Reserve food</button>
    </form>`;

}

function bindMealForms(meal, isCurrent) {


  const attendance = $("#attendance-form");
  attendance.onsubmit = event => {

    event.preventDefault();

    submitForm(attendance, async () => {
      await saveMyAttendance(meal.meal_id, attendance.status.value);
      reloadScreen(isCurrent);
    });

  };

  const allocation = $("#allocation-form");
  allocation.onsubmit = event => {

    event.preventDefault();

    submitForm(allocation, async () => {
      await allocateFood(meal.meal_id, allocation.storage.value, allocation.quantity.value);
      reloadScreen(isCurrent);
    });

  };

}
