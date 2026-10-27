import { clearSession, setToken, state, ui } from "../data/state.js";
import { apiRequest } from "./api.js";

// ===== 帳號與家庭 =====
// 登入介面使用 OAuth2 password 格式（username + password），所以 body 用 URLSearchParams。
export async function login(email, password) {
  clearSession();
  const session = await apiRequest("/auth/login", {
    method: "POST", authenticated: false,
    body: new URLSearchParams({ username: email, password })
  });
  setToken(session.access_token);
  // 拿到 token 後立刻拉取使用者資訊和家庭列表，保證後續頁面有資料。
  await loadAccount();
}

// 註冊成功後直接呼叫 login，使用者不需要再手動登入一次。
export async function registerAccount(displayName, email, password) {
  await apiRequest("/auth/register", {
    method: "POST", authenticated: false,
    body: { display_name: displayName, email, password }
  });
  await login(email, password);
}

export async function loadAccount() {
  state.user = await apiRequest("/users/me");
  await loadHouseholds();
}

// 家庭列表和"別人邀請我加入"的邀請一起載入。
export async function loadHouseholds() {
  state.households = await apiRequest("/households");
  state.invitations = await apiRequest("/users/me/invitations");
}

// generation（代次）用來解決"快速連續切換家庭"的競態問題：
// 如果使用者先點 A 家庭、馬上又點 B 家庭，A 的請求可能後返回。
// 每次選擇都 ++，回來時只有"最新一代"的請求才允許寫入 state。
let householdLoad = 0;

export async function selectHousehold(householdId) {
  const household = state.households.find(item => item.household_id === householdId);
  if (!household) throw new Error("This household is not available to your account.");
  const generation = ++householdLoad;
  const token = state.settings.token;
  // 先清空舊家庭的資料，避免切換瞬間頁面還顯示上一個家庭的內容。
  state.household = null;
  for (const key of ["items", "storage", "unplanned", "recipes", "meals"]) state[key] = [];
  ui.search = "";
  ui.pantryFilter = "All";
  ui.loading = true;
  try {
    const base = `/households/${encodeURIComponent(householdId)}`;
    // 5 個介面互不依賴，用 Promise.all 並行請求，減少等待時間。
    const [items, storage, unplanned, recipes, meals] = await Promise.all([
      apiRequest(`${base}/food/items`), apiRequest(`${base}/food/storage`), apiRequest(`${base}/food/storage/unplanned`),
      apiRequest(`${base}/recipes`), apiRequest(`${base}/meals`)
    ]);
    // 請求回來時如果已經切到別的家庭，或 token 變了，就丟棄這次結果。
    if (generation !== householdLoad || token !== state.settings.token) return false;
    Object.assign(state, { household, items, storage, unplanned, recipes, meals });
    return true;
  } finally {
    if (generation === householdLoad) ui.loading = false;
  }
}

// 先通知後端登出 token，再清空本地狀態；即使後端失敗也繼續本地清理。
export async function logout() {
  await apiRequest("/auth/logout", { method: "POST" });
  householdLoad += 1;
  clearSession();
}
