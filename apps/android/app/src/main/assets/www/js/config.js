// 全域靜態配置：單位、存放位置、分類、餐次。
// 這些陣列同時被表單下拉框和篩選按鈕使用，改這裡就能統一改選項。

export const UNITS = ["g", "kg", "ml", "l", "piece", "bag", "cup"];

export const LOCATIONS = ["Refrigerator", "Freezer", "Pantry", "Counter"];

export const CATEGORIES = ["All", "Vegetables", "Meat", "Eggs", "Dairy", "Drinks", "Grains", "Seafood", "Snacks"];

export const MEAL_TYPES = ["BREAKFAST", "LUNCH", "DINNER", "SNACK"];

// 10.0.2.2 是 Android 模擬器訪問"宿主機 localhost"的固定別名。
// 真機測試時，要改成電腦在同一個 Wi-Fi 下的區域網 IP，例如 http://192.168.1.20:8000。
export const API_BASE_URL = "http://10.0.2.2:8000";
