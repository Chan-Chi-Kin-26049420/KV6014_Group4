import { state } from "../../data/state.js";
import { addMealSuggestion, declineMealSuggestion } from "../../services/meals.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { reloadScreen } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { wishAllergyText } from "./meal-preferences.js";

// Members' wishes for a meal: whoever plans it caters for a wish or says it cannot be done this time

const WISH_STATUS = {
  OPEN: ["Waiting", "soon"],
  ACCEPTED: ["On the menu", "ok"],
  DECLINED: ["Not this time", ""]
};

// The member who asked, or the owner, can decline a wish
function canDecline(wish) {

  return wish.status === "OPEN" && (wish.user_id === state.user.user_id || state.household.role === "OWNER");

}

// A wish with who asked and where it stands; an open wish for a food someone eating is allergic to says so
export function wishRow(wish, eaters = []) {

  const [label, tone] = WISH_STATUS[wish.status];
  const allergy = wish.status === "OPEN" ? wishAllergyText(wish, eaters) : "";

  return `
    <div class="wish-row">
      <div class="grow">
        <strong>${escapeHtml(wish.description)}</strong>
        <p class="tiny">From ${escapeHtml(wish.user_name)}</p>
        ${allergy ? `<p class="tiny wish-allergy">${escapeHtml(allergy)}, so this cannot be catered for</p>` : ""}
      </div>
      <span class="tag ${tone}">${label}</span>
      ${canDecline(wish) ? `<button class="btn btn-text" type="button" data-decline-wish="${wish.suggestion_id}" aria-label="Can't do ${escapeHtml(wish.description)} this time">Can't do</button>` : ""}
    </div>`;

}

// Anyone in the household can say what they would like while the meal is still to come
export function wishForm() {

  return `
    <form id="wish-form" class="wish-form">
      <label class="sr-only" for="wish-text">What would you like for this meal?</label>
      <input id="wish-text" name="wish" maxlength="200" required placeholder="I would like…">
      <button class="btn btn-soft" type="submit">Add</button>
      ${formError("")}
    </form>`;

}

export function bindWishes(root, mealId, isCurrent) {

  const form = $("#wish-form");
  const error = form?.querySelector(".error") || root.querySelector(".error");

  if (form) {
    form.onsubmit = event => {

      event.preventDefault();

      submitForm(form, async () => {
        await addMealSuggestion(mealId, form.wish.value.trim());
        reloadScreen(isCurrent);
      });

    };
  }

  root.querySelectorAll("[data-decline-wish]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {
      await declineMealSuggestion(mealId, button.dataset.declineWish);
      reloadScreen(isCurrent);
    }, error);
  });

}
