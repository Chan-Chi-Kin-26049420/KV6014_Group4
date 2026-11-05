import { categoryOptions, unitOptions } from "../../data/options.js";
import { rememberCurrentView } from "../../data/state.js";
import { createStorage, findItemByName, getFoodItems, getFoodStock } from "../../services/food.js";
import { ICONS } from "../../ui/assets.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { bindStorageFields, readStorageFields, storageFields } from "./storage-fields.js";

const FRAME = `
  ${topbar("Add food")}
  <section class="mini-hero">${ICONS.leaf}<h2>Add food you have at home</h2><p class="muted">It goes into your household's shared stock, ready to plan meals with.</p></section>`;

export function renderAddFood() {

  hideTabbar();

  // Food names, units, categories and locations already used by the household are offered as suggestions
  loadScreen({ frame: FRAME, label: "Loading your food list…" }, async () => {

    const [items, stock] = await Promise.all([getFoodItems(), getFoodStock()]);
    return { items, available: stock.available };

  }, showAddFood);

}

function showAddFood({ items, available }) {

  const units = unitOptions([...items.map(item => item.default_unit), ...available.map(storage => storage.unit)]);
  const categories = categoryOptions(items.map(item => item.category));
  const locations = available.map(storage => storage.storage_location);

  paint(`
    ${FRAME}
    <form id="add-form">
      <section class="card food-form-section">
        ${inputField("Food name", { id: "food-name", name: "foodName", required: true, options: [...new Set(items.map(item => item.name))], attributes: 'maxlength="100"' })}
        <div class="field-row">
          ${inputField("Quantity", { id: "quantity", name: "quantity", type: "number", required: true, attributes: 'min="0.01" step="0.01"' })}
          ${inputField("Unit", { id: "unit", name: "unit", required: true, options: units, attributes: 'maxlength="20" placeholder="e.g. g"' })}
        </div>
        ${inputField("Category (optional)", { id: "category", name: "category", options: categories, attributes: 'maxlength="50"' })}
      </section>

      <section class="card food-form-section">
        <h2 class="mb16">Storage</h2>
        ${storageFields({}, { locations })}
      </section>

      ${formError()}
      <button class="btn btn-primary mt16" type="submit">Save food</button>
      <button class="btn btn-text mt8" type="button" data-go="updates">Or tell AI Helper several changes at once</button>
    </form>`);

  bindAddFood(items);

}

function bindAddFood(items) {

  const form = $("#add-form");
  const isCurrent = rememberCurrentView();
  bindStorageFields(form);

  // Fill the unit and category of food the household has recorded before
  form.foodName.onchange = () => {

    const item = findItemByName(items, form.foodName.value);

    if (!item) {
      return;
    }

    form.unit.value = item.default_unit;

    if (item.category) {
      form.category.value = item.category;
    }

  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const storage = readStorageFields(form);

      await createStorage({
        name: form.foodName.value.trim(),
        quantity: form.quantity.value,
        unit: form.unit.value.trim(),
        category: form.category.value.trim(),
        location: storage.storage_location,
        food_state: storage.food_state,
        is_opened: storage.is_opened,
        is_leftover: storage.is_leftover
      });

      if (!isCurrent()) {
        return;
      }

      toast("Food added.");
      goBack("inventory");

    });

  };

}
