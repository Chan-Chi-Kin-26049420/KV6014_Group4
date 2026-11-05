import { DIETS } from "../../data/options.js";
import { getHouseholds } from "../../services/households.js";
import { getMyFoodPreferences, updateMyFoodPreferences } from "../../services/preferences.js";
import { hideTabbar, sectionHead, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { checkField, formError, textAreaField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

// My own food needs, kept on my profile; each household sees them only if I share them with it
export function renderFoodPreferences() {

  hideTabbar();

  loadScreen({ frame: topbar("Food preferences"), label: "Loading your preferences…" }, async () => {

    const [preferences, households] = await Promise.all([getMyFoodPreferences(), getHouseholds()]);
    return { preferences, households };

  }, ({ preferences, households }, isCurrent) => {

    paint(`
      ${topbar("Food preferences")}
      <form id="preferences-form">
        ${sectionHead("Diets")}
        <div class="card">
          <div class="choice-chips" role="group" aria-label="Diets">
            ${DIETS.map(([value, label]) => `
              <label class="choice-chip"><input type="checkbox" name="diet" value="${value}" ${preferences.diets.includes(value) ? "checked" : ""}><span>${label}</span></label>`).join("")}
          </div>
        </div>

        ${sectionHead("Allergies")}
        <div class="card">${foodListField("allergies", "Food you are allergic to", "e.g. Peanuts", preferences.allergies)}
          <p class="tiny mt8">Recipe ideas with these foods are never suggested for meals you eat.</p>
        </div>

        ${sectionHead("Foods to avoid")}
        <div class="card">${foodListField("avoids", "Food you would rather not eat", "e.g. Mushrooms", preferences.avoids)}</div>

        ${sectionHead("Anything else")}
        <div class="card">${textAreaField("Note for whoever plans meals (optional)", { id: "preferences-notes", name: "notes", value: preferences.notes || "", attributes: 'maxlength="200"' })}</div>

        ${sectionHead("Who can see them")}
        <div class="card" id="preference-sharing">
          ${households.map(household => checkField(`Share with ${household.display_name}`, { name: "share", value: household.household_id, checked: preferences.shared_household_ids.includes(household.household_id) })).join("")}
          <p class="tiny mt8">Shared preferences show on meals and help AI Helper suggest recipes. Households you do not share with see nothing.</p>
        </div>

        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Save preferences</button>
      </form>`);

    bindFoodLists();
    bindPreferencesForm(isCurrent);

  });

}

// A list of food names: type one and add it, or remove one with its cross
function foodListField(name, label, placeholder, values) {

  return `
    <div class="food-list-field" data-list="${name}">
      <label class="field-label" for="add-${name}">${escapeHtml(label)}</label>
      <div class="add-food-name">
        <input id="add-${name}" type="text" maxlength="60" placeholder="${escapeHtml(placeholder)}" autocomplete="off">
        <button class="btn btn-soft" type="button" data-add="${name}">Add</button>
      </div>
      <div class="name-chips" data-chips="${name}">${values.map(nameChip).join("")}</div>
    </div>`;

}

function nameChip(value) {

  return `<span class="name-chip" data-value="${escapeHtml(value)}">${escapeHtml(value)}<button type="button" data-remove-name aria-label="Remove ${escapeHtml(value)}">×</button></span>`;

}

function listValues(name) {

  return [...document.querySelectorAll(`[data-chips="${name}"] .name-chip`)].map(chip => chip.dataset.value);

}

function bindFoodLists() {

  document.querySelectorAll("[data-list]").forEach(field => {

    const name = field.dataset.list;
    const input = field.querySelector("input");
    const add = () => {

      const value = input.value.trim();

      if (value && !listValues(name).some(existing => existing.toLowerCase() === value.toLowerCase())) {
        field.querySelector("[data-chips]").insertAdjacentHTML("beforeend", nameChip(value));
      }

      input.value = "";
      input.focus();

    };

    field.querySelector("[data-add]").onclick = add;

    // Enter adds the food rather than submitting the form
    input.onkeydown = event => {
      if (event.key === "Enter") {
        event.preventDefault();
        add();
      }
    };

    field.onclick = event => {
      if (event.target.matches("[data-remove-name]")) {
        event.target.closest(".name-chip").remove();
      }
    };

  });

}

function bindPreferencesForm(isCurrent) {

  const form = $("#preferences-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      // A name typed but not yet added still counts
      document.querySelectorAll("[data-add]").forEach(button => {
        if (button.closest("[data-list]").querySelector("input").value.trim()) {
          button.click();
        }
      });

      await updateMyFoodPreferences({
        diets: [...form.querySelectorAll('input[name="diet"]:checked')].map(input => input.value),
        allergies: listValues("allergies"),
        avoids: listValues("avoids"),
        notes: $("#preferences-notes").value.trim() || null,
        shared_household_ids: [...form.querySelectorAll('input[name="share"]:checked')].map(input => input.value)
      });

      if (isCurrent()) {
        toast("Food preferences saved.");
        goBack();
      }

    });

  };

}
