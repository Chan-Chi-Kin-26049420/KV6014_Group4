import { getFoodNeeds, getFoodStock, getUsedUpFood, useFirstStorage } from "../../services/food.js";
import { getShoppingPlans } from "../../services/shopping.js";
import { ICONS } from "../../ui/assets.js";
import { foodList, fridgeNote, header, mutedCard, sectionHead, summaryBanner, tabbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addedLabel, escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { planWhenLabel } from "./shopping-labels.js";

const RECORDED_SHOWN = 5;

const FRAME = header("Shopping", `<button class="icon-btn amber" data-go="add-shopping-plan" aria-label="New shopping plan">${ICONS.plus}</button>`);

export function renderShopping() {

  tabbar("shopping");

  loadScreen({ frame: FRAME, label: "Checking your kitchen…" }, async () => {

    const [plans, stock, needs, usedUp] = await Promise.all([getShoppingPlans(), getFoodStock(), getFoodNeeds(), getUsedUpFood()]);
    return { plans, available: stock.available, needs, usedUp };

  }, showShopping);

}

function showShopping({ plans, available, needs, usedUp }) {

  const open = plans.filter(plan => plan.status === "OPEN");
  const recorded = plans.filter(plan => plan.status === "COMPLETED").slice(0, RECORDED_SHOWN);
  const useFirstAll = useFirstStorage(available);
  const useFirstNames = [...new Set(useFirstAll.map(storage => storage.name))];
  // One batch per food, so the list does not repeat a name
  const shownNames = new Set();
  const useFirst = useFirstAll.filter(storage => {
    if (shownNames.has(storage.name)) {
      return false;
    }
    shownNames.add(storage.name);
    return true;
  }).slice(0, 3);

  const lines = needs.length
    ? needs.map(need => ({
      label: need.name,
      value: `Buy ${qtyLabel(need.quantity, need.unit)} for ${need.meals.join(", ")}`,
      tone: "buy"
    }))
    : [{ label: "All set", value: "Nothing to buy for your planned meals." }];

  paint(`
    ${FRAME}
    ${shoppingSummary(open.length, needs.length, useFirstNames.length)}

    ${sectionHead("Shopping plans")}
    <div class="plan-list mb20">
      ${open.map(planCard).join("") || `
        <section class="empty shopping-empty-state">
          <div class="shopping-empty-icon" aria-hidden="true">${ICONS.shopping}</div>
          <h2>No shopping plans yet</h2>
          <p class="muted mt8">Make a list for your next shop. FoodPlan warns you when you already have enough of something at home.</p>
          <button class="btn btn-amber mt16" data-go="add-shopping-plan">${ICONS.plus} New plan</button>
        </section>`}
    </div>

    ${fridgeNote("Planned meals still need", lines, "shopping")}
    ${needs.length && open.length ? '<p class="shopping-tip mb20">Open a plan and tap "Add what meals need" to put these on it.</p>' : ""}

    ${usedUp.length ? `
      ${sectionHead("Ran out recently")}
      <div class="list-card used-up-list mb8">${usedUp.map(usedUpRow).join("")}</div>
      <p class="shopping-tip mb20">${open.length ? "Open a plan to add them." : "Make a plan to buy them again."}</p>` : ""}

    ${sectionHead("Use what you have first", `<button class="link" data-go="inventory">Inventory ${ICONS.chevron}</button>`)}
    ${foodList(useFirst, mutedCard("Nothing waiting to be used."))}

    ${recorded.length ? `
      ${sectionHead("Recorded trips")}
      <div class="plan-list">${recorded.map(planCard).join("")}</div>` : ""}`);

}

function shoppingSummary(openPlans, mealNeeds, useFirst) {

  return summaryBanner("Your shopping list", [
    [String(openPlans), openPlans === 1 ? "open plan" : "open plans"],
    [String(mealNeeds), mealNeeds === 1 ? "meal need" : "meal needs"],
    [String(useFirst), "to use first"]
  ], "shopping");

}

function planCard(plan) {

  const counts = plan.status === "OPEN"
    ? plural(plan.item_count, "item")
    : `${plan.bought_count} bought`;

  return `
    <button class="plan-card ${plan.status === "OPEN" ? "" : "recorded"}" data-go="shopping-plan" data-id="${plan.plan_id}">
      <span class="plan-card-icon" aria-hidden="true">${ICONS.shopping}</span>
      <span class="grow">
        <span class="plan-card-name">${escapeHtml(plan.name)}</span>
        <span class="tiny">${escapeHtml(planWhenLabel(plan))}</span>
      </span>
      <span class="plan-card-count">${escapeHtml(counts)}</span>
      <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
    </button>`;

}

function usedUpRow(food) {

  return `
    <div class="profile-link used-up">
      <span class="used-up-mark" aria-hidden="true"></span>
      <span class="grow">
        <span class="used-up-name">${escapeHtml(food.name)}</span>
        <span class="tiny">${food.last_quantity ? `Had ${escapeHtml(qtyLabel(food.last_quantity, food.unit))}, ` : ""}used up ${escapeHtml(addedLabel(food.used_up_at).replace(/^Added /, "").toLowerCase())}</span>
      </span>
    </div>`;

}
