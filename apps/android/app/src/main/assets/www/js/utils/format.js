// ===== 格式化工具 =====
// 這裡集中處理日期、時間、數量、姓名縮寫和 HTML 轉義，
// 保證整個 App 的顯示格式一致（統一使用 en-GB，不隨裝置語言變化）。

export function todayISO() {
  const date = new Date();
  return isoDate(date);
}

// 輸出 YYYY-MM-DD，直接使用本地時區，避免 toISOString() 因 UTC 偏移導致日期差一天。
export function isoDate(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

// 把 YYYY-MM-DD 轉成本地 Date；拆開年月日構造，避免 new Date("2026-10-26") 被當成 UTC。
export function dateFromISO(value) {
  if (!value) return new Date();
  const [year, month, day] = String(value).slice(0, 10).split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function addDaysISO(value, amount) {
  const date = dateFromISO(value);
  date.setDate(date.getDate() + amount);
  return isoDate(date);
}

// 一週從星期一開始。getDay() 的週日是 0，所以 (getDay()+6)%7 把週一對映成 0。
export function startOfWeekISO(value = todayISO()) {
  const date = dateFromISO(value);
  const offset = (date.getDay() + 6) % 7;
  date.setDate(date.getDate() - offset);
  return isoDate(date);
}

export function weekdayShort(value) {
  return dateFromISO(value).toLocaleDateString("en-GB", { weekday: "short" }).slice(0, 3);
}

export function dayNumber(value) {
  return dateFromISO(value).getDate();
}

export function monthShort(value) {
  return dateFromISO(value).toLocaleDateString("en-GB", { month: "short" });
}

export function longDate(value) {
  return dateFromISO(value).toLocaleDateString("en-GB", {
    weekday: "long", day: "numeric", month: "long"
  });
}

export function shortDate(value) {
  const date = dateFromISO(value);
  return `${date.getDate()} ${date.toLocaleDateString("en-GB", { month: "short" })}`;
}

// 把日期顯示成 Today / Tomorrow / Yesterday / In 3 days / 23 Oct。
// 用"當天 00:00"相減，避免夏令時和時分秒造成 ±1 天誤差。
export function relativeDate(value) {
  if (!value) return "Today";
  const target = dateFromISO(value);
  const today = dateFromISO(todayISO());
  const days = Math.round((target - today) / 86400000);
  if (days === 0) return "Today";
  if (days === 1) return "Tomorrow";
  if (days === -1) return "Yesterday";
  if (days > 1 && days < 7) return `In ${days} days`;
  if (days < -1 && days > -7) return `${Math.abs(days)} days ago`;
  return shortDate(value);
}

// 後端沒有"過期日期"，所以這裡用建立時間 created_at 生成 "Added ..." 文案。
export function addedLabel(value) {
  if (!value) return "Recently added";
  const added = new Date(value);
  const days = Math.floor((Date.now() - added.getTime()) / 86400000);
  if (days <= 0) return "Added today";
  if (days === 1) return "Added yesterday";
  if (days < 30) return `Added ${days} days ago`;
  return `Added ${shortDate(isoDate(added))}`;
}

// 歷史記錄時間：固定 en-GB 24 小時制，例如 "23 Oct 2026, 20:51"。
// 固定 locale 是為了不受手機語言影響，也避免出現中文日期。
export function dateTimeLabel(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("en-GB", {
    day: "numeric", month: "short", year: "numeric",
    hour: "2-digit", minute: "2-digit", hour12: false
  });
}

export function mealLabel(type) {
  return type === "SNACK" ? "Snack" : type.charAt(0) + type.slice(1).toLowerCase();
}

export function mealEmoji(type) {
  return { BREAKFAST: "🌅", LUNCH: "☀️", DINNER: "🌙", SNACK: "🍎" }[type] || "🍽️";
}

// 數量格式化：最多保留 2 位小數，並加上千分位，例如 1,250.5 g。
export function qtyLabel(quantity, unit) {
  const value = Number(quantity);
  const formatted = Number.isFinite(value)
    ? value.toLocaleString("en-GB", { maximumFractionDigits: 2 })
    : String(quantity);
  return `${formatted} ${unit || ""}`.trim();
}

// 取姓名前兩個單詞的首字母做頭像文字，例如 "Venus Lau" → "VL"。
export function initials(name) {
  return String(name || "?")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map(part => part.charAt(0).toUpperCase())
    .join("");
}

export function plural(count, singular, pluralWord = `${singular}s`) {
  return `${count} ${Number(count) === 1 ? singular : pluralWord}`;
}

// 安全轉義：所有來自後端/使用者輸入的文字在拼進 innerHTML 前都要經過它，
// 防止 <script> 或引號破壞 HTML 結構（XSS）。
export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[character]));
}
