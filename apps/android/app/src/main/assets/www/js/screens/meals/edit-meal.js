import { MEAL_TYPES } from "../../data/options.js";
import { route } from "../../data/state.js";
import { cancelMeal, getMeal, isUpcomingMeal, updateMeal } from "../../services/meals.js";
import { hideTabbar, sectionHead, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, selectField, textAreaField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, todayISO } from "../../utils/format.js";
import { affectedList } from "./meal-changes.js";

// Rename or move a meal still to come, or cancel a planned meal and see what happens to its food
export function renderEditMeal() {

  hideTabbar();

  loadScreen({ frame: topbar("Edit meal"), label: "Loading meal…" }, () => getMeal(route.params.id), (meal, isCurrent) => {

    // A planned meal from an earlier day can still be cancelled, but no longer moved
    const upcoming = isUpcomingMeal(meal);

    paint(`
      ${topbar("Edit meal")}
      ${upcoming ? `
        <form id="edit-meal-form" class="card">
          ${inputField("Date", { id: "edit-meal-date", name: "mealDate", type: "date", value: meal.meal_date, required: true, attributes: `min="${todayISO()}"` })}
          ${inputField("Meal name", { id: "edit-meal-description", name: "description", value: meal.description, required: true, attributes: 'maxlength="200"' })}
          ${selectField("Meal type", { id: "edit-meal-type", name: "mealType", value: meal.meal_type, options: MEAL_TYPES })}
          ${textAreaField("Remarks (optional)", { id: "edit-meal-remarks", name: "remarks", value: meal.remarks || "" })}
          <p class="tiny mt8">Moving the meal to another day or meal keeps its reserved food and asks everyone again who is eating.</p>
          ${formError()}
          <button class="btn btn-primary mt16" type="submit">Save changes</button>
        </form>` : `<p class="muted mb16">${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}, can no longer be moved.</p>`}

      ${meal.status === "PLANNED" ? `
        ${sectionHead("Cancel this meal")}
        <div class="card" id="cancel-meal">
          <p class="muted">Its reserved food is freed and any wishes for it are turned down.</p>
          <button class="btn btn-outline mt12" type="button" data-cancel-step="ask">Cancel meal</button>
          <div class="cancel-confirm mt12" hidden>
            <p><strong>Cancel ${escapeHtml(meal.description)}?</strong> This cannot be undone.</p>
            <div class="idea-actions">
              <button class="btn btn-soft" type="button" data-cancel-step="keep">Keep meal</button>
              <button class="btn btn-danger" type="button" data-cancel-step="confirm">Yes, cancel</button>
            </div>
          </div>
          ${formError()}
        </div>` : ""}`);

    if (upcoming) {
      bindEditForm(meal, isCurrent);
    }

    if (meal.status === "PLANNED") {
      bindCancel(meal, isCurrent);
    }

  });

}

function bindEditForm(meal, isCurrent) {

  const form = $("#edit-meal-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      // Send only what changed
      const values = {
        meal_date: form.mealDate.value,
        meal_type: form.mealType.value,
        description: form.description.value.trim(),
        remarks: form.remarks.value.trim() || null
      };
      const changes = Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== (meal[key] ?? null)));

      if (!Object.keys(changes).length) {
        toast("No changes to save.");
        return;
      }

      await updateMeal(meal.meal_id, changes);

      if (isCurrent()) {
        toast(changes.meal_date || changes.meal_type ? "Meal moved. Everyone is asked again who is eating." : "Changes saved.");
        goBack();
      }

    });

  };

}

function bindCancel(meal, isCurrent) {

  const section = $("#cancel-meal");
  const ask = section.querySelector('[data-cancel-step="ask"]');
  const confirm = section.querySelector(".cancel-confirm");

  ask.onclick = () => {
    ask.hidden = true;
    confirm.hidden = false;
  };

  section.querySelector('[data-cancel-step="keep"]').onclick = () => {
    confirm.hidden = true;
    ask.hidden = false;
  };

  const button = section.querySelector('[data-cancel-step="confirm"]');
  button.onclick = () => submitForm(button, async () => {

    const result = await cancelMeal(meal.meal_id);

    if (isCurrent()) {
      showCancelled(result);
    }

  }, section.querySelector(".error"));

}

// What the cancellation freed, so the food can be planned again
function showCancelled({ meal, released }) {

  paint(`
    ${topbar("Meal cancelled")}
    <p class="mb16"><strong>${escapeHtml(meal.description)}</strong>, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}, is cancelled.</p>
    ${released.length ? affectedList(released) : '<p class="card muted mb16">No food was reserved for it.</p>'}
    ${released.some(food => !food.other_meals.length) ? '<button class="btn btn-primary" data-go="recipe-ideas">Find recipes for the freed food</button>' : ""}
    <button class="btn btn-soft mt8" data-go="meals">Back to meals</button>`);

}
