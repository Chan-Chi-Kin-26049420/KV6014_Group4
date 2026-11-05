import { route } from "../../data/state.js";
import { getMeal, getMealAttendance, getMealWishes, isUpcomingMeal } from "../../services/meals.js";
import { getSharedFoodPreferences } from "../../services/preferences.js";
import { getRecipeIdeas } from "../../services/recipes.js";
import { hideTabbar, mutedCard, sectionHead, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { ideaPanel } from "../recipes/ideas.js";
import { eatingPreferences, wishAllergyText } from "./meal-preferences.js";
import { planIdea } from "./plan-meal.js";
import { bindWishes, wishForm, wishRow } from "./wishes.js";

// Recipes for a meal already planned: for what members want, or to use up the food at home
export function renderMealIdeas() {

  hideTabbar();

  const mealId = route.params.id;

  if (!mealId) {
    return goBack("meals");
  }

  loadScreen({ frame: topbar("Find recipes"), label: "Looking at your food…" }, async () => {

    const [meal, wishes, preferences, attendance] = await Promise.all([getMeal(mealId), getMealWishes(mealId), getSharedFoodPreferences(), getMealAttendance(mealId)]);
    return { meal, wishes: wishes.filter(wish => wish.status === "OPEN"), eaters: eatingPreferences(preferences, attendance) };

  }, ({ meal, wishes, eaters }, isCurrent) => {

    if (!isUpcomingMeal(meal)) {
      paint(`${topbar("Find recipes")}${mutedCard("Recipes can only be chosen for meals that are still to come.")}`);
      return;
    }

    // Wishes for a food someone eating is allergic to are not sent to AI Helper
    const safeWishes = wishes.filter(wish => !wishAllergyText(wish, eaters));

    paint(`
      ${topbar("Find recipes")}

      <section class="card mb16">
        <h2>${escapeHtml(meal.description)}</h2>
        <p class="muted">${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type))}</p>
      </section>

      ${sectionHead("What members want")}
      <div class="list-card" id="wishes">
        ${wishes.map(wish => wishRow(wish, eaters)).join("") || '<p class="muted wish-empty">Nobody has asked for anything for this meal yet.</p>'}
        ${wishForm()}
      </div>

      ${sectionHead("Ask AI Helper")}
      <div id="ai-ideas">
        <p class="muted mb12">AI Helper looks at the food at home and your saved recipes. Nothing is saved until you choose one.</p>
        <div class="ask-choices">
          <button class="btn btn-primary" type="button" data-goal="MEMBER_WISHES" ${safeWishes.length ? "" : "disabled"}>Cater for members' wishes</button>
          <button class="btn btn-soft" type="button" data-goal="USE_UP_FOOD">Use up food at home</button>
        </div>
        ${safeWishes.length ? "" : `<p class="tiny mt8">${wishes.length ? "Every wish has a food someone eating is allergic to, so none can be catered for." : "Add a wish above to get recipes that cater for it."}</p>`}
      </div>`);

    bindWishes($("#wishes"), meal.meal_id, isCurrent);
    bindIdeas(meal, wishes, safeWishes, isCurrent);

  });

}

// AI Helper ideas to cater for as many wishes as possible or to use up food, new or from saved recipes
// An idea is handed to the next page in memory, with the wishes it caters for
function bindIdeas(meal, wishes, safeWishes, isCurrent) {

  const wishNames = new Map(wishes.map(wish => [wish.suggestion_id, `${wish.description} (${wish.user_name})`]));
  let goal = "USE_UP_FOOD";

  const panel = ideaPanel($("#ai-ideas"), {
    loadingLabel: () => goal === "MEMBER_WISHES" ? "AI Helper is looking for recipes that cater for everyone…" : "AI Helper is looking at your food…",
    heading: () => goal === "MEMBER_WISHES" ? "Catering for members' wishes" : "Using up food at home",
    load: exclude => getRecipeIdeas({ mealId: meal.meal_id, goal, exclude }),
    action: (idea, index) => `<button class="btn btn-primary" type="button" data-idea-action="${index}">Use this</button>`,
    onAction: (button, idea) => planIdea({ mealId: meal.meal_id, idea }),
    note: idea => idea.caters_for.length
      ? `<p class="tiny mt8">Caters for ${idea.caters_for.length} of ${wishes.length}: ${escapeHtml(idea.caters_for.map(id => wishNames.get(id)).join(", "))}</p>`
      : "",
    footer: () => goal === "MEMBER_WISHES"
      ? '<button class="btn btn-outline" type="button" data-goal="USE_UP_FOOD">Use up food instead</button>'
      : safeWishes.length ? '<button class="btn btn-outline" type="button" data-goal="MEMBER_WISHES">Cater for wishes instead</button>' : "",
    onDraw: bindGoals,
    isCurrent
  });

  // Switching goal starts a fresh set of ideas
  function bindGoals(root) {

    root.querySelectorAll("[data-goal]").forEach(button => {
      button.onclick = () => {
        goal = button.dataset.goal;
        panel.start();
      };
    });

  }

  bindGoals(screenElement);

}
