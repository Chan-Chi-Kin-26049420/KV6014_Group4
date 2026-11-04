import { CATEGORIES, LOCATIONS, UNITS } from "../config.js";
import { state, ui } from "../data/state.js";
import { createStorage } from "../services/food.js";
import { topbar, toast } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderAddFood() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  const householdId = state.household.household_id;
  const token = state.settings.token;
  const defaults = ui.addFoodDefaults;
  const suggestions = [...new Set(state.items.map(item => item.name))].slice(0, 6);
  screenElement.innerHTML = `${topbar("Add food")}
    <section class="mini-hero">${ICONS.leaf}<h2>Put your food in the plan.</h2><p class="muted">Record what you have for your next household meal.</p></section>
    <button class="btn btn-soft mb16" data-go="updates">Describe several changes at once</button>
    <form id="add-form">
      ${defaults ? '<p class="muted mb16">Category, location and food state use your last saved choices. Check them for this food.</p>' : ""}
      <section class="card food-form-section"><div class="field"><label for="food-name">Food name</label><input id="food-name" name="foodName" list="food-names" maxlength="100" required><datalist id="food-names">${state.items.map(item => `<option value="${escapeHtml(item.name)}">`).join("")}</datalist><div class="chips mt8">${suggestions.map(name => `<button class="chip" type="button" data-suggestion="${escapeHtml(name)}">${escapeHtml(name)}</button>`).join("")}</div></div>
      <div class="qty-row"><div class="field"><label for="quantity">Quantity</label><input id="quantity" name="quantity" type="number" min="0.01" step="0.01" required></div><div class="field"><label for="unit">Unit</label><select id="unit" name="unit">${UNITS.map(unit => `<option>${unit}</option>`).join("")}</select></div></div>
      <div class="field"><label for="category">Category</label><select id="category" name="category">${CATEGORIES.filter(category => category !== "All").map(category => `<option>${category}</option>`).join("")}</select></div>
      </section><section class="card food-form-section"><h2 class="mb16">Storage</h2><div class="field"><label for="location">Storage location</label><input id="location" name="location" list="locations" maxlength="100"><datalist id="locations">${LOCATIONS.map(location => `<option>${location}</option>`).join("")}</datalist></div>
      <div class="field"><label for="food-state">Food state</label><select id="food-state" name="foodState"><option value="RAW">Raw</option><option value="COOKED">Cooked</option></select></div>
      <label class="check-row"><input name="opened" type="checkbox"> Opened</label><label class="check-row"><input name="leftover" type="checkbox"> Leftover</label>
      </section><p class="error mt12" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Save food</button>
    </form>`;
  const form = $("#add-form");
  if (defaults) {
    form.category.value = defaults.category;
    form.location.value = defaults.location;
    form.foodState.value = defaults.foodState;
  }
  form.foodName.onchange = () => {
    const item = state.items.find(item => item.name.toLowerCase() === form.foodName.value.trim().toLowerCase());
    if (!item) return;
    if (UNITS.includes(item.default_unit)) form.unit.value = item.default_unit;
    if (CATEGORIES.includes(item.category)) form.category.value = item.category;
  };
  screenElement.querySelectorAll("[data-suggestion]").forEach(button => {
    button.onclick = () => {
      form.foodName.value = button.dataset.suggestion;
      form.foodName.onchange();
    };
  });
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const savedDefaults = {
        category: form.category.value,
        location: form.location.value.trim(),
        foodState: form.foodState.value
      };
      await createStorage({ name: form.foodName.value.trim(), quantity: form.quantity.value,
        unit: form.unit.value, category: form.category.value, location: form.location.value.trim(),
        food_state: form.foodState.value, is_opened: form.opened.checked, is_leftover: form.leftover.checked });
      if (state.household?.household_id !== householdId || state.settings.token !== token) return;
      ui.addFoodDefaults = savedDefaults;
      toast("Food added.");
      go("inventory");
    });
  };
}
