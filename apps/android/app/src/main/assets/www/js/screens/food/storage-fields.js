import { FOOD_STATES, locationOptions } from "../../data/options.js";
import { checkField, selectField } from "../../ui/fields.js";
import { escapeHtml } from "../../utils/format.js";

// Location, state and flags shared by the add and edit food forms
// Locations are chips to tap, with a box to type a new one
export function storageFields(storage = {}, { locations = [] } = {}) {

  const location = storage.storage_location || "";

  return `
    <fieldset class="field choice">
      <legend>Storage location</legend>
      <div class="location-chips">
        ${locationOptions(locations).map(option => `
          <button class="chip ${option === location ? "active" : ""}" type="button" data-location="${escapeHtml(option)}" aria-pressed="${option === location}">${escapeHtml(option)}</button>`).join("")}
      </div>
      <input id="location" name="location" value="${escapeHtml(location)}" maxlength="100" aria-label="Storage location" placeholder="Or type another place">
    </fieldset>
    ${selectField("Food state", { id: "food-state", name: "foodState", value: storage.food_state || "RAW", options: FOOD_STATES })}
    ${checkField("Opened", { name: "opened", checked: storage.is_opened })}
    ${checkField("Leftover", { name: "leftover", checked: storage.is_leftover })}`;

}

// Tapping a chip fills the box, tapping it again clears it; typing marks the chip with that name
export function bindStorageFields(form) {

  const chips = [...form.querySelectorAll("[data-location]")];

  const markChosen = () => {
    for (const chip of chips) {
      const chosen = chip.dataset.location.toLowerCase() === form.location.value.trim().toLowerCase();
      chip.classList.toggle("active", chosen);
      chip.setAttribute("aria-pressed", String(chosen));
    }
  };

  for (const chip of chips) {
    chip.onclick = () => {
      form.location.value = chip.classList.contains("active") ? "" : chip.dataset.location;
      markChosen();
    };
  }

  form.location.oninput = markChosen;

}

export function readStorageFields(form) {

  return {
    storage_location: form.location.value.trim() || null,
    food_state: form.foodState.value,
    is_opened: form.opened.checked,
    is_leftover: form.leftover.checked
  };

}
