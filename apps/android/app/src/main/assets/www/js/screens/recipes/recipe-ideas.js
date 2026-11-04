import { rememberCurrentView } from "../../data/state.js";
import { getRecipeIdeas, saveRecipeIdea } from "../../services/recipes.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { ideaPanel } from "./ideas.js";

// General recipe ideas from AI Helper, for what you fancy or to use up food at home; keep the ones you like
export function renderRecipeIdeas() {

  hideTabbar();

  const isCurrent = rememberCurrentView("recipe-ideas");

  paint(`
    ${topbar("Suggest recipes")}
    <form id="ideas-form" class="card mb16">
      ${inputField("What do you fancy? (optional)", { id: "ideas-request", name: "request", attributes: 'maxlength="200" placeholder="Something with beef"' })}
      <p class="tiny mb16">Leave it empty to use up the food at home. Nothing is saved until you keep a recipe.</p>
      <button class="btn btn-primary" type="submit">Suggest recipes</button>
    </form>
    ${formError("mb12", "keep-error")}
    <div id="ai-ideas"></div>`);

  const form = $("#ideas-form");
  let request = null;

  const panel = ideaPanel($("#ai-ideas"), {
    loadingLabel: () => request ? `AI Helper is finding recipes for ${request}…` : "AI Helper is looking at your food…",
    heading: () => request ? `For: ${request}` : "Using up food at home",
    load: exclude => getRecipeIdeas({ request, exclude }),
    // A saved recipe it suggests is already kept
    action: (idea, index) => idea.recipe_id
      ? `<button class="btn btn-soft" data-go="recipe" data-id="${idea.recipe_id}">View recipe</button>`
      : `<button class="btn btn-primary" type="button" data-idea-action="${index}">Keep recipe</button>`,
    onAction: (button, idea) => submitForm(button, async () => {

      const saved = await saveRecipeIdea(idea);

      if (isCurrent()) {
        button.outerHTML = `<button class="btn btn-soft" data-go="recipe" data-id="${saved.recipe_id}">View recipe</button>`;
        toast(`${saved.name} saved to your recipes.`);
      }

    }, $("#keep-error")),
    isCurrent
  });

  form.onsubmit = event => {

    event.preventDefault();
    request = $("#ideas-request").value.trim() || null;
    panel.start();

  };

}
