// 極簡 DOM 查詢封裝，避免每個檔案都寫 document.querySelector。
export const $ = (sel, root = document) => root.querySelector(sel);

// 三個固定容器：頁面內容區、底部導航、全域提示。
export const screenEl = $("#screen");

export const tabbarEl = $("#tabbar");

export const toastEl = $("#toast");
