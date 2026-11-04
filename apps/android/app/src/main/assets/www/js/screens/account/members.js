import { state } from "../../data/state.js";
import { getMembers, getSentInvitations } from "../../services/households.js";
import { mutedCard, sectionHead, tabbar, topbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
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

  }, ({ members, sent }) => paint(`
    ${topbar(title)}
    ${sectionHead("Members")}
    <div class="list-card">${members.map(memberRow).join("")}</div>

    ${isOwner ? `
      ${sectionHead("Invitations sent", '<button class="link" data-go="invite">Invite a member</button>')}
      ${sent.length ? `<div class="list-card">${sent.map(invitationRow).join("")}</div>` : mutedCard("You have not invited anyone yet.")}` : ""}`));

}

function memberRow(member) {

  const isMe = member.user_id === state.user.user_id;

  return `
    <div class="invitation-sent">
      <span class="household-badge" aria-hidden="true">${escapeHtml(initials(member.display_name))}</span>
      <div class="grow">
        <strong>${escapeHtml(member.display_name)}${isMe ? " (you)" : ""}</strong>
        <p class="tiny">${escapeHtml(member.email)}</p>
      </div>
      <span class="tag ${member.role === "OWNER" ? "ok" : ""}">${member.role === "OWNER" ? "Owner" : "Member"}</span>
    </div>`;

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
