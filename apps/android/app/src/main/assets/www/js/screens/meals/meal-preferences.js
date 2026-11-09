import { DIETS } from "../../data/options.js";
import { isFoodNamed } from "../../utils/food-names.js";
import { escapeHtml } from "../../utils/format.js";

// Food preferences shared by the people eating a meal, and where the meal's food clashes with them

// Shared preferences of everyone who may eat: all but those who said they are not eating at home
export function eatingPreferences(preferences, attendance) {

  const away = new Set(attendance.filter(response => response.attendance_status === "NOT_ATTENDING").map(response => response.user_id));

  return preferences.filter(member => !away.has(member.user_id));

}

// Reserved food or recipe ingredients that someone eating is allergic to or avoids
function preferenceClashes(members, reserved, recipe) {

  const foods = [
    ...reserved.map(food => ({ name: food.name, where: "is reserved" })),
    ...(recipe?.ingredients || []).map(ingredient => ({ name: ingredient.name, where: "is in the recipe" }))
  ];
  const clashes = [];

  for (const member of members) {
    for (const [names, verb] of [[member.allergies, "is allergic to"], [member.avoids, "avoids"]]) {
      for (const name of names) {
        const food = foods.find(item => isFoodNamed(item.name, name));
        if (food && !clashes.some(clash => clash.member === member && clash.name === name)) {
          clashes.push({ member, name, allergy: verb === "is allergic to", text: `${food.name} ${food.where}, and ${member.user_name} ${verb} ${name.toLowerCase()}.` });
        }
      }
    }
  }

  // Allergies first
  return clashes.sort((first, second) => second.allergy - first.allergy);

}

// A warning when reserved food or the recipe clashes with someone eating; empty when nothing does
export function preferenceWarning(members, reserved, recipe) {

  const clashes = preferenceClashes(members, reserved, recipe);

  if (!clashes.length) {
    return "";
  }

  return `
    <div class="preference-warning ${clashes.some(clash => clash.allergy) ? "allergy" : ""}" role="note">
      ${clashes.map(clash => `<p>${escapeHtml(clash.text)}</p>`).join("")}
    </div>`;

}

export function preferenceSection(members, reserved, recipe) {

  if (!members.length) {
    return `
      <div class="card">
        <p class="muted">Nobody eating has shared their food preferences.</p>
        <button class="link mt8" data-go="food-preferences">Share yours from your profile</button>
      </div>`;
  }

  const label = diet => DIETS.find(([value]) => value === diet)?.[1] || diet;

  return `
    ${preferenceWarning(members, reserved, recipe)}
    <div class="list-card" id="meal-preferences">
      ${members.map(member => `
        <div class="preference-row">
          <strong>${escapeHtml(member.user_name)}</strong>
          <div class="tags">
            ${member.diets.map(diet => `<span class="tag ok">${escapeHtml(label(diet))}</span>`).join("")}
            ${member.allergies.map(name => `<span class="tag allergy">Allergic: ${escapeHtml(name)}</span>`).join("")}
            ${member.avoids.map(name => `<span class="tag soon">Avoids: ${escapeHtml(name)}</span>`).join("")}
          </div>
          ${member.notes ? `<p class="tiny">${escapeHtml(member.notes)}</p>` : ""}
        </div>`).join("")}
    </div>`;

}

// Who eating is allergic to a food the wish names, such as "Ben is allergic to peanuts"; empty when nobody is
export function wishAllergyText(wish, members) {

  const clashes = members.flatMap(member => member.allergies
    .filter(name => isFoodNamed(wish.description, name))
    .map(name => `${member.user_name} is allergic to ${name.toLowerCase()}`));

  return clashes.join(", ");

}
