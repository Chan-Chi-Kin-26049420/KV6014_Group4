import { CATEGORIES, LOCATIONS, UNITS } from "../config.js";
import { state } from "../data/state.js";
import { createStorage } from "../services/food.js";
import { topbar, toast } from "../ui/components.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderAddFood() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  screenElement.innerHTML = `${topbar("Add food")}
    <form id="add-form" class="card">
      <div class="field"><label for="food-name">Food name</label><input id="food-name" name="foodName" list="food-names" maxlength="100" required><datalist id="food-names">${state.items.map(item => `<option value="${escapeHtml(item.name)}">`).join("")}</datalist></div>
      <div class="qty-row"><div class="field"><label for="quantity">Quantity</label><input id="quantity" name="quantity" type="number" min="0.01" step="0.01" required></div><div class="field"><label for="unit">Unit</label><select id="unit" name="unit">${UNITS.map(unit => `<option>${unit}</option>`).join("")}</select></div></div>
      <div class="field"><label for="category">Category</label><select id="category" name="category">${CATEGORIES.filter(category => category !== "All").map(category => `<option>${category}</option>`).join("")}</select></div>
      <div class="field"><label for="location">Storage location</label><input id="location" name="location" list="locations" maxlength="100"><datalist id="locations">${LOCATIONS.map(location => `<option>${location}</option>`).join("")}</datalist></div>
      <div class="field"><label for="food-state">Food state</label><select id="food-state" name="foodState"><option value="RAW">Raw</option><option value="COOKED">Cooked</option></select></div>
      <label class="check-row"><input name="opened" type="checkbox"> Opened</label><label class="check-row"><input name="leftover" type="checkbox"> Leftover</label>
      <p class="error mt12" hidden></p><button class="btn btn-primary mt16" type="submit">Save food</button>
    </form>`;
  const form = $("#add-form");
  form.foodName.onchange = () => {
    const item = state.items.find(item => item.name.toLowerCase() === form.foodName.value.trim().toLowerCase());
    if (item && UNITS.includes(item.default_unit)) form.unit.value = item.default_unit;
  };
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      await createStorage({ name: form.foodName.value.trim(), quantity: form.quantity.value,
        unit: form.unit.value, category: form.category.value, location: form.location.value.trim(),
        food_state: form.foodState.value, is_opened: form.opened.checked, is_leftover: form.leftover.checked });
      toast("Food added.");
      go("pantry");
    });
  };
}
