import { ui } from "../data/state.js";

// 表單提交的統一包裝器，解決三件事：
// 1. 防止使用者連續點選造成重複請求（ui.busy 全域鎖）；
// 2. 提交期間禁用所有按鈕，給使用者"正在處理"的反饋；
// 3. 捕獲異常並顯示在表單內的 [role="alert"] 區域，而不是彈窗。
export async function submitForm(form, operation) {
  if (ui.busy) return;
  ui.busy = true;
  const buttons = [...form.querySelectorAll('button[type="submit"]')];
  const error = form.querySelector('[role="alert"]');
  buttons.forEach(button => button.disabled = true);
  if (error) error.hidden = true;
  try { await operation(); }
  catch (failure) {
    if (error) { error.textContent = failure.message; error.hidden = false; }
  } finally {
    ui.busy = false;
    buttons.forEach(button => button.disabled = false);
  }
}
