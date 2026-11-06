import { route } from "../../data/state.js";
import { getStorage, updateStorage } from "../../services/food.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { bindStorageFields, readStorageFields, storageFields } from "./storage-fields.js";
import { leaveFood } from "./short-food.js";

// Correct a food record: its quantity, where it is kept and its state
export function renderEditFood() {

  hideTabbar();

  loadScreen({ frame: topbar("Edit food"), label: "Loading food…" }, () => getStorage(route.params.id), (storage, isCurrent) => {

    paint(`
      ${topbar(`Edit ${escapeHtml(storage.name)}`)}
      <form id="edit-stock" class="card">
        ${inputField(`Quantity at home (${storage.unit})`, { id: "current-quantity", name: "quantity", type: "number", value: storage.current_quantity, required: true, attributes: 'min="0" step="0.01"' })}
        ${storageFields(storage, { locations: [storage.storage_location] })}
        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Save changes</button>
      </form>`);

    bindEditFood(storage, isCurrent);

  });

}

function bindEditFood(storage, isCurrent) {

  const form = $("#edit-stock");
  bindStorageFields(form);

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      // Send only the fields the user changed
      const changes = {};

      if (Number(form.quantity.value) !== Number(storage.current_quantity)) {
        changes.current_quantity = form.quantity.value;
      }

      for (const [key, value] of Object.entries(readStorageFields(form))) {
        if (value !== storage[key]) {
          changes[key] = value;
        }
      }

      if (!Object.keys(changes).length) {
        toast("No changes to save.");
        return;
      }

      const saved = await updateStorage(storage.storage_id, changes);

      if (isCurrent()) {
        toast("Changes saved.");
        leaveFood(saved);
      }

    });

  };

}
