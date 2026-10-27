import { route, setRoute } from "../data/state.js";
import { screenEl } from "./dom.js";
import { render } from "./router.js";

// 頁面跳轉的唯一入口。
// go(name, params, push)：
//   name   —— 目標頁面名，對應 router.js 裡的 screens 對映；
//   params —— 頁面參數，例如 food 詳情需要 id，meal plan 需要 date；
//   push   —— true 表示新增一條瀏覽器歷史；false 表示替換目前記錄（用於登入後跳轉、儲存後原地重新整理）。
// URL 形如：#/food/<id> 或 #/meals?date=2026-10-26，瀏覽器前進/後退才能正常工作。
export function go(name, params = {}, push = true) {
  setRoute({ name, params });
  // 只把必要參數寫進 hash：id 和 date。其他參數只留在記憶體 route 裡。
  const hash = `#/${name}${params.id ? "/" + params.id : ""}${params.date ? "?date=" + params.date : ""}`;
  if (push) {
    // 正常導航：新增歷史記錄，系統返回鍵可以回到上一頁。
    history.pushState({ ...route }, "", hash);
  } else {
    // 替換目前記錄：避免"登入 → 首頁"後按返回又回到登入頁。
    history.replaceState({ ...route }, "", hash);
  }
  render();
  // 換頁後回到頂部，否則會保留上一頁的滾動位置。
  screenEl.scrollTop = 0;
}
