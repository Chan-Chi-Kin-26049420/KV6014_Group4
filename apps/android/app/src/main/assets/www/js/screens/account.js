import { state, ui } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { loadHouseholds, login, registerAccount, selectHousehold } from "../services/account.js";
import { topbar } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenEl, tabbarEl } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { escapeHtml, initials } from "../utils/format.js";

// ===== 登入 / 註冊、家庭選擇、邀請 =====
// 這三個頁面都不顯示底部導航，屬於"進入主介面之前"的流程。

// 登入和註冊共用一套模板：register 為 true 時多一個姓名輸入框，按鈕文案也不同。
// 兩處切換不跳路由，直接重新渲染目前函式，輸入框會重置。
export function renderLogin(register = false) {
  tabbarEl.hidden = true;
  screenEl.classList.add("no-tabs");
  screenEl.innerHTML = `
    <section class="account-intro">
      <span class="brand-mark" aria-hidden="true">🍃</span>
      <p class="eyebrow">FoodPlan</p>
      <h1>Less waste.<br>Better meals.</h1>
      <p class="muted">One shared household record for the food you have and the meals you plan.</p>
    </section>
    <section class="card">
      <h2 class="mb16">${register ? "Create your account" : "Welcome back"}</h2>
      <form id="login-form">
        ${register ? '<div class="field"><label for="display-name">Your name</label><input id="display-name" name="displayName" autocomplete="name" required maxlength="100" placeholder="e.g. Venus Lau"></div>' : ""}
        <div class="field"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="username" required placeholder="you@example.com"></div>
        <div class="field"><label for="password">Password</label><input id="password" name="password" type="password" autocomplete="${register ? "new-password" : "current-password"}" ${register ? 'minlength="8" maxlength="128"' : ""} required placeholder="Your password"></div>
        <p class="error mb8" id="account-error" role="alert" hidden></p>
        <button class="btn btn-primary" type="submit">${register ? "Create account" : "Log in"}</button>
      </form>
      <button class="link mt16" id="toggle-registration" style="width:100%;justify-content:center">${register ? "Already have an account? Log in" : "New to FoodPlan? Create an account"}</button>
    </section>
    <p class="tiny center mt16">Cook well. Waste less.</p>`;
  $("#toggle-registration").onclick = () => renderLogin(!register);
  $("#login-form").onsubmit = async event => {
    event.preventDefault();
    const form = event.currentTarget;
    // submitForm 負責禁用按鈕、顯示錯誤；成功後替換歷史記錄進入家庭選擇頁。
    await submitForm(form, async () => {
      if (register) await registerAccount(form.displayName.value.trim(), form.email.value, form.password.value);
      else await login(form.email.value, form.password.value);
      go("households", {}, false);
    });
  };
}

