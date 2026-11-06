import { rememberCurrentView, route } from "../../data/state.js";
import { getFoodNeeds } from "../../services/food.js";
import { addMealNeedsToPlan, createShoppingPlan, deleteShoppingPlan, getShoppingPlan, updateShoppingPlan } from "../../services/shopping.js";
import { hideTabbar, sectionHead, toast, topbar } from "../../ui/components.js";
import { bindConfirmCard, confirmCard } from "../../ui/confirm.js";
import { $ } from "../../ui/dom.js";
import { checkField, formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go, goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, todayISO } from "../../utils/format.js";

// A new plan; the member can choose to start it with what planned meals still need
export function renderAddShoppingPlan() {

  hideTabbar();

  loadScreen({ frame: topbar("New shopping plan"), label: "Checking planned meals…" }, () => getFoodNeeds(), needs => {

    paint(`
      ${topbar("New shopping plan")}
      <form id="plan-form" class="card">
        ${planFields()}
        ${needs.length
          ? checkField(`Add what planned meals need (${plural(needs.length, "food")})`, { name: "addNeeds" })
          : '<p class="tiny mt8">Planned meals do not need anything at the moment.</p>'}
        ${formError()}
        <button class="btn btn-amber mt16" type="submit">Create plan</button>
      </form>`);

    bindAddPlan();

  });

}

// Rename a plan or change its day while it is open; any plan can be deleted
export function renderEditShoppingPlan() {

  hideTabbar();

  loadScreen({ frame: topbar("Edit plan"), label: "Loading plan…" }, () => getShoppingPlan(route.params.id), plan => {

    const open = plan.status === "OPEN";

    paint(`
      ${topbar("Edit plan")}
      ${open ? `
        <form id="plan-form" class="card">
          ${planFields(plan)}
          ${formError()}
          <button class="btn btn-amber mt16" type="submit">Save changes</button>
        </form>` : `<p class="muted mb16">${escapeHtml(plan.name)} has been recorded, so it can no longer be changed.</p>`}

      ${sectionHead("Delete this plan")}
      ${confirmCard("delete-plan", {
        text: open ? "Its list is removed." : "Its list is removed. The food it added stays in your kitchen.",
        action: "Delete plan",
        question: `<strong>Delete ${escapeHtml(plan.name)}?</strong> This cannot be undone.`,
        keep: "Keep plan",
        confirm: "Yes, delete"
      })}`);

    if (open) {
      bindEditPlan(plan);
    }

    bindDeletePlan(plan);

  });

}

function planFields(plan = {}) {

  return `
    ${inputField("Plan name", { id: "plan-name", name: "planName", value: plan.name || "", required: true, attributes: 'maxlength="100" placeholder="e.g. Saturday big shop"' })}
    ${inputField("Shopping day (optional)", { id: "plan-date", name: "shopDate", type: "date", value: plan.shop_date || "", attributes: `min="${todayISO()}"` })}`;

}

function bindAddPlan() {

  const form = $("#plan-form");
  const isCurrent = rememberCurrentView();

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const { planName, shopDate, addNeeds } = form.elements;
      const plan = await createShoppingPlan({ name: planName.value.trim(), shopDate: shopDate.value });

      // The plan exists even if adding the meals' food fails; it can be added again from the plan
      let added = 0;
      try {
        added = addNeeds?.checked ? (await addMealNeedsToPlan(plan.plan_id)).added_count : 0;
      } catch (error) {
        toast(`Plan created, but the meals' food could not be added: ${error.message}`);
      }

      if (isCurrent()) {
        toast(added ? `Plan created with ${plural(added, "food")} meals need.` : "Plan created.");
        go("shopping-plan", { id: plan.plan_id }, false);
      }

    });

  };

}

function bindEditPlan(plan) {

  const form = $("#plan-form");
  const isCurrent = rememberCurrentView();

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const { planName, shopDate } = form.elements;
      await updateShoppingPlan(plan.plan_id, { name: planName.value.trim(), shop_date: shopDate.value || null });

      if (isCurrent()) {
        toast("Changes saved.");
        goBack("shopping");
      }

    });

  };

}

function bindDeletePlan(plan) {

  const isCurrent = rememberCurrentView();

  bindConfirmCard("delete-plan", async () => {

    await deleteShoppingPlan(plan.plan_id);

    if (isCurrent()) {
      toast("Plan deleted.");
      go("shopping", {}, false);
    }

  });

}
