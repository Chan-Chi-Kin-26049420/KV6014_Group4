import { clearSession, route, setRoute, state } from "./data/state.js";
import { loadAccount } from "./services/account.js";
import { toast } from "./ui/components.js";
import { $ } from "./ui/dom.js";
import { onClick } from "./ui/events.js";
import { go } from "./ui/navigation.js";
import { render } from "./ui/router.js";

// ===== 應用啟動流程 =====
// 1. 監聽全域點選（事件委託，見 ui/events.js）；
// 2. 監聽瀏覽器/Android 返回鍵觸發的 popstate；
// 3. 監聽 token 失效事件；
// 4. 先渲染一次登入頁，再嘗試用 sessionStorage 裡的 token 自動恢復登入。

$("#phone").addEventListener("click", onClick);
// 瀏覽器前進/後退時，popstate 會帶回歷史記錄裡的 route 物件；重新渲染即可。
window.addEventListener("popstate", event => {
  setRoute(event.state || { name: "plan", params: {} });
  render();
});
// api.js 在任何請求收到 401 時丟擲這個事件，這裡統一處理"登入過期"。
window.addEventListener("foodplan:session-expired", () => {
  clearSession();
  go("login", {}, false);
  toast("Your session has ended. Please log in again.");
});
// 初始 hash 固定成 #/login；用 replaceState 是為了不留下一條無意義的歷史記錄。
history.replaceState(route, "", "#/login");
render();

// 如果之前登入過（sessionStorage 裡還有 token），嘗試自動恢復：
// 先拉取使用者資訊，成功就直接進入 household 選擇頁；失敗說明 token 已失效，清掉會話回到登入頁。
if (state.settings.token) {
  loadAccount().then(() => go("households", {}, false)).catch(error => {
    clearSession();
    render();
    toast(error.message);
  });
}
