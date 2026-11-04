import { state } from "../../data/state.js";
import { getInvitations } from "../../services/households.js";
import { ICONS } from "../../ui/assets.js";
import { header, sectionHead, tabbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, initials } from "../../utils/format.js";

export function renderProfile() {

  tabbar("profile");

  const frame = header("Profile");

  loadScreen({ frame, label: "Loading your profile…" }, () => getInvitations(), invitations => {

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

      ${sectionHead("Households")}
      <div class="list-card">
        ${linkRow("manage-household", `View ${household.display_name}`, `<span class="tag ok">${household.role === "OWNER" ? "Owner" : "Member"}</span>`)}
        ${linkRow("households", "See invitations", invitations.length ? `<span class="tag blue">${invitations.length} new</span>` : "")}
      </div>

      <button class="btn btn-outline profile-logout" data-act="logout">Log out</button>`);

  });

}

export function linkRow(route, label, extra = "") {

  return `<button class="profile-link" data-go="${route}"><span>${escapeHtml(label)}</span><span class="row gap8">${extra}<span class="chev">${ICONS.chevron}</span></span></button>`;

}
