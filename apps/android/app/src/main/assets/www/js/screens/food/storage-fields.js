import { FOOD_STATES, locationOptions } from "../../data/options.js";
import { checkField, inputField, selectField } from "../../ui/fields.js";

// Location, state and flags shared by the add and edit food forms
export function storageFields(storage = {}, { locations = [], locationPlaceholder = "" } = {}) {

  return `
    ${inputField("Storage location", {
      id: "location", name: "location", value: storage.storage_location || "", options: locationOptions(locations),
      attributes: `maxlength="100" ${locationPlaceholder ? `placeholder="${locationPlaceholder}"` : ""}`
    })}
    ${selectField("Food state", { id: "food-state", name: "foodState", value: storage.food_state || "RAW", options: FOOD_STATES })}
    ${checkField("Opened", { name: "opened", checked: storage.is_opened })}
    ${checkField("Leftover", { name: "leftover", checked: storage.is_leftover })}`;

}

export function readStorageFields(form) {

  return {
    storage_location: form.location.value.trim() || null,
    food_state: form.foodState.value,
    is_opened: form.opened.checked,
    is_leftover: form.leftover.checked
  };

}
