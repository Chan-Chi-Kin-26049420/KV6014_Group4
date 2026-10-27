import { state, ui } from "../data/state.js";
import { availableStorage, unreservedStorage } from "../services/food.js";
import { header, tabbar, foodRow, sectionHead, householdSwitcher, skeletonList } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenEl } from "../ui/dom.js";
import { escapeHtml, todayISO, longDate, mealLabel, mealEmoji } from "../utils/format.js";

// ===== 首頁 Dashboard =====
// 只負責"彙總和導航"，不在這裡做任何寫操作。
// 資料全部來自 state：可用庫存、未計劃庫存、進行中的餐點。
export function renderPlan() {
  tabbar("plan");
  const stock = availableStorage();
  // unplanned 來自後端，代表「還有剩餘量」；再排除已預留的紀錄才是真的「還沒排進餐點」。
  const unplanned = unreservedStorage();
  const opened = stock.filter(item => item.is_opened || item.is_leftover);
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  const today = todayISO();
  // "下一餐"的規則：優先今天的第一餐；今天沒有，就找今天之後最早的一餐。
  // 排序鍵 = 日期 + 餐次，字串比較即可（日期是 YYYY-MM-DD）。
  const todaysMeals = planned.filter(meal => meal.meal_date === today);
  const nextMeal = todaysMeals[0] || planned
    .filter(meal => meal.meal_date >= today)
    .sort((a, b) => `${a.meal_date}${a.meal_type}`.localeCompare(`${b.meal_date}${b.meal_type}`))[0];
  // 只取名字的第一個單詞打招呼，例如 "Venus Lau" → "Hello, Venus"。
  const firstName = (state.user?.display_name || "there").trim().split(/\s+/)[0];

  screenEl.innerHTML = `${householdSwitcher()}
    ${header(`Hello, ${escapeHtml(firstName)}`, `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`, "FoodPlan")}
    <p class="kicker">${escapeHtml(longDate(today))}</p>
    <section class="hero">
      ${ICONS.leaf}
      <div class="hero-kicker">${ICONS.leafSmall}<span>Good food, well used</span></div>
      <h2>Make the most of what you already have.</h2>
      <p>Plan meals around your pantry and keep good food out of the bin.</p>
      <div class="hero-stats">
        <div class="hero-stat"><strong>${unplanned.length}</strong><span>to plan</span></div>
        <div class="hero-stat"><strong>${opened.length}</strong><span>opened</span></div>
        <div class="hero-stat"><strong>${planned.length}</strong><span>meals</span></div>
        <div class="hero-stat"><strong>${stock.length}</strong><span>items</span></div>
      </div>
    </section>

    ${sectionHead("Food to plan", "See inventory", "pantry")}
    ${ui.loading ? skeletonList(3) : `<div class="card card-list">${
      unplanned.slice(0, 4).map(foodRow).join("") ||
      '<p class="muted" style="padding:14px 0">Everything is planned. Add food or open your meal plan.</p>'
    }</div>`}

    ${sectionHead("Up next", "Meal plan", "meals")}
    ${nextMeal ? `<button class="meal-card" data-go="meal" data-id="${nextMeal.meal_id}">
      <span class="meal-emoji" aria-hidden="true">${mealEmoji(nextMeal.meal_type)}</span>
      <span class="meal-card-body">
        <span class="row between gap8"><span class="food-name">${escapeHtml(nextMeal.description)}</span><span class="chev">${ICONS.chevron}</span></span>
        <span class="food-meta">${mealLabel(nextMeal.meal_type)} · ${escapeHtml(nextMeal.meal_date === today ? "Today" : nextMeal.meal_date)}</span>
        ${nextMeal.remarks ? `<span class="food-meta">${escapeHtml(nextMeal.remarks)}</span>` : ""}
      </span>
    </button>` : `<section class="card center">
      <p class="muted mb12">No meal planned yet. Give tonight’s food a purpose.</p>
      <button class="btn btn-primary" data-go="meals">Plan a meal</button>
    </section>`}

    ${opened.length ? `${sectionHead("Use these next")}
      <div class="card card-list">${opened.slice(0, 3).map(foodRow).join("")}</div>` : ""}

    ${sectionHead("Before you shop")}
    <button class="mini-hero" data-go="shopping">
      ${ICONS.leaf}
      <h2>Check the kitchen first</h2>
      <p class="muted">${stock.length ? `${stock.length} ${stock.length === 1 ? "item" : "items"} are already at home. Review them before buying more.` : "Record what you have so you never buy the same thing twice."}</p>
      <span class="link mt10">Open shopping check ${ICONS.chevron}</span>
    </button>`;

  if (ui.loading) return;
}
