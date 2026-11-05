import { DIETS } from "../../data/options.js";
import { loadingPlaceholder, mutedCard } from "../../ui/components.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";

// Recipe ideas shared by Find recipes (for a meal) and Suggest recipes (general)

// What the food at home covers, and what would need buying
export function ingredientLines(match) {

  return match.ingredients.map(ingredient => {
    const missing = Number(ingredient.missing) > 0;
    return `<p class="ingredient-line ${missing ? "missing" : ""}"><span>${escapeHtml(ingredient.name)} ${qtyLabel(ingredient.quantity, ingredient.unit)}</span><span>${missing ? `Buy ${qtyLabel(ingredient.missing, ingredient.unit)}` : "At home"}</span></p>`;
  }).join("");

}

// How the idea allows for the food preferences of those eating: allergies the server confirmed are absent,
// avoided foods it still has, and the diets AI Helper was asked to suit
function preferenceChecks(match) {

  const allergies = match.allergies_checked || [];
  const avoids = match.avoids_found || [];
  const diets = match.diets_considered || [];

  if (!allergies.length && !avoids.length && !diets.length) {
    return "";
  }

  const label = diet => DIETS.find(([value]) => value === diet)?.[1].toLowerCase() || diet;

  return `
    <div class="preference-checks" aria-label="Food preferences">
      ${allergies.map(name => `<p class="checked">✓ No ${escapeHtml(name.toLowerCase())} (allergy)</p>`).join("")}
      ${avoids.map(name => `<p class="avoided">Has ${escapeHtml(name.toLowerCase())}, which someone avoids</p>`).join("")}
      ${diets.length ? `<p>Asked to suit: ${escapeHtml(diets.map(label).join(", "))}</p>` : ""}
    </div>`;

}

// A recipe with how the food at home covers it; the note and actions depend on the page
function ideaCard(match, actions, note = "") {

  const summary = match.missing_count ? `${plural(match.missing_count, "ingredient")} to buy` : "You have everything";

  return `
    <article class="idea-card">
      <div class="row between gap8"><h3>${escapeHtml(match.name)}</h3><span class="tag ${match.missing_count ? "soon" : "ok"}">${summary}</span></div>
      ${match.recipe_id ? '<p class="tiny">Your recipe</p>' : ""}
      ${note}
      ${match.reason ? `<p class="muted mt8">${escapeHtml(match.reason)}</p>` : ""}
      ${preferenceChecks(match)}
      ${match.uses_first.length ? `<p class="tiny mt8">Uses first: ${escapeHtml(match.uses_first.join(", "))}</p>` : ""}
      <div class="mt12">${ingredientLines(match)}</div>
      <div class="idea-actions">${actions}</div>
    </article>`;

}

/*
 * AI Helper ideas in one area of the page. They stay for this visit only: turning one down asks
 * for others without it, and "Show more ideas" leaves out the ones already shown.
 * load(exclude) fetches ideas; action(idea, index) is the main button; onAction runs when it is tapped;
 * note(idea) adds a line to each idea, such as the wishes it caters for.
 */
export function ideaPanel(area, { loadingLabel, heading, load, action, onAction, note = () => "", footer = () => "", onDraw = () => {}, isCurrent }) {

  const ideas = { shown: [], rejected: [] };

  const ask = async () => {

    area.innerHTML = loadingPlaceholder(loadingLabel());
    area.scrollIntoView({ block: "start" });

    try {
      ideas.shown = await load([...ideas.rejected, ...ideas.shown.map(idea => idea.name)].slice(-20));
    } catch (error) {
      if (isCurrent()) {
        area.innerHTML = `<p class="error" role="alert">${escapeHtml(error.message)}</p><button class="btn btn-soft mt12" type="button" data-ask-again>Try again</button>`;
        area.querySelector("[data-ask-again]").onclick = ask;
      }
      return;
    }

    if (isCurrent()) {
      draw();
    }

  };

  const draw = () => {

    area.innerHTML = `
      <p class="ideas-heading"><strong>${escapeHtml(heading())}</strong></p>
      ${ideas.shown.length
        ? `<div class="idea-list">${ideas.shown.map((idea, index) => ideaCard(idea, `
          ${action(idea, index)}
          <button class="btn btn-outline" type="button" data-reject-idea="${index}">Not this one</button>`, note(idea))).join("")}</div>`
        : mutedCard("No new ideas fit right now. Ideas are left out when they have a food someone eating is allergic to, use nothing from home when using up food, or meet no wish. Try Show more ideas.")}
      <div class="idea-actions">
        <button class="btn btn-soft" type="button" data-ask-again>Show more ideas</button>
        ${footer()}
      </div>`;

    area.querySelector("[data-ask-again]").onclick = ask;

    area.querySelectorAll("[data-idea-action]").forEach(button => {
      button.onclick = () => onAction(button, ideas.shown[Number(button.dataset.ideaAction)]);
    });

    area.querySelectorAll("[data-reject-idea]").forEach(button => {
      button.onclick = () => {
        const [idea] = ideas.shown.splice(Number(button.dataset.rejectIdea), 1);
        ideas.rejected.push(idea.name);
        draw();
      };
    });

    onDraw(area);

  };

  // A new kind of request starts a fresh set of ideas
  const start = () => {

    ideas.shown = [];
    ideas.rejected = [];
    ask();

  };

  return { start };

}
