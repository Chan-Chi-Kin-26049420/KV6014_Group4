import { API_BASE_URL } from "../config.js";

// ===== 全域狀態 =====
// state：從伺服器拿到的"真實資料"（使用者、家庭、食材、庫存、餐點……）。
// route：目前頁面名稱和參數，例如 { name: "food", params: { id: "..." } }。
// ui：只影響目前介面的臨時狀態（搜尋詞、篩選、是否載入中、是否正在提交）。
// 這樣分開的好處是：伺服器資料只有一個來源，介面狀態重新整理時不會互相汙染。

export let state = emptyState();
export let route = { name: "login", params: {} };
export const ui = {
  mealFilter: "Breakfast", pantryFilter: "All", search: "", addTab: "name",
  selectedMealType: "LUNCH", loading: false, snackOpen: false, busy: false,
  addCategory: "Vegetables", addLocation: "Refrigerator", addState: "RAW"
};

// 建立一份空的初始狀態；token 從 sessionStorage 恢復，重新整理頁面後仍保持登入。
function emptyState() {
  return {
    user: null, household: null, households: [], invitations: [],
    items: [], storage: [], unplanned: [], recipes: [], meals: [],
    settings: { apiBase: API_BASE_URL, token: sessionStorage.getItem("foodplan.token") || "" }
  };
}

// 登出或 token 失效時呼叫：清掉會話和所有快取資料，避免下一個帳號看到上一個帳號的內容。
export function clearSession() {
  sessionStorage.removeItem("foodplan.token");
  state = emptyState();
  ui.loading = false;
  ui.search = "";
  ui.pantryFilter = "All";
  ui.addCategory = "Vegetables";
  ui.addLocation = "Refrigerator";
  ui.addState = "RAW";
}

// 登入成功後儲存 token；sessionStorage 在關閉 WebView/標籤頁後自動清空。
export function setToken(token) {
  state.settings.token = token;
  sessionStorage.setItem("foodplan.token", token);
}

// 只更新"目前路由"，不負責渲染；渲染由 navigation.js 的 go() 統一觸發。
export function setRoute(nextRoute) {
  route = nextRoute;
}
