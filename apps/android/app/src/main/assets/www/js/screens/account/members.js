import { state } from "../../data/state.js";
import { getMembers, getSentInvitations, removeMember } from "../../services/households.js";
import { mutedCard, sectionHead, tabbar, toast, topbar } from "../../ui/components.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { enumLabel, escapeHtml, initials } from "../../utils/format.js";

// How each invitation status is coloured
const INVITATION_TONES = { PENDING: "blue", ACCEPTED: "ok" };

// Who belongs to the household; the owner also sees invitations sent
export function renderMembers() {

  tabbar("profile");

  const isOwner = state.household.role === "OWNER";
  const title = isOwner ? "Members and invitations" : "Members";

  loadScreen({ frame: topbar(title), label: "Loading members…" }, async () => {

    const [members, sent] = await Promise.all([getMembers(), isOwner ? getSentInvitations() : []]);
    return { members, sent };

  }, ({ members, sent }, isCurrent) => {

    paint(`
      ${topbar(title)}
      ${sectionHead("Members")}
      <div class="list-card">${members.map(member => memberRow(member, isOwner)).join("")}</div>

      ${isOwner ? `
        ${sectionHead("Invitations sent", '<button class="link" data-go="invite">Invite a member</button>')}
        ${sent.length ? `<div class="list-card">${sent.map(invitationRow).join("")}</div>` : mutedCard("You have not invited anyone yet.")}` : ""}`);

    bindRemoveMembers(isCurrent);

  });

}

function memberRow(member, isOwner) {

  const isMe = member.user_id === state.user.user_id;
  const canRemove = isOwner && !isMe && member.role !== "OWNER";

  return `
    <div class="invitation-sent">
      <span class="household-badge" aria-hidden="true">${escapeHtml(initials(member.display_name))}</span>
      <div class="grow">
        <strong>${escapeHtml(member.display_name)}${isMe ? " (you)" : ""}</strong>
        <p class="tiny">${escapeHtml(member.email)}</p>
      </div>
      <span class="tag ${member.role === "OWNER" ? "ok" : ""}">${member.role === "OWNER" ? "Owner" : "Member"}</span>
      ${canRemove ? `<button class="link danger" type="button" data-remove-member="${member.user_id}">Remove</button>` : ""}
    </div>`;

}

function bindRemoveMembers(isCurrent) {

  document.querySelectorAll("[data-remove-member]").forEach(button => {

    button.onclick = () => submitForm(button, async () => {

      await removeMember(button.dataset.removeMember);
      toast("Member removed.");
      reloadScreen(isCurrent);

    });

  });

}

function invitationRow(invitation) {

  const date = new Date(invitation.status === "PENDING" ? invitation.expires_at : invitation.updated_at)
    .toLocaleDateString(undefined, { day: "numeric", month: "short" });
  const when = invitation.status === "PENDING" ? `Open until ${date}` : `${enumLabel(invitation.status)} ${date}`;

  return `
    <div class="invitation-sent">
      <div class="grow">
        <strong>${escapeHtml(invitation.invitee_name)}</strong>
        <p class="tiny">${escapeHtml(invitation.invitee_email)}</p>
        <p class="tiny">${escapeHtml(when)}</p>
      </div>
      <span class="tag ${INVITATION_TONES[invitation.status] || ""}">${enumLabel(invitation.status)}</span>
    </div>`;

}
