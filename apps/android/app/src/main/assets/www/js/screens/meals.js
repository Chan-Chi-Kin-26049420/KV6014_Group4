import { MEAL_TYPES } from "../config.js";
import { route, state, ui } from "../data/state.js";
import { createMeal, allocateFood } from "../services/meals.js";
import { nameOf } from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, topbar, tabbar, householdSwitcher, sectionHead, toast } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenEl } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import {
  escapeHtml, mealLabel, mealEmoji, qtyLabel, todayISO, startOfWeekISO, addDaysISO,
  weekdayShort, dayNumber, monthShort, longDate, relativeDate
} from "../utils/format.js";

// ===== 每週餐點計劃與餐點詳情 =====
// renderMealPlan：一週 7 天導航 + 當天餐點列表 + 新建餐點表單。
// renderMeal：單餐的出席登記、食材預留、食譜資訊。
// 日期統一用 YYYY-MM-DD 字串比較，避免時區問題。

export function renderMealPlan() {
  tabbar("meals");
  // selected 是目前檢視的日期；預設今天。weekStart 固定為那一週的週一。
  const selected = route.params.date || todayISO();
  const weekStart = startOfWeekISO(selected);
  const weekDays = Array.from({ length: 7 }, (_, index) => addDaysISO(weekStart, index));
  const weekMeals = state.meals.filter(meal => weekDays.includes(meal.meal_date) && meal.status === "PLANNED");
  // 當天的餐點按 BREAKFAST → LUNCH → DINNER → SNACK 的固定順序排列。
  const meals = state.meals
    .filter(meal => meal.meal_date === selected)
    .sort((a, b) => MEAL_TYPES.indexOf(a.meal_type) - MEAL_TYPES.indexOf(b.meal_type));
  // 統計"這一週有幾天安排了餐"，用於頂部概覽。
  const plannedDays = weekDays.filter(day => state.meals.some(meal => meal.meal_date === day && meal.status === "PLANNED")).length;
  const firstDay = weekDays[0];
  const lastDay = weekDays[6];

  screenEl.innerHTML = `${householdSwitcher()}
    ${header("Meal plan", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`, "This week")}
    <section class="mini-hero">
      ${ICONS.leaf}
      <p class="eyebrow">${escapeHtml(`${dayNumber(firstDay)} ${monthShort(firstDay)} – ${dayNumber(lastDay)} ${monthShort(lastDay)}`)}</p>
      <h2>A good week starts with a plan.</h2>
      <p class="muted">${weekMeals.length ? `${weekMeals.length} ${weekMeals.length === 1 ? "meal" : "meals"} planned across ${plannedDays} ${plannedDays === 1 ? "day" : "days"}.` : "Plan a meal and give your food a purpose."}</p>
      <div class="hero-stats three" style="margin-top:14px;padding-top:12px;border-top:1px solid rgba(32,95,57,.14)">
        <div class="hero-stat" style="color:var(--green-dark)"><strong>${weekMeals.length}</strong><span style="color:var(--muted)">meals</span></div>
        <div class="hero-stat" style="color:var(--green-dark)"><strong>${plannedDays}</strong><span style="color:var(--muted)">days planned</span></div>
        <div class="hero-stat" style="color:var(--green-dark)"><strong>${state.recipes.length}</strong><span style="color:var(--muted)">recipes</span></div>
      </div>
    </section>

    <div class="week" aria-label="Choose a day">${weekDays.map(day => {
      const count = state.meals.filter(meal => meal.meal_date === day && meal.status === "PLANNED").length;
      return `<button class="day ${day === selected ? "active" : ""}" data-go="meals" data-date="${day}" ${day === selected ? 'aria-current="date"' : ""}>
        <span class="dow">${weekdayShort(day)}</span> <span class="num">${dayNumber(day)}</span><span class="count" style="${count ? "" : "opacity:0"}"></span>
      </button>`;
    }).join("")}</div>

    ${sectionHead(longDate(selected), "", "")}
    ${meals.length ? meals.map(meal => `<button class="meal-card" data-go="meal" data-id="${meal.meal_id}">
      <span class="meal-emoji" aria-hidden="true">${mealEmoji(meal.meal_type)}</span>
      <span class="meal-card-body">
        <span class="row between gap8"><span class="food-name">${escapeHtml(meal.description)}</span><span class="meal-type-pill ${meal.meal_type.toLowerCase()}">${mealLabel(meal.meal_type)}</span></span>
        <span class="food-meta">${meal.recipe_id ? escapeHtml(state.recipes.find(recipe => recipe.recipe_id === meal.recipe_id)?.name || "Household recipe") : "No recipe attached"}</span>
        ${meal.remarks ? `<span class="food-meta">${escapeHtml(meal.remarks)}</span>` : ""}
      </span>
      <span class="chev" style="margin-top:12px">${ICONS.chevron}</span>
    </button>`).join("") : `<section class="empty" style="padding:22px 18px">
      <div class="meal-emoji" style="margin:0 auto 10px;width:50px;height:50px;font-size:24px">🍽️</div>
      <h3>Nothing planned</h3><p class="muted mt4">Add a meal below and reserve the food it needs.</p>
    </section>`}

    <details class="card mt16 details-card" ${meals.length ? "" : "open"}>
      <summary>Plan a meal ${ICONS.chevron}</summary>
      <form id="meal-form" class="mt16">
        <div class="field"><label for="meal-description">Meal name</label><input id="meal-description" name="description" maxlength="200" placeholder="e.g. Spinach and egg rice" required></div>
        <div class="field">
          <span class="field-label">Meal</span>
          <input type="hidden" name="mealType" value="${ui.selectedMealType}">
          <div class="chips" style="margin-bottom:0">${MEAL_TYPES.map(type =>
            `<button class="chip ${ui.selectedMealType === type ? "active" : ""}" type="button" data-meal-type="${type}">${mealEmoji(type)} ${mealLabel(type)}</button>`
          ).join("")}</div>
        </div>
        <div class="field"><label for="meal-recipe">Recipe (optional)</label><select id="meal-recipe" name="recipe"><option value="">No recipe</option>${state.recipes.map(recipe => `<option value="${recipe.recipe_id}">${escapeHtml(recipe.name)}</option>`).join("")}</select></div>
        <div class="field"><label for="meal-remarks">Notes (optional)</label><textarea id="meal-remarks" name="remarks" placeholder="Who is eating? Any changes?"></textarea></div>
        <p class="error" role="alert" hidden></p>
        <button class="btn btn-primary" type="submit">${ICONS.plus}Create meal</button>
      </form>
    </details>

    <button class="btn btn-soft mt12" data-go="recipes">Browse household recipes</button>`;

  // 餐次 chips：選中狀態放在 ui.selectedMealType，重渲染後仍然保留。
  // 真正的值寫進隱藏 input，提交表單時直接讀 form.mealType.value。
  screenEl.querySelectorAll("[data-meal-type]").forEach(button => {
    button.onclick = () => {
      ui.selectedMealType = button.dataset.mealType;
      screenEl.querySelectorAll("[data-meal-type]").forEach(item => item.classList.toggle("active", item === button));
      $("#meal-form").mealType.value = button.dataset.mealType;
    };
  });

  const form = $("#meal-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const meal = await createMeal({
        meal_date: selected,
        meal_type: form.mealType.value,
        description: form.description.value.trim(),
        recipe_id: form.recipe.value || null,
        remarks: form.remarks.value.trim() || null
      });
      go("meal", { id: meal.meal_id });
    });
  };
}

export function renderMeal() {
  tabbar("meals");
  // 餐點詳情必須能從 state 裡找到對應記錄，否則退回周計劃。
  const meal = state.meals.find(item => item.meal_id === route.params.id);
  if (!meal) return go("meals", {}, false);

  const householdId = state.household.household_id;
  // 防止非同步請求返回時使用者已經切到別的餐點/頁面。
  const current = () => state.household?.household_id === householdId
    && route.name === "meal" && route.params.id === meal.meal_id;
  const base = householdPath(`/meals/${meal.meal_id}`);
  // 只有 PLANNED 狀態的餐點允許繼續登記出席和預留食材。
  const editable = meal.status === "PLANNED";
  const recipe = state.recipes.find(item => item.recipe_id === meal.recipe_id);

  screenEl.innerHTML = `${topbar(escapeHtml(meal.description))}
    <section class="mini-hero">
      ${ICONS.leaf}
      <div class="row gap10">
        <span class="meal-emoji" style="background:#fff">${mealEmoji(meal.meal_type)}</span>
        <div><p class="eyebrow">${mealLabel(meal.meal_type)} · ${escapeHtml(relativeDate(meal.meal_date))}</p><h2 style="max-width:100%">${escapeHtml(meal.description)}</h2></div>
      </div>
      <p class="muted mt8">${escapeHtml(longDate(meal.meal_date))} · ${escapeHtml(meal.status.charAt(0) + meal.status.slice(1).toLowerCase())}${recipe ? ` · ${escapeHtml(recipe.name)}` : ""}</p>
      ${meal.remarks ? `<p class="tiny mt8">${escapeHtml(meal.remarks)}</p>` : ""}
    </section>

    <div class="card mb16" id="attendance">
      <div class="row between"><h2>Who is eating?</h2><span class="tag" id="attendance-count">Loading</span></div>
      <p class="muted mt4">Let the household plan the right amount of food.</p>
      <div id="attendance-body" class="mt12"><p class="muted">Loading responses…</p></div>
    </div>

    <div class="card mb16">
      <div class="row between"><h2>Reserved food</h2><span class="tag ok">Planned</span></div>
      <div id="allocations" class="mt8"><p class="muted">Loading reservations…</p></div>
    </div>

    ${editable ? `<details class="card mb16 details-card" open>
      <summary>Reserve more food ${ICONS.chevron}</summary>
      <form id="allocation-form" class="mt16">
        <div class="field"><label for="allocation-storage">Food</label><select id="allocation-storage" name="storage" required><option value="">Choose food</option>${state.storage.filter(storage => storage.status === "AVAILABLE").map(storage => `<option value="${storage.storage_id}">${escapeHtml(nameOf(storage))} (${escapeHtml(storage.unit)})</option>`).join("")}</select></div>
        <div class="field"><label for="allocation-quantity">Quantity</label><input id="allocation-quantity" name="quantity" type="number" min="0.01" step="0.01" placeholder="0" required><p class="hint">Use the same unit as the selected food.</p></div>
        <p class="error" role="alert" hidden></p>
        <button class="btn btn-primary" type="submit">${ICONS.plus}Reserve food</button>
      </form>
    </details>` : ""}

    <div class="tip mb16"><strong>${ICONS.leafSmall} If plans change</strong>Open the meal plan to review other meals, or adjust reservations before cooking. Food that is no longer needed can be re-planned from Inventory.</div>
    <button class="btn btn-soft" data-go="meals" data-date="${meal.meal_date}">Back to meal plan</button>`;

  // 預留列表：顯示這一餐已經鎖定了哪些食材和數量。
  apiRequest(`${base}/allocations`).then(allocations => {
    if (!current()) return;
    $("#allocations").innerHTML = allocations.map(allocation => {
      const storage = state.storage.find(item => item.storage_id === allocation.storage_id);
      return `<div class="row between gap8" style="padding:8px 0"><span class="food-name">${escapeHtml(storage ? nameOf(storage) : "Food record")}</span><span class="tag ok">${escapeHtml(allocation.allocated_quantity)} ${escapeHtml(storage?.unit || "")}</span></div>`;
    }).join("") || '<p class="muted">No food reserved yet. Reserve what this meal needs.</p>';
  }).catch(error => { if (current()) $("#allocations").textContent = error.message; });

  // 出席登記：
  //   先統計 ATTENDING 的人數；
  //   如果餐點已完成/取消，只顯示結果；
  //   如果仍可編輯，渲染 "I'm in / Not this time" 兩組按鈕，儲存到 /attendance/me。
  apiRequest(`${base}/attendance`).then(responses => {
    if (!current()) return;
    const mine = responses.find(response => response.user_id === state.user.user_id);
    const attending = responses.filter(response => response.attendance_status === "ATTENDING").length;
    $("#attendance-count").textContent = `${attending} attending`;
    if (!editable) {
      $("#attendance-body").innerHTML = `<p class="muted">${mine ? (mine.attendance_status === "ATTENDING" ? "You are attending." : "You are not attending.") : "You did not respond."}</p>`;
      return;
    }
    $("#attendance-body").innerHTML = `<form id="attendance-form">
      <input type="hidden" name="status" value="${mine?.attendance_status || "ATTENDING"}">
      <div class="segmented">
        <button type="button" data-attendance="ATTENDING" class="${!mine || mine.attendance_status === "ATTENDING" ? "on" : ""}">I’m in</button>
        <button type="button" data-attendance="NOT_ATTENDING" class="${mine?.attendance_status === "NOT_ATTENDING" ? "on" : ""}">Not this time</button>
      </div>
      <p class="error" role="alert" hidden></p>
      <button class="btn btn-soft" type="submit">Save response</button>
    </form>`;
    const attendanceForm = $("#attendance-form");
    attendanceForm.querySelectorAll("[data-attendance]").forEach(button => {
      button.onclick = () => {
        attendanceForm.status.value = button.dataset.attendance;
        attendanceForm.querySelectorAll("[data-attendance]").forEach(item => item.classList.toggle("on", item === button));
      };
    });
    attendanceForm.onsubmit = event => {
      event.preventDefault();
      submitForm(attendanceForm, async () => {
        await apiRequest(`${base}/attendance/me`, { method: "PUT", body: { attendance_status: attendanceForm.status.value } });
        toast("Attendance saved.");
        if (current()) go("meal", { id: meal.meal_id }, false);
      });
    };
  }).catch(error => { if (current()) $("#attendance-body").textContent = error.message; });

  // 預留食材表單：下拉框只列出仍可用的庫存，避免選中已經吃完的記錄。
  const allocationForm = $("#allocation-form");
  if (allocationForm) allocationForm.onsubmit = event => {
    event.preventDefault();
    submitForm(allocationForm, async () => {
      await allocateFood(meal.meal_id, allocationForm.storage.value, allocationForm.quantity.value);
      toast("Food reserved for this meal.");
      if (current()) go("meal", { id: meal.meal_id }, false);
    });
  };
}
