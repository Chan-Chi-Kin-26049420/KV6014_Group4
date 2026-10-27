import { state } from "../data/state.js";

// ===== 網路層 =====
// 所有後端請求都經過這裡，好處是：token、超時、錯誤提示格式只維護一份。
// path 以 / 開頭，例如 "/users/me"；完整地址 = API_BASE_URL + path。
export async function apiRequest(path, { method = "GET", body, authenticated = true } = {}) {
  const headers = new Headers();
  const token = state.settings.token;
  // 需要登入的介面自動帶上 Bearer token。
  if (authenticated && token) headers.set("Authorization", `Bearer ${token}`);
  // 普通物件自動轉成 JSON；URLSearchParams（登入表單）保持原樣，
  // 這樣瀏覽器會自己設定 application/x-www-form-urlencoded。
  if (body && !(body instanceof URLSearchParams)) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }
  // 15 秒超時：網路卡住時主動中斷，避免介面一直轉圈。
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(`${state.settings.apiBase.replace(/\/$/, "")}${path}`, {
      method, headers, body, signal: controller.signal, credentials: "omit"
    });
    // 204 No Content 沒有回應內容，直接當成 null。
    const data = response.status === 204 ? null : await response.json();
    if (!response.ok) {
      // 401 且 token 沒有在請求期間被換掉 → 說明目前會話失效，通知 app.js 統一登出。
      if (response.status === 401 && authenticated && state.settings.token === token) {
        window.dispatchEvent(new Event("foodplan:session-expired"));
      }
      // FastAPI 的錯誤可能是字串、物件陣列（表單校驗）或特定錯誤碼，這裡統一翻譯成英文短句。
      const detail = data?.detail;
      const message = Array.isArray(detail)
        ? detail.map(item => `${item.loc?.slice(1).join(" ") || "Input"}: ${item.msg}`).join(". ")
        : detail === "LOGIN_BAD_CREDENTIALS" ? "Check your email and password."
        : typeof detail === "string" ? detail : "The request could not be completed.";
      throw new Error(message);
    }
    return data;
  } catch (error) {
    // 把底層異常翻譯成使用者能看懂的提示。
    if (error.name === "AbortError") throw new Error("The request timed out. Please try again.");
    if (error instanceof TypeError) throw new Error("Cannot reach FoodPlan. Check your connection and try again.");
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

// 生成目前 household 下的資源路徑，例如 /households/<uuid>/food。
// 每個 household 的資料是隔離的，所以幾乎所有業務介面都要帶 household_id。
export function householdPath(resource = "") {
  if (!state.household) throw new Error("Choose a household first.");
  return `/households/${encodeURIComponent(state.household.household_id)}${resource}`;
}
