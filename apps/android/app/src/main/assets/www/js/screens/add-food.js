import { CATEGORIES, LOCATIONS, UNITS } from "../config.js";
import { state, ui } from "../data/state.js";
import { createStorage } from "../services/food.js";
import { topbar, toast } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenEl, tabbarEl } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

// ===== 新增食物 =====
// 一個表單完成"建立食物種類 + 建立庫存記錄"兩件事，具體合併邏輯在 services/food.js 的 createStorage。
// 分類/位置/生熟用 chips 選擇，選中的值寫進隱藏 input，同時記到 ui 裡，
// 這樣提交失敗或重新渲染時還能保留上次選擇。

export function renderAddFood() {
  tabbarEl.hidden = true;
  screenEl.classList.add("no-tabs");
  const suggestions = [...new Set(state.items.map(item => item.name))].slice(0, 6);
  // 用已有值初始化，但如果 ui 裡的值不合法（例如舊版本殘留），回退到預設值。
  const selectedCategory = CATEGORIES.includes(ui.addCategory) ? ui.addCategory : "Vegetables";
  const selectedLocation = LOCATIONS.includes(ui.addLocation) ? ui.addLocation : "Refrigerator";
  const selectedState = ["RAW", "COOKED"].includes(ui.addState) ? ui.addState : "RAW";

  screenEl.innerHTML = `${topbar("Add food")}
    <section class="mini-hero">
      ${ICONS.leaf}
      <p class="eyebrow">New food</p>
      <h2>Put freshness in its place.</h2>
      <p class="muted">A few details now make every future meal easier to plan.</p>
    </section>
    <form id="add-form">
      <section class="card mb16">
        <div class="field">
          <label for="food-name">Food name</label>
          <input id="food-name" name="foodName" list="food-names" maxlength="100" placeholder="e.g. Spinach" autocomplete="off" required>
          <datalist id="food-names">${state.items.map(item => `<option value="${escapeHtml(item.name)}">`).join("")}</datalist>
          ${suggestions.length ? `<div class="chips mt10" style="margin-bottom:0">${suggestions.map(name => `<button class="chip" type="button" data-suggestion="${escapeHtml(name)}">${escapeHtml(name)}</button>`).join("")}</div>` : ""}
        </div>

        <div class="field">
          <span class="field-label">Category</span>
          <input type="hidden" name="category" value="${escapeHtml(selectedCategory)}">
          <div class="chips" style="margin-bottom:0">
            ${CATEGORIES.filter(category => category !== "All").map(category => `<button class="chip ${selectedCategory === category ? "active" : ""}" type="button" data-category="${escapeHtml(category)}">${escapeHtml(category)}</button>`).join("")}
          </div>
        </div>

        <div class="qty-row mb8">
          <div class="field" style="margin-bottom:0"><label for="quantity">Quantity</label><input id="quantity" name="quantity" type="number" min="0.01" step="0.01" placeholder="0" required></div>
          <div class="field" style="margin-bottom:0"><label for="unit">Unit</label><select id="unit" name="unit">${UNITS.map(unit => `<option>${unit}</option>`).join("")}</select></div>
        </div>
      </section>

      <section class="card mb16">
        <h2 class="mb12">Storage</h2>
        <div class="field">
          <span class="field-label">Where will you keep it?</span>
          <input type="hidden" name="location" value="${escapeHtml(selectedLocation)}">
          <div class="chips" style="margin-bottom:0">
            ${LOCATIONS.map(location => `<button class="chip ${selectedLocation === location ? "active" : ""}" type="button" data-location="${escapeHtml(location)}">${escapeHtml(location)}</button>`).join("")}
          </div>
        </div>
        <div class="field mb8">
          <span class="field-label">Food state</span>
          <input type="hidden" name="foodState" value="${escapeHtml(selectedState)}">
          <div class="action-grid">
            <button class="action-btn ${selectedState === "RAW" ? "active" : ""}" type="button" data-state="RAW"><span class="ico">🥬</span>Raw</button>
            <button class="action-btn ${selectedState === "COOKED" ? "active" : ""}" type="button" data-state="COOKED"><span class="ico">🍲</span>Cooked</button>
            <button class="action-btn" type="button" disabled style="opacity:.45"><span class="ico">🧊</span>Frozen</button>
          </div>
          <p class="hint">Frozen storage is coming soon. Use the Freezer location for now.</p>
        </div>
        <label class="check-row"><input name="opened" type="checkbox"> Already opened</label>
        <label class="check-row"><input name="leftover" type="checkbox"> This is a leftover</label>
      </section>

      <p class="error" role="alert" hidden></p>
      <button class="btn btn-primary" type="submit">${ICONS.plus}Add to kitchen</button>
    </form>`;

  const form = $("#add-form");
  const setActive = (selector, button) => {
    screenEl.querySelectorAll(selector).forEach(item => item.classList.toggle("active", item === button));
  };
  // 快捷建議：點一下自動填入名稱；如果這個食物已有預設單位，也順便切換單位。
  screenEl.querySelectorAll("[data-suggestion]").forEach(button => {
    button.onclick = () => {
      form.foodName.value = button.dataset.suggestion;
      const item = state.items.find(entry => entry.name.toLowerCase() === button.dataset.suggestion.toLowerCase());
      if (item && UNITS.includes(item.default_unit)) form.unit.value = item.default_unit;
    };
  });
  screenEl.querySelectorAll("[data-category]").forEach(button => {
    button.onclick = () => {
      form.category.value = button.dataset.category;
      ui.addCategory = button.dataset.category;
      setActive("[data-category]", button);
    };
  });
  screenEl.querySelectorAll("[data-location]").forEach(button => {
    button.onclick = () => {
      form.location.value = button.dataset.location;
      ui.addLocation = button.dataset.location;
      setActive("[data-location]", button);
    };
  });
  screenEl.querySelectorAll("[data-state]").forEach(button => {
    button.onclick = () => {
      form.foodState.value = button.dataset.state;
      ui.addState = button.dataset.state;
      setActive("[data-state]", button);
    };
  });

  // 手動輸入名稱後（change 事件），同樣嘗試套用該食物的預設單位。
  form.foodName.onchange = () => {
    const item = state.items.find(item => item.name.toLowerCase() === form.foodName.value.trim().toLowerCase());
    if (item && UNITS.includes(item.default_unit)) form.unit.value = item.default_unit;
  };
  // 提交：createStorage 內部會按名稱複用已有 food_item，再建立 storage。
  // 成功後 toast 提示並回到庫存頁。
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      await createStorage({
        name: form.foodName.value.trim(),
        quantity: form.quantity.value,
        unit: form.unit.value,
        category: form.category.value,
        location: form.location.value.trim(),
        food_state: form.foodState.value,
        is_opened: form.opened.checked,
        is_leftover: form.leftover.checked
      });
      toast("Food added to your kitchen.");
      go("pantry");
    });
  };
}
