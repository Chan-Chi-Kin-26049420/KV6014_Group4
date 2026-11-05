import { state } from "../../data/state.js";
import { DIETS } from "../../data/options.js";
import { getHouseholds, getInvitations } from "../../services/households.js";
import { getMyFoodPreferences } from "../../services/preferences.js";
import { ICONS } from "../../ui/assets.js";
import { header, sectionHead, tabbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, initials } from "../../utils/format.js";

export function renderProfile() {

  tabbar("profile");

  const frame = header("Profile");

  loadScreen({ frame, label: "Loading your profile…" }, async () => {

    const [invitations, preferences, households] = await Promise.all([getInvitations(), getMyFoodPreferences(), getHouseholds()]);
    return { invitations, preferences, households };

  }, ({ invitations, preferences, households }) => {

    const { household, user } = state;

    paint(`
      ${frame}
      <section class="profile-card">
        <span class="avatar">${escapeHtml(initials(user.display_name))}</span>
        <div class="grow">
          <strong>${escapeHtml(user.display_name)}</strong>
          <p class="tiny">${escapeHtml(user.email)}</p>
        </div>
      </section>

      ${sectionHead("Food preferences", '<button class="pill" data-go="food-preferences">Edit</button>')}
      ${preferenceSummary(preferences, households)}

      ${sectionHead("Households")}
      <div class="list-card">
        ${linkRow("manage-household", `View ${household.display_name}`, `<span class="tag ok">${household.role === "OWNER" ? "Owner" : "Member"}</span>`)}
        ${linkRow("households", "See invitations", invitations.length ? `<span class="tag blue">${invitations.length} new</span>` : "")}
      </div>

      <button class="btn btn-outline profile-logout" data-act="logout">Log out</button>`);

  });

}

// What I have told the household about my food, and who can see it
function preferenceSummary(preferences, households) {

  const chips = [
    ...preferences.diets.map(diet => `<span class="tag ok">${escapeHtml(DIETS.find(([value]) => value === diet)?.[1] || diet)}</span>`),
    ...preferences.allergies.map(name => `<span class="tag allergy">Allergic: ${escapeHtml(name)}</span>`),
    ...preferences.avoids.map(name => `<span class="tag soon">Avoids: ${escapeHtml(name)}</span>`)
  ];
  const shared = households.filter(household => preferences.shared_household_ids.includes(household.household_id)).map(household => household.display_name);

  if (!chips.length && !preferences.notes) {
    return `
      <div class="card preference-card">
        <p class="muted">Add diets, allergies or foods you avoid so meals and recipe ideas can suit you.</p>
        <button class="btn btn-soft mt12" data-go="food-preferences">Add food preferences</button>
      </div>`;
  }

  return `
    <div class="card preference-card">
      <div class="tags">${chips.join("")}</div>
      ${preferences.notes ? `<p class="mt8">${escapeHtml(preferences.notes)}</p>` : ""}
      <p class="tiny mt12">${shared.length ? `Shared with ${escapeHtml(shared.join(", "))}` : "Private: no household can see them"}</p>
    </div>`;

}

export function linkRow(route, label, extra = "") {

  return `<button class="profile-link" data-go="${route}"><span>${escapeHtml(label)}</span><span class="row gap8">${extra}<span class="chev">${ICONS.chevron}</span></span></button>`;

}
