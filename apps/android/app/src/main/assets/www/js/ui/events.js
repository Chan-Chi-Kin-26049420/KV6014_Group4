import { state, ui } from "../data/state.js";
import { logout, loadHouseholds } from "../services/account.js";
import { toast } from "./components.js";
import { go } from "./navigation.js";

// 全域點選委託：整個 App 只掛一個 click 監聽，減少重複綁定。
// 兩類約定：
//   data-go="頁面名"  → 導航（可帶 data-id / data-date）
//   data-act="動作名" → 執行動作（logout / back）
export async function onClick(event) {
  // 正在提交表單時忽略點選，防止重複請求。
  if (ui.busy) return;
  const navigation = event.target.closest("[data-go]");
  try {
    if (navigation) {
      // 去家庭選擇頁之前先重新整理邀請列表，保證看到最新邀請。
      if (navigation.dataset.go === "households") {
        ui.busy = true;
        try { await loadHouseholds(); } finally { ui.busy = false; }
      }
      go(navigation.dataset.go, { id: navigation.dataset.id, date: navigation.dataset.date });
      return;
    }
    const action = event.target.closest("[data-act]");
    if (action?.dataset.act === "logout") {
      // 先調後端登出，再清本地狀態，最後用 replaceState 回登入頁。
      ui.busy = true;
      try { await logout(); go("login", {}, false); } finally { ui.busy = false; }
    } else if (action?.dataset.act === "back") {
      // 有歷史記錄就用瀏覽器返回；直接開啟深連結時沒有歷史，就回到合理首頁。
      if (history.state && history.length > 1) history.back();
      else go(state.household ? "plan" : "households", {}, false);
    }
  } catch (error) { toast(error.message); }
}