// 家庭選擇頁：列出"我加入的家庭"和"待接受的邀請"，並提供建立/重新整理/退出。
export function renderHouseholds() {
  tabbarEl.hidden = true;
  screenEl.classList.add("no-tabs");
  screenEl.innerHTML = `
    ${topbar("Your households", `<span class="avatar soft" style="width:34px;height:34px;border-radius:12px;font-size:12px">${escapeHtml(initials(state.user.display_name))}</span>`)}
    <section class="mini-hero">
      ${ICONS.leaf}
      <p class="eyebrow">Welcome, ${escapeHtml(state.user.display_name.split(" ")[0])}</p>
      <h2>Who are you planning with?</h2>
      <p class="muted">Choose a household to open its shared food record and meal plan.</p>
    </section>
    <div class="card card-list mb16">
      ${state.households.map(household => `<button class="household-choice" data-household="${escapeHtml(household.household_id)}">
        <span class="row gap10"><span class="avatar soft" style="width:40px;height:40px;border-radius:13px;font-size:13px">${escapeHtml(initials(household.display_name))}</span><span><strong>${escapeHtml(household.display_name)}</strong><span class="muted">${household.role === "OWNER" ? "Owner" : "Member"}</span></span></span>
        <span class="tag">Open</span>
      </button>`).join("") || '<p class="muted" style="padding:14px 0">Create a household or accept an invitation to get started.</p>'}
    </div>
    <div class="card mb16">
      <h2 class="mb8">Join a household</h2>
      <p class="muted mb8">Ask the household owner to invite your registered email: <strong>${escapeHtml(state.user.email)}</strong>.</p>
      ${(state.invitations || []).map(invitation => `<div class="invitation-row"><span>${escapeHtml(invitation.household_name)}</span><button class="btn btn-primary btn-sm" data-invitation="${invitation.invitation_id}">Accept</button></div>`).join("") || '<p class="tiny">No pending invitations.</p>'}
      <button class="link mt12" id="refresh-households">Refresh invitations ${ICONS.chevron}</button>
    </div>
    <details class="card details-card mb16">
      <summary>Create a household ${ICONS.chevron}</summary>
      <form id="create-household" class="mt16"><div class="field"><label for="household-name">Household name</label><input id="household-name" name="displayName" maxlength="100" required placeholder="e.g. Our home"></div><button class="btn btn-primary" type="submit">${ICONS.plus}Create household</button></form>
    </details>
    <p class="error" id="account-error" role="alert" hidden></p>
    <button class="btn btn-outline" data-act="logout">Log out</button>`;
  // 點某個家庭：載入該家庭的食材/庫存/餐點，成功後進入首頁。
  // 用 replaceState（go 的第三個參數 false），按返回鍵不會再回到選擇頁。
  screenEl.querySelectorAll("[data-household]").forEach(button => {
    button.onclick = async () => submitForm(button, async () => {
      if (!await selectHousehold(button.dataset.household)) return;
      go("plan", {}, false);
    });
  });
  // 接受邀請：後端返回剛加入的家庭，接著直接選中並進入首頁。
  screenEl.querySelectorAll("[data-invitation]").forEach(button => {
    button.onclick = async () => submitForm(button, async () => {
      const household = await apiRequest(`/users/me/invitations/${button.dataset.invitation}/accept`, { method: "POST" });
      await loadHouseholds();
      if (await selectHousehold(household.household_id)) go("plan", {}, false);
    });
  });
  const refresh = $("#refresh-households");
  // 重新整理邀請：重新拉取列表後原地重渲染，不需要整頁重新整理。
  if (refresh) refresh.onclick = () => submitForm(refresh, async () => { await loadHouseholds(); renderHouseholds(); });
  const form = $("#create-household");
  // 建立家庭：先 POST 建立，再重新整理列表，再選中新家庭進入首頁。
  if (form) form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const household = await apiRequest("/households", { method: "POST", body: { display_name: form.displayName.value.trim() } });
      await loadHouseholds();
      if (await selectHousehold(household.household_id)) go("plan", {}, false);
    });
  };
}

// 邀請成員：輸入對方註冊郵箱和有效期，後端建立邀請記錄。
// 邀請成功後把表單替換成成功提示，避免重複提交。
export function renderInvite() {
  tabbarEl.hidden = true;
  screenEl.classList.add("no-tabs");
  screenEl.innerHTML = `${topbar("Invite a member")}
    <section class="mini-hero">
      ${ICONS.leaf}
      <p class="eyebrow">${escapeHtml(state.household.display_name)}</p>
      <h2>Plan together, waste less.</h2>
      <p class="muted">Invite someone who shares your kitchen. They can accept from their household screen.</p>
    </section>
    <form class="card" id="invite-form">
      <div class="field"><label for="invite-email">Registered email</label><input id="invite-email" name="email" type="email" required placeholder="name@example.com"></div>
      <div class="field"><label for="invite-days">Valid for (days)</label><input id="invite-days" name="days" type="number" min="1" max="30" value="7" required></div>
      <p class="error mb8" id="account-error" role="alert" hidden></p>
      <button class="btn btn-primary" type="submit">${ICONS.plus}Create invitation</button>
    </form>
    <button class="btn btn-soft mt16" data-go="family">Back to family</button>`;
  const form = $("#invite-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      await apiRequest(householdPath("/invitations"), { method: "POST", body: { email: form.email.value, expires_in_days: Number(form.days.value) } });
      form.innerHTML = '<h2>Invitation created</h2><p class="muted mt8">The member can now accept it from their household screen.</p>';
    });
  };
}

// 帳號頁專用的提交包裝器。
// 與 ui/forms.js 的區別：這裡提交的可能是普通 <button>（不是 <form>），
// 而且錯誤必須顯示在頁面裡固定 id 為 #account-error 的位置。
async function submitForm(element, operation) {
  if (ui.busy) return;
  ui.busy = true;
  const buttons = element.matches("button") ? [element] : [...element.querySelectorAll("button")];
  buttons.forEach(button => button.disabled = true);
  const error = $("#account-error");
  if (error) error.hidden = true;
  try { await operation(); }
  catch (failure) {
    const current = $("#account-error");
    if (current) { current.textContent = failure.message; current.hidden = false; }
  } finally {
    ui.busy = false;
    buttons.forEach(button => button.disabled = false);
  }
}
