(() => {
  const STORAGE_KEY = "foodplan.v1";
  const UNITS = ["g", "kg", "ml", "l", "piece", "bag", "cup"];
  const LOCATIONS = ["Refrigerator", "Freezer", "Pantry", "Counter"];
  const CATEGORIES = ["All", "Vegetables", "Meat", "Dairy", "Drinks", "Grains", "Seafood", "Snacks"];
  const MEAL_TYPES = ["BREAKFAST", "LUNCH", "DINNER", "SNACK"];

  const NUTRITION = {
    Spinach: { kcal: 23, protein: 2.9, carbs: 3.6, fat: 0.4, tip: "Keep refrigerated. Use within 3 days after opening." },
    "Brown eggs": { kcal: 155, protein: 13, carbs: 1.1, fat: 11, tip: "Store in the fridge. Use by the date on the carton." },
    Milk: { kcal: 42, protein: 3.4, carbs: 5, fat: 1, tip: "Keep refrigerated. Use within 3 days after opening." },
    Tofu: { kcal: 76, protein: 8, carbs: 1.9, fat: 4.8, tip: "Cover with water in the fridge. Freeze to keep longer." },
    Pork: { kcal: 242, protein: 27, carbs: 0, fat: 14, tip: "Keep chilled and cook within 1–2 days, or freeze." },
    Avocado: { kcal: 160, protein: 2, carbs: 9, fat: 15, tip: "Ripen at room temperature, then refrigerate." },
    Salmon: { kcal: 208, protein: 20, carbs: 0, fat: 13, tip: "Use within 1–2 days or freeze immediately." },
    "Rice cakes": { kcal: 387, protein: 8, carbs: 82, fat: 3, tip: "Store in a cool, dry pantry." },
    "Greek yogurt": { kcal: 97, protein: 9, carbs: 4, fat: 5, tip: "Keep refrigerated. Use soon after opening." },
    "Olive oil": { kcal: 884, protein: 0, carbs: 0, fat: 100, tip: "Store in a cool cupboard away from light." },
    "Cherry tomatoes": { kcal: 18, protein: 0.9, carbs: 3.9, fat: 0.2, tip: "Keep at room temperature until ripe." },
    Chicken: { kcal: 239, protein: 27, carbs: 0, fat: 14, tip: "Refrigerate and cook within 2 days, or freeze." },
    Egg: { kcal: 155, protein: 13, carbs: 1.1, fat: 11, tip: "Store on a fridge shelf, not the door." },
    Rice: { kcal: 130, protein: 2.7, carbs: 28, fat: 0.3, tip: "Keep dry in the pantry." },
    Carrot: { kcal: 41, protein: 0.9, carbs: 10, fat: 0.2, tip: "Store in the crisper drawer." },
    Cheese: { kcal: 402, protein: 25, carbs: 1.3, fat: 33, tip: "Wrap tightly and refrigerate." },
    Oatmeal: { kcal: 68, protein: 2.4, carbs: 12, fat: 1.4, tip: "Keep dry. Cooked leftovers last 3 days in the fridge." }
  };

  const EMOJI = {
    Spinach: "🥬", "Brown eggs": "🥚", Egg: "🥚", Milk: "🥛", Tofu: "🧈", Pork: "🥩",
    Avocado: "🥑", Salmon: "🐟", Fish: "🐟", "Rice cakes": "🍘", "Greek yogurt": "🥣",
    "Olive oil": "🫒", "Cherry tomatoes": "🍅", Chicken: "🍗", Rice: "🍚", Carrot: "🥕",
    Cheese: "🧀", Oatmeal: "🥣", default: "🥗"
  };

  const TINT = {
    Spinach: "#dcecdc", "Brown eggs": "#f3e7d4", Milk: "#e7eef6", Tofu: "#efe8d8",
    Pork: "#efe0d4", Avocado: "#dceee0", Salmon: "#f3ddd4", "Rice cakes": "#efe6d6",
    "Greek yogurt": "#e8f0ea", "Olive oil": "#e7ecd4", "Cherry tomatoes": "#f3ddd8",
    Cheese: "#f6e7c8", Oatmeal: "#efe4d0", Chicken: "#f0ddd3", default: "#e7f3ea"
  };

  const PHOTOS = {
    Spinach: "https://images.unsplash.com/photo-1576045057995-568fce2e10d8?auto=format&fit=crop&w=800&q=60",
    "Brown eggs": "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=800&q=60",
    Egg: "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=800&q=60",
    Milk: "https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=800&q=60",
    Tofu: "https://images.unsplash.com/photo-1609501676725-7186f3a47f1c?auto=format&fit=crop&w=800&q=60",
    Pork: "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=60",
    Avocado: "https://images.unsplash.com/photo-1523049673857-eb18f1d7b578?auto=format&fit=crop&w=800&q=60",
    Salmon: "https://images.unsplash.com/photo-1467003909585-2f8a72700288?auto=format&fit=crop&w=800&q=60",
    "Rice cakes": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=60",
    "Greek yogurt": "https://images.unsplash.com/photo-1488477183347-91227d6d877c?auto=format&fit=crop&w=800&q=60",
    "Olive oil": "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=800&q=60",
    "Cherry tomatoes": "https://images.unsplash.com/photo-1546094096-0df4bcaaa337?auto=format&fit=crop&w=800&q=60",
    Cheese: "https://images.unsplash.com/photo-1452195100486-9cc805987862?auto=format&fit=crop&w=800&q=60",
    Oatmeal: "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?auto=format&fit=crop&w=800&q=60",
    Chicken: "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=800&q=60"
  };

  const ICONS = {
    plan: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 10.5L12 4l8 6.5V20a1 1 0 01-1 1h-5v-6H10v6H5a1 1 0 01-1-1v-9.5z"/></svg>',
    recipes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 4h9a3 3 0 013 3v13H8a2 2 0 01-2-2V4z"/><path d="M6 4a2 2 0 00-2 2v12"/><path d="M10 8h6M10 12h6"/></svg>',
    meals: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="6" y="3.5" width="12" height="17" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
    shopping: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 8h12l-1 11H7L6 8z"/><path d="M9 8V7a3 3 0 016 0v1"/></svg>',
    profile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="8" r="3.2"/><path d="M5 19c1.2-3.2 3.8-5 7-5s5.8 1.8 7 5"/></svg>',
    bell: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 9a6 6 0 1112 0c0 7 3 7 3 9H3c0-2 3-2 3-9"/><path d="M10 20a2 2 0 004 0"/></svg>',
    plus: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 5v14M5 12h14"/></svg>',
    back: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 6l-6 6 6 6"/></svg>',
    close: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    search: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3-3"/></svg>',
    leaf: '<svg class="leaf" viewBox="0 0 48 48" fill="none"><path d="M10 28c8-16 28-20 30-20-2 14-8 28-24 30-8 1-12-4-6-10z" fill="rgba(255,255,255,.9)"/><path d="M16 30c6-4 12-12 18-18" stroke="#2f6f45" stroke-width="2"/></svg>',
    fridge: `<svg viewBox="0 0 220 180" fill="none">
      <rect x="62" y="18" width="96" height="132" rx="16" fill="#dfe8df" stroke="#9eb39f" stroke-width="3"/>
      <rect x="70" y="26" width="80" height="52" rx="8" fill="#f7faf7"/>
      <rect x="70" y="86" width="80" height="54" rx="8" fill="#f7faf7"/>
      <rect x="78" y="38" width="8" height="22" rx="4" fill="#8aa58c"/>
      <rect x="78" y="100" width="8" height="22" rx="4" fill="#8aa58c"/>
      <circle cx="148" cy="148" r="16" fill="#3d8c55"/>
      <path d="M148 136c8 8 14 16 12 26" stroke="#245c36" stroke-width="2"/>
      <rect x="52" y="142" width="28" height="10" rx="3" fill="#d7c39a"/>
    </svg>`
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const screenEl = $("#screen");
  const tabbarEl = $("#tabbar");
  const toastEl = $("#toast");

  const uid = () => (crypto.randomUUID ? crypto.randomUUID() : `id-${Date.now()}-${Math.random().toString(16).slice(2)}`);
  const todayISO = () => toISODate(new Date());
  const toISODate = (d) => {
    const x = new Date(d);
    return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, "0")}-${String(x.getDate()).padStart(2, "0")}`;
  };
  const addDays = (n, from = new Date()) => {
    const d = new Date(from);
    d.setDate(d.getDate() + n);
    return d;
  };
  const startOfDay = (d) => {
    const x = new Date(d);
    x.setHours(0, 0, 0, 0);
    return x;
  };
  const dayDiff = (iso) => Math.round((startOfDay(iso) - startOfDay(new Date())) / 86400000);
  const fmtDay = (iso) => new Date(iso + "T00:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric" });
  const titleCase = (s) => s.charAt(0) + s.slice(1).toLowerCase();
  const mealLabel = (t) => t === "SNACK" ? "Snack" : titleCase(t);
  const emoji = (name) => EMOJI[name] || EMOJI.default;
  const tint = (name) => TINT[name] || TINT.default;
  const photoStyle = (name) => `background:${tint(name)};position:relative;`;
  const photoImg = (name) => {
    const url = PHOTOS[name];
    return url ? `<img alt="" src="${url}" onerror="this.remove()">` : "";
  };
  const nutritionOf = (name) => NUTRITION[name] || { kcal: 50, protein: 2, carbs: 6, fat: 1, tip: "Store according to the packet, and use before it spoils." };
  const remaining = (s) => Math.max(0, Number(s.current_quantity) - Number(s.allocated_quantity || 0));
  const qtyLabel = (n, unit) => {
    const v = Number(n);
    const shown = Number.isInteger(v) ? String(v) : v.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
    return `${shown} ${unit}`;
  };
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function defaultState() {
    const householdId = uid();
    const userId = uid();
    const items = [
      ["Brown eggs", "Dairy", "piece"],
      ["Milk", "Dairy", "ml"],
      ["Tofu", "Vegetables", "g"],
      ["Pork", "Meat", "g"],
      ["Spinach", "Vegetables", "bag"],
      ["Avocado", "Vegetables", "piece"],
      ["Salmon", "Seafood", "g"],
      ["Rice cakes", "Grains", "piece"],
      ["Greek yogurt", "Dairy", "g"],
      ["Olive oil", "Pantry", "ml"],
      ["Cherry tomatoes", "Vegetables", "g"],
      ["Cheese", "Dairy", "g"],
      ["Oatmeal", "Grains", "g"],
      ["Chicken", "Meat", "g"],
      ["Egg", "Dairy", "piece"],
      ["Rice", "Grains", "g"],
      ["Carrot", "Vegetables", "g"]
    ].map(([name, category, default_unit]) => ({
      fooditem_id: uid(), household_id: householdId, name, category, default_unit
    }));

    const byName = Object.fromEntries(items.map((i) => [i.name, i]));
    const stock = [
      ["Brown eggs", 8, "piece", "Refrigerator", 0, false],
      ["Milk", 900, "ml", "Refrigerator", 0, true],
      ["Tofu", 300, "g", "Refrigerator", 0, false],
      ["Pork", 450, "g", "Refrigerator", 1, false],
      ["Spinach", 1, "bag", "Refrigerator", 0, false],
      ["Avocado", 2, "piece", "Counter", 2, false],
      ["Salmon", 250, "g", "Refrigerator", 1, false],
      ["Rice cakes", 6, "piece", "Pantry", 10, false],
      ["Greek yogurt", 400, "g", "Refrigerator", 3, false],
      ["Olive oil", 500, "ml", "Pantry", 60, false],
      ["Cherry tomatoes", 250, "g", "Counter", 2, false],
      ["Cheese", 180, "g", "Refrigerator", 4, false]
    ].map(([name, qty, unit, loc, days, opened]) => ({
      storage_id: uid(),
      household_id: householdId,
      fooditem_id: byName[name].fooditem_id,
      current_quantity: qty,
      allocated_quantity: 0,
      unit,
      is_opened: opened,
      food_state: "RAW",
      is_leftover: false,
      storage_location: loc,
      status: "AVAILABLE",
      expiry_date: toISODate(addDays(days)),
      created_at: new Date().toISOString()
    }));

    const recipes = [
      ["Oatmeal with fruit", "Simmer oats in milk. Top with fruit and a spoon of yogurt.", 2],
      ["Simple noodles with soy sauce and chilli oil", "Boil noodles. Toss with soy sauce, chilli oil and leftover pork or tofu.", 2],
      ["Tomato pasta", "Cook pasta. Warm cherry tomatoes and olive oil. Combine and serve.", 3],
      ["Salmon salad", "Flake cooked salmon over greens, avocado and a squeeze of lemon.", 2],
      ["Chicken soup", "Simmer chicken with carrot, rice and leftover vegetables.", 4]
    ].map(([name, instructions, servings]) => ({
      recipe_id: uid(), household_id: householdId, name, instructions, servings, source_type: "household"
    }));
    const recipeBy = Object.fromEntries(recipes.map((r) => [r.name, r]));

    const meals = [
      [0, "BREAKFAST", "Oatmeal with fruit"],
      [0, "LUNCH", "Tomato pasta"],
      [0, "DINNER", "Simple noodles with soy sauce and chilli oil"],
      [1, "LUNCH", "Salmon salad"],
      [1, "DINNER", "Chicken soup"]
    ].map(([offset, meal_type, description]) => ({
      meal_id: uid(),
      household_id: householdId,
      recipe_id: recipeBy[description]?.recipe_id || null,
      meal_date: toISODate(addDays(offset)),
      meal_type,
      description,
      remarks: null,
      status: "PLANNED"
    }));

    return {
      user: { user_id: userId, display_name: "Alex", email: "alex@foodplan.local" },
      household: { household_id: householdId, display_name: "One family, one shared plan" },
      members: [
        { user_id: userId, display_name: "Alex" },
        { user_id: uid(), display_name: "Sam" }
      ],
      items,
      storage: stock,
      recipes,
      meals,
      allocations: [],
      history: [],
      shopping: [],
      activities: [
        { id: uid(), name: "Alex", text: "Alex added spinach", when: "Just now", tag: "Connected" },
        { id: uid(), name: "Sam", text: "Sam updated dinner plan", when: "This morning", tag: "Reviewed" }
      ],
      planChanges: [],
      pantryChecked: false,
      settings: { apiBase: "http://127.0.0.1:8000", mode: "demo", token: "", householdId: "" }
    };
  }

  let state = loadState();
  let route = { name: "plan", params: {} };
  let ui = {
    mealFilter: "Breakfast",
    pantryFilter: "All",
    search: "",
    addTab: "name",
    selectedMealType: "LUNCH",
    loading: false,
    snackOpen: false
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaultState();
      const parsed = JSON.parse(raw);
      const base = defaultState();
      return {
        ...base,
        ...parsed,
        settings: { ...base.settings, ...(parsed.settings || {}) },
        storage: Array.isArray(parsed.storage) ? parsed.storage : base.storage,
        items: Array.isArray(parsed.items) ? parsed.items : base.items
      };
    } catch {
      return defaultState();
    }
  }
  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }
  function resetDemo() {
    localStorage.removeItem(STORAGE_KEY);
    state = defaultState();
    save();
    toast("Demo data reset");
    go("plan", {}, false);
  }

  function itemById(id) { return state.items.find((i) => i.fooditem_id === id); }
  function storageById(id) { return state.storage.find((s) => s.storage_id === id); }
  function nameOf(storage) { return itemById(storage.fooditem_id)?.name || "Food"; }
  function availableStorage() { return state.storage.filter((s) => s.status === "AVAILABLE" && remaining(s) > 0); }

  function recordHistory(storage, event_type, change_type, change_value) {
    state.history.unshift({
      history_id: uid(),
      household_id: state.household.household_id,
      storage_id: storage.storage_id,
      event_type,
      change_type,
      change_value,
      user_id: state.user.user_id,
      occurred_at: new Date().toISOString()
    });
  }
  function recordActivity(text) {
    state.activities.unshift({
      id: uid(),
      name: state.user.display_name,
      text,
      when: "Just now",
      tag: "Connected"
    });
  }

  function findOrCreateItem(name, category, unit) {
    const existing = state.items.find((i) => i.name.toLowerCase() === name.toLowerCase());
    if (existing) {
      if (category) existing.category = category;
      if (unit) existing.default_unit = unit;
      return existing;
    }
    const item = {
      fooditem_id: uid(),
      household_id: state.household.household_id,
      name: name.trim(),
      category: category || "Other",
      default_unit: unit
    };
    state.items.push(item);
    return item;
  }

  function createStorage(data) {
    const item = findOrCreateItem(data.name, data.category, data.unit);
    const row = {
      storage_id: uid(),
      household_id: state.household.household_id,
      fooditem_id: item.fooditem_id,
      current_quantity: Number(data.quantity),
      allocated_quantity: 0,
      unit: data.unit,
      is_opened: Boolean(data.is_opened),
      food_state: data.food_state || "RAW",
      is_leftover: Boolean(data.is_leftover),
      storage_location: data.location,
      status: "AVAILABLE",
      expiry_date: data.expiry,
      created_at: new Date().toISOString()
    };
    state.storage.unshift(row);
    recordHistory(row, "CREATED", "quantity", String(row.current_quantity));
    recordActivity(`${state.user.display_name} added ${item.name}`);
    save();
    return row;
  }

  function updateQty(storage, next) {
    const value = Math.max(0, Number(next));
    storage.current_quantity = value;
    if (storage.allocated_quantity > value) storage.allocated_quantity = value;
    if (value === 0) storage.status = "CONSUMED";
    else if (storage.status !== "AVAILABLE") storage.status = "AVAILABLE";
    recordHistory(storage, "UPDATED", "quantity", String(value));
    save();
  }

  function consume(storage, quantity, event_type = "CONSUMED") {
    const qty = Math.min(Number(quantity), remaining(storage));
    if (qty <= 0) return false;
    storage.current_quantity = Number(storage.current_quantity) - qty;
    if (storage.allocated_quantity > storage.current_quantity) {
      storage.allocated_quantity = storage.current_quantity;
    }
    if (storage.current_quantity <= 0) {
      storage.current_quantity = 0;
      storage.status = event_type === "DISCARDED" ? "DISCARDED" : "CONSUMED";
    }
    recordHistory(storage, event_type, "quantity", String(-qty));
    save();
    return true;
  }

  function freeze(storage) {
    storage.storage_location = "Freezer";
    const extra = storage.expiry_date ? 14 : 0;
    if (storage.expiry_date) storage.expiry_date = toISODate(addDays(extra, storage.expiry_date));
    recordHistory(storage, "UPDATED", "storage_location", "Freezer");
    recordActivity(`${state.user.display_name} froze ${nameOf(storage)}`);
    save();
  }

  function mealFor(dateISO, type) {
    return state.meals.find((m) => m.meal_date === dateISO && m.meal_type === type && m.status !== "CANCELLED");
  }

  function ensureMeal(dateISO, type, description) {
    let meal = mealFor(dateISO, type);
    if (meal) {
      if (description && meal.description !== description) {
        state.planChanges.unshift({
          id: uid(),
          title: `Changed from ${mealLabel(meal.meal_type).toLowerCase()}`,
          detail: `${meal.description} → ${description}`,
          when: new Date().toISOString()
        });
        meal.description = description;
      }
      return meal;
    }
    meal = {
      meal_id: uid(),
      household_id: state.household.household_id,
      recipe_id: null,
      meal_date: dateISO,
      meal_type: type,
      description: description || mealLabel(type),
      remarks: null,
      status: "PLANNED"
    };
    state.meals.push(meal);
    state.planChanges.unshift({
      id: uid(),
      title: `Added ${mealLabel(type).toLowerCase()}`,
      detail: meal.description,
      when: new Date().toISOString()
    });
    return meal;
  }

  function allocate(storage, meal, quantity) {
    const qty = Math.min(Number(quantity), remaining(storage));
    if (qty <= 0) return false;
    storage.allocated_quantity = Number(storage.allocated_quantity) + qty;
    state.allocations.push({
      allocation_id: uid(),
      household_id: state.household.household_id,
      storage_id: storage.storage_id,
      meal_id: meal.meal_id,
      allocated_quantity: qty,
      status: "ACTIVE",
      created_at: new Date().toISOString()
    });
    state.planChanges.unshift({
      id: uid(),
      title: `Assigned ${nameOf(storage)} to ${mealLabel(meal.meal_type).toLowerCase()}`,
      detail: `${qtyLabel(qty, storage.unit)} reserved for ${meal.description}`,
      photo: emoji(nameOf(storage)),
      when: new Date().toISOString()
    });
    recordActivity(`${state.user.display_name} planned ${nameOf(storage)} for ${mealLabel(meal.meal_type).toLowerCase()}`);
    save();
    return true;
  }

  function addToShopping(name, reason) {
    const exists = state.shopping.find((s) => s.name.toLowerCase() === name.toLowerCase() && !s.bought);
    if (exists) return exists;
    const row = { id: uid(), name, reason: reason || "Needed soon", bought: false };
    state.shopping.unshift(row);
    save();
    return row;
  }

  function stats() {
    const avail = availableStorage();
    const today = avail.filter((s) => dayDiff(s.expiry_date) <= 0).length;
    const leftover = avail.filter((s) => s.is_leftover || s.is_opened).length;
    const discarded = state.storage.filter((s) => s.status === "DISCARDED").length;
    const consumed = state.history.filter((h) => h.event_type === "CONSUMED").length;
    const score = Math.max(1, Math.min(10, 10 - discarded + Math.min(2, consumed)));
    const savedKg = avail.reduce((sum, s) => {
      if (s.unit === "g") return sum + remaining(s) / 1000;
      if (s.unit === "kg") return sum + remaining(s);
      return sum + 0.12;
    }, 0);
    return {
      today,
      leftover,
      score: `${score}/10`,
      planned: state.meals.filter((m) => m.status === "PLANNED").length,
      savedKg
    };
  }

  function toast(msg) {
    toastEl.hidden = false;
    toastEl.textContent = msg;
    clearTimeout(toastEl._t);
    toastEl._t = setTimeout(() => { toastEl.hidden = true; }, 1800);
  }

  function go(name, params = {}, push = true) {
    route = { name, params };
    if (push) {
      const hash = `#/${name}${params.id ? "/" + params.id : ""}${params.date ? "?date=" + params.date : ""}`;
      history.pushState({ ...route }, "", hash);
    }
    render();
    screenEl.scrollTop = 0;
  }

  function header(title, right = "") {
    return `<div class="row between mb16">
      <h1>${title}</h1>
      <div class="row gap8">${right}</div>
    </div>`;
  }

  function topbar(title, right = "") {
    return `<div class="topbar">
      <button class="icon-btn" data-act="back">${ICONS.back}</button>
      <h2>${title}</h2>
      ${right || `<span></span>`}
    </div>`;
  }

  function tabbar(active) {
    const tabs = [
      ["plan", "Plan", ICONS.plan],
      ["recipes", "Recipes", ICONS.recipes],
      ["meals", "Meals", ICONS.meals],
      ["family", "Profile", ICONS.profile]
    ];
    tabbarEl.hidden = false;
    tabbarEl.innerHTML = tabs.map(([id, label, icon]) =>
      `<button class="tab ${id === active ? "active" : ""}" data-go="${id}">${icon}<span>${label}</span></button>`
    ).join("");
  }

  function freshnessTag(s) {
    const d = dayDiff(s.expiry_date);
    if (d < 0) return { label: "Expired", cls: "warn" };
    if (d === 0) return { label: "Use today", cls: "warn" };
    if (d === 1) return { label: "Tomorrow", cls: "soon" };
    if (d <= 3) return { label: "Fresh", cls: "ok" };
    return { label: itemById(s.fooditem_id)?.category || "Stocked", cls: "ok" };
  }

  function animateScreen() {
    screenEl.classList.remove("fade-in");
    void screenEl.offsetWidth;
    screenEl.classList.add("fade-in");
  }

  function foodThumb(name) {
    return `<div class="thumb" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>`;
  }

  function renderPlan() {
    tabbar("plan");
    const avail = availableStorage();
    if (ui.loading) return renderPantryLoading();
    if (avail.length === 0) return renderEmptyPantry();

    const s = stats();
    const useToday = avail.filter((x) => dayDiff(x.expiry_date) <= 0);
    const useTomorrow = avail.filter((x) => dayDiff(x.expiry_date) === 1);
    const recipe = state.recipes.find((r) => r.name.includes("noodles")) || state.recipes[0];

    screenEl.innerHTML = `
      ${header("FoodPlan", `<button class="icon-btn" data-go="alerts" aria-label="Reminders">${ICONS.bell}</button>`)}
      <section class="banner">
        ${ICONS.leaf}
        <h3>Let's transform how we eat and fight food waste</h3>
        <div class="stats">
          <div><strong>${s.today}</strong><span>use by today</span></div>
          <div><strong>${s.leftover}</strong><span>opened items</span></div>
          <div><strong>${s.score}</strong><span>freshness</span></div>
        </div>
      </section>
      <div class="section-head"><h2>Use by today</h2><button class="link" data-go="pantry">See all</button></div>
      <div class="card">${useToday.length ? useToday.map(foodRow).join("") : `<p class="muted">Nothing expires today. Nice work.</p>`}</div>
      <div class="section-head"><h2>Use by tomorrow</h2><button class="link" data-go="meals">Plan meals</button></div>
      ${useTomorrow.map(tomorrowCard).join("") || `<div class="card"><p class="muted">No items due tomorrow.</p></div>`}
      <div class="section-head"><h2>Recipe of the day</h2></div>
      <button class="hero-card recipe-day" data-go="recipe" data-id="${recipe.recipe_id}">
        <div class="body">
          <div class="tiny">Suggested with pantry items</div>
          <div class="food-name">${escapeHtml(recipe.name)}</div>
          <div class="food-meta">${escapeHtml(recipe.instructions)}</div>
        </div>
      </button>
    `;
  }

  function foodRow(s) {
    const name = nameOf(s);
    const canFreeze = s.storage_location !== "Freezer" && (itemById(s.fooditem_id)?.category === "Meat" || name === "Tofu");
    return `<div class="food-row">
      ${foodThumb(name)}
      <div>
        <div class="food-name">${escapeHtml(name)}</div>
        <div class="food-meta">${qtyLabel(remaining(s), s.unit)} · ${escapeHtml(s.storage_location || "Kitchen")}</div>
      </div>
      <div class="actions">
        <button class="pill ghost" data-go="food" data-id="${s.storage_id}">Details</button>
        ${canFreeze
          ? `<button class="pill ghost" data-act="freeze" data-id="${s.storage_id}">Freeze</button>`
          : `<button class="pill ghost" data-act="use" data-id="${s.storage_id}">Use</button>`}
      </div>
    </div>`;
  }

  function tomorrowCard(s) {
    const name = nameOf(s);
    const recipe = state.recipes.find((r) => r.name.includes("noodles")) || state.recipes[0];
    return `<div class="hero-card mb16">
      <div class="hero-photo" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>
      <div class="body">
        <div class="row between">
          <div>
            <div class="food-name">${escapeHtml(name)}</div>
            <div class="food-meta">${qtyLabel(remaining(s), s.unit)} · use by ${fmtDay(s.expiry_date)}</div>
          </div>
          <button class="pill ghost" data-go="food" data-id="${s.storage_id}">Details</button>
        </div>
        <div class="mt12 tiny">Recipe of the day</div>
        <button class="food-name" style="font-size:14px;text-align:left" data-go="recipe" data-id="${recipe.recipe_id}">${escapeHtml(recipe.name)}</button>
      </div>
    </div>`;
  }

  function recommendedForMeal(filter) {
    const map = {
      Breakfast: ["Oatmeal", "Brown eggs", "Milk", "Greek yogurt", "Avocado"],
      Lunch: ["Avocado", "Salmon", "Cherry tomatoes", "Rice cakes", "Olive oil"],
      Dinner: ["Salmon", "Pork", "Chicken", "Tofu", "Rice"],
      Snacks: ["Rice cakes", "Greek yogurt", "Cherry tomatoes", "Cheese"]
    };
    const names = map[filter] || map.Lunch;
    const avail = availableStorage();
    const picked = names.map((n) => avail.find((s) => nameOf(s) === n)).filter(Boolean);
    const extra = avail.filter((s) => !picked.includes(s));
    return [...picked, ...extra].slice(0, 6);
  }

  function renderRecipes() {
    tabbar("recipes");
    const tiles = recommendedForMeal(ui.mealFilter);
    screenEl.innerHTML = `
      ${header("Home", `<button class="icon-btn green" data-go="add-food">${ICONS.plus}</button>`)}
      <p class="hello">Hi, ${escapeHtml(state.user.display_name)}!</p>
      <button class="search mb16" data-go="meals">
        ${ICONS.search}
        <span>Let's make a meal plan</span>
      </button>
      <div class="chips mb16">
        ${["Breakfast", "Lunch", "Dinner", "Snacks"].map((x) =>
          `<button class="chip ${ui.mealFilter === x ? "active" : ""}" data-act="meal-filter" data-value="${x}">${x}</button>`
        ).join("")}
      </div>
      <h2 class="mb16">Recommended for you</h2>
      <div class="grid-2">
        ${tiles.map((s) => {
          const name = nameOf(s);
          const tag = freshnessTag(s);
          return `<button class="food-tile" data-go="food" data-id="${s.storage_id}">
            <div class="thumb" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>
            <div class="food-name">${escapeHtml(name)}</div>
            <div class="tag ${tag.cls}">${escapeHtml(tag.label)}</div>
          </button>`;
        }).join("") || `<p class="muted">Add food to see recommendations.</p>`}
      </div>
    `;
  }

  function renderShopping() {
    tabbar("plan");
    const soon = availableStorage().filter((s) => dayDiff(s.expiry_date) <= 2);
    screenEl.innerHTML = `
      ${topbar("Shopping & pantry check", `<button class="icon-btn green" data-go="add-food">${ICONS.plus}</button>`)}
      <section class="banner mb16">
        <h3>Check what you have before you shop</h3>
        <p class="banner-note">Use what's already open and avoid duplicates.</p>
      </section>
      <div class="section-head"><h2>Items to use soon</h2></div>
      <div class="card mb16">
        ${soon.map((s) => `<button class="food-row" data-go="food" data-id="${s.storage_id}" style="width:100%;text-align:left">
          ${foodThumb(nameOf(s))}
          <div>
            <div class="food-name">${escapeHtml(nameOf(s))}</div>
            <div class="food-meta">${qtyLabel(remaining(s), s.unit)} · ${dayDiff(s.expiry_date) <= 0 ? "Use today" : "Use soon"}</div>
          </div>
          <span class="pill">${state.shopping.some((x) => x.name === nameOf(s) && !x.bought) ? "Listed" : "Soon"}</span>
        </button>`).join("") || `<p class="muted">Your pantry looks healthy.</p>`}
      </div>
      <h2 class="mb8">Shopping list</h2>
      <div class="card mb16">
        ${state.shopping.length ? state.shopping.map((row) => `<div class="food-row">
          ${foodThumb(row.name)}
          <div>
            <div class="food-name" style="${row.bought ? "text-decoration:line-through;opacity:.55" : ""}">${escapeHtml(row.name)}</div>
            <div class="food-meta">${escapeHtml(row.reason)}</div>
          </div>
          <button class="pill" data-act="shop-toggle" data-id="${row.id}">${row.bought ? "Bought" : "To buy"}</button>
        </div>`).join("") : `<p class="muted">List is empty. Add items from food details.</p>`}
      </div>
      <button class="btn btn-primary" data-act="pantry-check">${state.pantryChecked ? "Pantry checked" : "Start pantry check"}</button>
    `;
  }

  function renderFamily() {
    tabbar("family");
    const s = stats();
    const bars = [1, 2, 3, 4, 5].map((i) => `<i class="${i <= Math.min(5, Math.max(1, Math.ceil(s.planned / 2))) ? "on" : ""}"></i>`).join("");
    screenEl.innerHTML = `
      ${header("Family sharing & progress")}
      <section class="banner compact">
        <h3>One family, one shared plan</h3>
        <div class="stats">
          <div><strong>${s.savedKg.toFixed(1)}</strong><span>kg saved this week</span></div>
          <div><strong>${s.planned}</strong><span>meals planned</span></div>
        </div>
        <div class="progress-row">${bars}</div>
      </section>
      <div class="section-head"><h2>Household stats</h2></div>
      <div class="chips">
        ${[...new Set(availableStorage().map((x) => itemById(x.fooditem_id)?.category).filter(Boolean))].slice(0, 4)
          .map((c) => `<span class="chip active">${escapeHtml(c)}</span>`).join("")}
      </div>
      <button class="btn btn-soft mt16 mb16" data-go="shopping">Shopping & pantry check</button>
      <div class="section-head"><h2>Item activity</h2></div>
      <div class="card mb16">
        ${state.activities.slice(0, 4).map((a) => `<div class="activity">
          <div class="avatar">${escapeHtml(a.name[0])}</div>
          <div>
            <div class="food-name" style="font-size:14px">${escapeHtml(a.text)}</div>
            <div class="tiny">${escapeHtml(a.when)}</div>
          </div>
          <span class="pill">${escapeHtml(a.tag)}</span>
        </div>`).join("")}
      </div>
      <div class="section-head"><h2>Family activity</h2></div>
      <div class="card">
        ${state.activities.slice(0, 6).map((a) => `<div class="activity">
          <div class="avatar">${escapeHtml(a.name[0])}</div>
          <div>
            <div class="food-name" style="font-size:14px">${escapeHtml(a.text)}</div>
            <div class="tiny">${escapeHtml(a.when)}</div>
          </div>
          <span class="pill">${escapeHtml(a.tag)}</span>
        </div>`).join("")}
      </div>
      <p class="settings-dot">
        Demo mode (local data) · API ready at <code>${escapeHtml(state.settings.apiBase)}</code><br>
        <button class="link" data-act="reset">Reset demo data</button>
      </p>
    `;
  }

  function renderEmptyPantry() {
    tabbar("plan");
    screenEl.innerHTML = `
      ${header("Home freshness", `<button class="icon-btn green" data-go="add-food">${ICONS.plus}</button>`)}
      <div class="search mb16">
        ${ICONS.search}
        <input id="search" placeholder="Search ingredients, recipes or meals" />
      </div>
      <div class="chips mb16">
        ${CATEGORIES.slice(0, 5).map((c) => `<button class="chip ${ui.pantryFilter === c ? "active" : ""}" data-act="pantry-filter" data-value="${c}">${c}</button>`).join("")}
      </div>
      <div class="empty">
        <div class="fridge">${ICONS.fridge}</div>
        <h2>Start with your first pantry item</h2>
        <p class="muted mt8">Track what you have, set expiry dates, and reduce waste.</p>
      </div>
      <button class="btn btn-primary mt16" data-go="add-food">+ Add your first pantry item</button>
      <button class="btn btn-soft mt12" data-go="shopping">Import shopping list</button>
    `;
  }

  function renderPantryLoading() {
    tabbar("plan");
    screenEl.innerHTML = `
      ${header("Home freshness", `<button class="icon-btn green" data-go="add-food">${ICONS.plus}</button>`)}
      <div class="search mb16">${ICONS.search}<span>Search ingredients, recipes or meals</span></div>
      <p class="muted mb16">Your pantry is loading. Please wait a moment.</p>
      <div class="grid-2">
        ${Array.from({ length: 6 }, () => `<div class="skeleton" style="height:140px"></div>`).join("")}
      </div>
    `;
  }

  function bindSearch(rerender) {
    const input = $("#search");
    if (!input) return;
    input.addEventListener("input", (e) => {
      ui.search = e.target.value;
      rerender();
      const again = $("#search");
      if (again) {
        again.focus();
        again.setSelectionRange(ui.search.length, ui.search.length);
      }
    });
  }

  function renderPantry() {
    tabbar("plan");
    const q = ui.search.trim().toLowerCase();
    let rows = availableStorage();
    if (ui.pantryFilter !== "All") {
      rows = rows.filter((s) => (itemById(s.fooditem_id)?.category || "") === ui.pantryFilter);
    }
    if (q) rows = rows.filter((s) => nameOf(s).toLowerCase().includes(q));
    if (!rows.length && !q && ui.pantryFilter === "All" && !availableStorage().length) {
      return renderEmptyPantry();
    }
    screenEl.innerHTML = `
      ${header("Home freshness", `<button class="icon-btn green" data-go="add-food">${ICONS.plus}</button>`)}
      <div class="search mb16">
        ${ICONS.search}
        <input id="search" value="${escapeHtml(ui.search)}" placeholder="Search ingredients, recipes or meals" />
      </div>
      <div class="chips mb16">
        ${CATEGORIES.map((c) => `<button class="chip ${ui.pantryFilter === c ? "active" : ""}" data-act="pantry-filter" data-value="${c}">${c}</button>`).join("")}
      </div>
      <div class="grid-2">
        ${rows.map((s) => {
          const tag = freshnessTag(s);
          return `<button class="food-tile" data-go="food" data-id="${s.storage_id}">
          <div class="thumb" style="${photoStyle(nameOf(s))}">${photoImg(nameOf(s))}${emoji(nameOf(s))}</div>
          <div class="food-name">${escapeHtml(nameOf(s))}</div>
          <div class="tag ${tag.cls}">${qtyLabel(remaining(s), s.unit)} · ${escapeHtml(tag.label)}</div>
        </button>`;
        }).join("") || `<p class="muted">No matching items.</p>`}
      </div>
    `;
    bindSearch(renderPantry);
  }

  function renderFood() {
    tabbar("plan");
    const s = storageById(route.params.id);
    if (!s) { go("plan", {}, false); return; }
    const name = nameOf(s);
    const n = nutritionOf(name);
    const item = itemById(s.fooditem_id);
    const left = remaining(s);
    const tag = freshnessTag(s);
    screenEl.innerHTML = `
      ${topbar(escapeHtml(name), `<button class="icon-btn ghost" data-act="more-food" aria-label="More">···</button>`)}
      <div class="hero-img mb16" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>
      <div class="row between mb8">
        <div class="tiny">${escapeHtml(item?.category || "Food")}${s.is_opened ? " · Opened" : ""} · ${escapeHtml(s.storage_location || "Kitchen")}</div>
        <span class="pill ${tag.cls}">${escapeHtml(tag.label)}</span>
      </div>
      <div class="qty-block">
        <div>
          <div class="amount">${qtyLabel(s.current_quantity, s.unit)}</div>
          ${Number(s.allocated_quantity) > 0 ? `<div class="tiny">${qtyLabel(s.allocated_quantity, s.unit)} reserved · ${qtyLabel(left, s.unit)} free</div>` : ""}
        </div>
        <div class="qty-control">
          <button data-act="qty" data-delta="-1" aria-label="Decrease">−</button>
          <button data-act="qty" data-delta="1" aria-label="Increase">+</button>
        </div>
      </div>
      <h2 class="mb8">Nutrition per 100g</h2>
      <div class="nutrition mb16">
        <div><strong>${n.kcal}</strong><span>kcal</span></div>
        <div><strong>${n.protein}g</strong><span>protein</span></div>
        <div><strong>${n.carbs}g</strong><span>carbs</span></div>
        <div><strong>${n.fat}g</strong><span>fat</span></div>
      </div>
      <div class="tip mb16"><strong>Storage tips</strong><br>${escapeHtml(n.tip)}</div>
      <button class="btn btn-primary mb8" data-act="use" data-id="${s.storage_id}" ${left <= 0 ? "disabled" : ""}>Use in recipe</button>
      <button class="btn btn-soft mb8" data-act="shop-add" data-name="${escapeHtml(name)}">Add to shopping list</button>
      <div class="row gap12">
        <button class="btn btn-outline" data-act="consume" data-id="${s.storage_id}" ${left <= 0 ? "disabled" : ""}>Mark eaten</button>
        <button class="btn btn-outline" data-act="discard" data-id="${s.storage_id}" ${left <= 0 ? "disabled" : ""}>Discard</button>
      </div>
    `;
  }

  function renderAddFood() {
    tabbarEl.hidden = true;
    screenEl.classList.add("no-tabs");
    const draft = route.params.draft || {
      name: "",
      quantity: 1,
      unit: "g",
      category: "Vegetables",
      bought: todayISO(),
      expiry: toISODate(addDays(3)),
      location: "Refrigerator",
      state: "RAW"
    };
    screenEl.innerHTML = `
      ${topbar("Add food", `<button class="icon-btn ghost" data-act="close-add">${ICONS.close}</button>`)}
      <div class="tabs-mini">
        <button type="button" class="${ui.addTab === "name" ? "on" : ""}" data-act="add-tab" data-value="name">Food name</button>
        <button type="button" class="${ui.addTab === "qty" ? "on" : ""}" data-act="add-tab" data-value="qty">Quantity</button>
      </div>
      <form id="add-form">
        <div class="field ${ui.addTab === "name" ? "" : "dim"}">
          <label>Food name</label>
          <input name="name" required maxlength="100" value="${escapeHtml(draft.name)}" placeholder="e.g. Spinach" list="food-names" autocomplete="off" />
          <datalist id="food-names">${state.items.map((i) => `<option value="${escapeHtml(i.name)}">`).join("")}</datalist>
        </div>
        <div class="qty-row ${ui.addTab === "qty" ? "" : ""}">
          <div class="field">
            <label>Quantity</label>
            <input name="quantity" type="number" min="0.01" step="0.01" required value="${draft.quantity}" />
          </div>
          <div class="field">
            <label>Unit</label>
            <select name="unit">${UNITS.map((u) => `<option ${u === draft.unit ? "selected" : ""}>${u}</option>`).join("")}</select>
          </div>
        </div>
        <div class="field">
          <label>Category</label>
          <select name="category">${CATEGORIES.filter((c) => c !== "All").map((c) => `<option ${c === draft.category ? "selected" : ""}>${c}</option>`).join("")}</select>
        </div>
        <div class="qty-row">
          <div class="field">
            <label>Bought on</label>
            <input name="bought" type="date" required value="${draft.bought || todayISO()}" />
          </div>
          <div class="field">
            <label>Expiry date</label>
            <input name="expiry" type="date" required value="${draft.expiry}" />
          </div>
        </div>
        <div class="field">
          <label>Food state</label>
          <div class="chips">
            ${["RAW", "COOKED", "LEFTOVER"].map((st) =>
              `<button type="button" class="chip ${draft.state === st ? "active" : ""}" data-act="food-state" data-value="${st}">${st === "RAW" ? "Fresh" : st === "COOKED" ? "Cooked" : "Leftover"}</button>`
            ).join("")}
          </div>
          <input type="hidden" name="state" value="${draft.state || "RAW"}" />
        </div>
        <div class="field">
          <label>Storage location</label>
          <select name="location">${LOCATIONS.map((l) => `<option ${l === draft.location ? "selected" : ""}>${l}</option>`).join("")}</select>
        </div>
        <p class="error" id="add-error" hidden></p>
        <button class="btn btn-primary" type="submit">Save</button>
      </form>
    `;
    const form = $("#add-form");
    const focusName = ui.addTab === "name" ? form.name : form.quantity;
    if (focusName) setTimeout(() => focusName.focus(), 40);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const name = String(fd.get("name") || "").trim();
      const quantity = Number(fd.get("quantity"));
      const bought = String(fd.get("bought") || todayISO());
      const expiry = String(fd.get("expiry"));
      if (!name) return showAddError("Please enter a food name.");
      if (!(quantity > 0)) return showAddError("Quantity must be greater than 0.");
      if (!expiry) return showAddError("Please choose an expiry date.");
      if (expiry < bought) return showAddError("Expiry date cannot be before the purchase date.");
      const foodState = String(fd.get("state") || "RAW");
      createStorage({
        name,
        quantity,
        unit: fd.get("unit"),
        category: fd.get("category"),
        expiry,
        location: fd.get("location"),
        food_state: foodState,
        is_leftover: foodState === "LEFTOVER",
        is_opened: foodState !== "RAW"
      });
      toast(`${name} added to pantry`);
      go("plan");
    });
  }

  function showAddError(msg) {
    const el = $("#add-error");
    el.hidden = false;
    el.textContent = msg;
  }

  function weekDays() {
    const start = startOfDay(new Date());
    const weekday = start.getDay();
    const mondayOffset = weekday === 0 ? -6 : 1 - weekday;
    start.setDate(start.getDate() + mondayOffset);
    return Array.from({ length: 7 }, (_, i) => toISODate(addDays(i, start)));
  }

  function renderMealPlan() {
    tabbar("meals");
    const selected = route.params.date || todayISO();
    const days = weekDays();
    const meals = state.meals
      .filter((m) => m.meal_date === selected && m.status !== "CANCELLED")
      .sort((a, b) => MEAL_TYPES.indexOf(a.meal_type) - MEAL_TYPES.indexOf(b.meal_type));
    const byType = Object.fromEntries(meals.map((m) => [m.meal_type, m]));
    const weekMeals = state.meals
      .filter((m) => days.includes(m.meal_date) && m.status !== "CANCELLED")
      .sort((a, b) => a.meal_date.localeCompare(b.meal_date) || MEAL_TYPES.indexOf(a.meal_type) - MEAL_TYPES.indexOf(b.meal_type));
    const reserved = state.allocations.filter((a) => a.status === "ACTIVE" && meals.some((m) => m.meal_id === a.meal_id));
    const s = stats();
    screenEl.innerHTML = `
      ${header("Food plan", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`)}
      <div class="calendar mb16">
        ${days.map((d) => {
          const dt = new Date(d + "T00:00:00");
          const has = state.meals.some((m) => m.meal_date === d && m.status !== "CANCELLED");
          return `<button class="day ${d === selected ? "active" : ""} ${has && d !== selected ? "has" : ""}" data-go="meals" data-date="${d}">
            <span>${dt.toLocaleDateString(undefined, { weekday: "narrow" })}</span>
            ${dt.getDate()}
          </button>`;
        }).join("")}
      </div>
      <div class="saving-card mb16">
        <div class="tiny">Your food waste savings</div>
        <div class="row between mt8">
          <strong>${selected === todayISO() ? "Today, " : ""}${fmtDay(selected)}</strong>
          <span class="pill">${s.score}</span>
        </div>
      </div>
      <h2 class="mb8">Meal plan for this week</h2>
      <div class="card mb16">
        ${MEAL_TYPES.map((t) => {
          const m = byType[t];
          return `<button class="meal-slot" data-act="pick-meal" data-type="${t}" data-date="${selected}">
            <div class="meal-item" style="padding:0">
              <span class="dot"></span>
              <div>
                <div class="food-name">${escapeHtml(m ? m.description : `Add ${mealLabel(t).toLowerCase()}`)}</div>
                <div class="tiny">${mealLabel(t)}${m ? "" : " · tap to plan"}</div>
              </div>
            </div>
            <span class="pill ghost">${m ? "Edit" : "Add"}</span>
          </button>`;
        }).join("")}
        ${reserved.length ? `<div class="meal-pills">${reserved.slice(0, 4).map((a) => {
          const st = storageById(a.storage_id);
          return st ? `<span class="pill">${escapeHtml(nameOf(st))} · ${qtyLabel(a.allocated_quantity, st.unit)}</span>` : "";
        }).join("")}</div>` : `<div class="meal-pills">${weekMeals.slice(0, 4).map((m) => `<span class="pill">${escapeHtml(m.description)}</span>`).join("")}</div>`}
      </div>
      <button class="btn btn-soft mb8" data-go="plan-changes">View change history</button>
      <button class="btn btn-outline" data-go="shopping">Shopping & pantry check</button>
    `;
  }

  function renderPlanChanges() {
    tabbar("meals");
    const rows = state.planChanges.concat(state.history.slice(0, 8).map((h) => {
      const s = storageById(h.storage_id);
      return {
        id: h.history_id,
        title: `${h.event_type[0] + h.event_type.slice(1).toLowerCase()} ${s ? nameOf(s) : "item"}`,
        detail: `${h.change_type}: ${h.change_value || ""}`,
        photo: s ? emoji(nameOf(s)) : "📝",
        when: h.occurred_at
      };
    }));
    screenEl.innerHTML = `
      ${topbar("Plan changes")}
      <div class="card mb16">
        <h2>Plan smarter, not harder</h2>
        <p class="muted mt8">Track changes to your meal plan and stay on top of your goals.</p>
        <button class="btn btn-primary mt16" data-go="meals">View change history</button>
      </div>
      <div class="section-head"><h2>Recent changes</h2></div>
      <div class="card">
        ${rows.length ? rows.slice(0, 10).map((r) => `<div class="food-row">
          <div class="thumb">${r.photo || "📝"}</div>
          <div>
            <div class="food-name">${escapeHtml(r.title)}</div>
            <div class="food-meta">${escapeHtml(r.detail || "")}</div>
          </div>
        </div>`).join("") : `<p class="muted">No plan changes yet.</p>`}
        <button class="btn btn-primary mt12" data-go="meals">View change history</button>
      </div>
    `;
  }

  function renderRecipe() {
    tabbar("recipes");
    const recipe = state.recipes.find((r) => r.recipe_id === route.params.id);
    if (!recipe) { go("recipes", {}, false); return; }
    screenEl.innerHTML = `
      ${topbar(escapeHtml(recipe.name))}
      <div class="hero-img mb16" style="${photoStyle("Pork")}">${photoImg("Pork")}🍽️</div>
      <p class="muted mb8">${recipe.servings} servings · ${escapeHtml(recipe.source_type)}</p>
      <p class="mb16">${escapeHtml(recipe.instructions)}</p>
      <button class="btn btn-primary" data-act="plan-recipe" data-id="${recipe.recipe_id}">Add to today's plan</button>
    `;
  }

  function renderAlerts() {
    tabbar("plan");
    const soon = availableStorage().filter((s) => dayDiff(s.expiry_date) <= 1);
    screenEl.innerHTML = `
      ${topbar("Reminders")}
      <div class="card">
        ${soon.length ? soon.map((s) => `<div class="food-row">
          ${foodThumb(nameOf(s))}
          <div>
            <div class="food-name">${escapeHtml(nameOf(s))}</div>
            <div class="food-meta">${dayDiff(s.expiry_date) <= 0 ? "Use today" : "Use tomorrow"} · ${qtyLabel(remaining(s), s.unit)}</div>
          </div>
          <button class="pill" data-act="use" data-id="${s.storage_id}">Use</button>
        </div>`).join("") : `<p class="muted">No urgent items right now.</p>`}
      </div>
    `;
  }

  function suggestedQty(storage) {
    if (storage.unit === "piece" || storage.unit === "bag") return Math.min(1, remaining(storage));
    return Math.min(remaining(storage), Math.max(1, Number((remaining(storage) * 0.5).toFixed(2))));
  }

  function closeOverlay() {
    document.querySelectorAll(".modal-backdrop, .confirm-bar").forEach((el) => el.remove());
  }

  function openDestination(storageId) {
    const s = storageById(storageId);
    if (!s) return;
    const name = nameOf(s);
    let qty = suggestedQty(s);
    if (qty <= 0) {
      toast("Nothing left to allocate");
      return;
    }
    closeOverlay();
    const primary = ["BREAKFAST", "LUNCH"];
    const secondary = ["DINNER", "SNACK"];
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="dest-title">
      <div class="dest-head">
        <div class="thumb" style="${photoStyle(name)}">${photoImg(name)}${emoji(name)}</div>
        <div style="flex:1">
          <div class="row between">
            <h2 id="dest-title">Mark its last stop</h2>
            <span class="leaf-mini">🍃</span>
          </div>
          <p class="muted">${escapeHtml(name)} · <span id="dest-qty">${qtyLabel(qty, s.unit)}</span></p>
          <span class="pill soon mt8">${mealLabel(ui.selectedMealType)}</span>
        </div>
      </div>
      <div class="choice-grid mb8">
        ${primary.map((t) => `<button type="button" class="radio-row ${ui.selectedMealType === t ? "selected" : ""}" data-type="${t}"><span class="mark"></span>${mealLabel(t)}</button>`).join("")}
      </div>
      <div class="field">
        <label>Or choose later meal</label>
        <select id="dest-secondary">
          <option value="">Dinner / Snack…</option>
          ${secondary.map((t) => `<option value="${t}" ${ui.selectedMealType === t ? "selected" : ""}>${mealLabel(t)}</option>`).join("")}
        </select>
      </div>
      <div class="field">
        <label>Amount to use</label>
        <div class="qty-row">
          <input id="dest-amount" type="number" min="0.01" step="0.01" max="${remaining(s)}" value="${qty}" />
          <input value="${escapeHtml(s.unit)}" disabled />
        </div>
      </div>
      <p class="tiny mb16">Choose a meal or recipe to use this ingredient.</p>
      <button class="btn btn-primary" id="save-dest" type="button">Save destination</button>
    </div>`;
    const confirm = document.createElement("div");
    confirm.className = "confirm-bar";
    confirm.innerHTML = `<button type="button" id="confirm-dest">Confirm destination</button>`;
    $("#phone").appendChild(backdrop);
    $("#phone").appendChild(confirm);

    const syncSelection = () => {
      backdrop.querySelectorAll(".radio-row").forEach((c) => c.classList.toggle("selected", c.dataset.type === ui.selectedMealType));
      const pill = backdrop.querySelector(".pill");
      if (pill) pill.textContent = mealLabel(ui.selectedMealType);
      const sel = $("#dest-secondary");
      if (sel) sel.value = secondary.includes(ui.selectedMealType) ? ui.selectedMealType : "";
    };

    const save = () => {
      const amountEl = $("#dest-amount");
      qty = Number(amountEl?.value || qty);
      if (!(qty > 0)) {
        toast("Enter an amount greater than 0");
        return;
      }
      const existing = mealFor(todayISO(), ui.selectedMealType);
      const meal = ensureMeal(
        todayISO(),
        ui.selectedMealType,
        existing?.description || `${name} for ${mealLabel(ui.selectedMealType).toLowerCase()}`
      );
      if (!allocate(s, meal, qty)) {
        toast("Not enough remaining quantity");
      } else {
        toast(`Saved to ${mealLabel(ui.selectedMealType).toLowerCase()}`);
        closeOverlay();
        go("meals");
      }
    };

    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeOverlay();
      const typeBtn = e.target.closest("[data-type]");
      if (typeBtn) {
        ui.selectedMealType = typeBtn.dataset.type;
        syncSelection();
      }
    });
    $("#dest-secondary").addEventListener("change", (e) => {
      if (e.target.value) {
        ui.selectedMealType = e.target.value;
        syncSelection();
      }
    });
    $("#save-dest").addEventListener("click", save);
    $("#confirm-dest").addEventListener("click", save);
  }

  function openMealPicker(dateISO, type) {
    closeOverlay();
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    const recs = recommendedForMeal(mealLabel(type) === "Snack" ? "Snacks" : mealLabel(type));
    backdrop.innerHTML = `<div class="sheet">
      <h2 class="mb16">Plan ${mealLabel(type).toLowerCase()}</h2>
      <p class="muted mb16">Pick a recipe or use food that is already in the pantry.</p>
      <div class="sheet-list">
        ${state.recipes.map((r) => `<button data-act="choose-recipe" data-id="${r.recipe_id}">${escapeHtml(r.name)}</button>`).join("")}
      </div>
      <h2 class="mt16 mb8">Use soon</h2>
      <div class="sheet-list">
        ${recs.slice(0, 4).map((s) => `<button data-act="choose-food" data-id="${s.storage_id}">${escapeHtml(nameOf(s))}</button>`).join("") || `<p class="muted">No matching pantry items.</p>`}
      </div>
    </div>`;
    $("#phone").appendChild(backdrop);
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeOverlay();
      const recipeBtn = e.target.closest("[data-act='choose-recipe']");
      if (recipeBtn) {
        const recipe = state.recipes.find((r) => r.recipe_id === recipeBtn.dataset.id);
        if (recipe) {
          const meal = ensureMeal(dateISO, type, recipe.name);
          meal.recipe_id = recipe.recipe_id;
          save();
          toast(`${recipe.name} added`);
        }
        closeOverlay();
        go("meals", { date: dateISO }, false);
        return;
      }
      const foodBtn = e.target.closest("[data-act='choose-food']");
      if (foodBtn) {
        closeOverlay();
        ui.selectedMealType = type;
        openDestination(foodBtn.dataset.id);
      }
    });
  }

  function render() {
    closeOverlay();
    screenEl.classList.remove("no-tabs");
    const map = {
      plan: renderPlan,
      recipes: renderRecipes,
      shopping: renderShopping,
      family: renderFamily,
      pantry: renderPantry,
      food: renderFood,
      "add-food": renderAddFood,
      meals: renderMealPlan,
      "meal-plan": renderMealPlan,
      "plan-changes": renderPlanChanges,
      recipe: renderRecipe,
      alerts: renderAlerts
    };
    (map[route.name] || renderPlan)();
    animateScreen();
  }

  function captureAddDraft() {
    const form = $("#add-form");
    if (!form) return;
    route.params.draft = {
      name: form.name.value,
      quantity: form.quantity.value,
      unit: form.unit.value,
      category: form.category.value,
      bought: form.bought?.value || todayISO(),
      expiry: form.expiry.value,
      location: form.location.value,
      state: form.state?.value || "RAW"
    };
  }

  function onClick(e) {
    const goBtn = e.target.closest("[data-go]");
    if (goBtn) {
      go(goBtn.dataset.go, { id: goBtn.dataset.id, date: goBtn.dataset.date });
      return;
    }
    const act = e.target.closest("[data-act]");
    if (!act) return;
    const id = act.dataset.id;
    switch (act.dataset.act) {
      case "back":
        if (history.state && history.length > 1) history.back();
        else go("plan", {}, false);
        break;
      case "close-add":
        go("plan");
        break;
      case "pick-meal":
        openMealPicker(act.dataset.date || todayISO(), act.dataset.type);
        break;
      case "use":
        openDestination(id);
        break;
      case "more-food": {
        const s = storageById(route.params.id);
        if (!s) break;
        closeOverlay();
        const backdrop = document.createElement("div");
        backdrop.className = "modal-backdrop";
        backdrop.innerHTML = `<div class="sheet">
          <h2 class="mb16">${escapeHtml(nameOf(s))}</h2>
          <button class="choice" data-act="freeze" data-id="${s.storage_id}">Move to freezer</button>
          <button class="choice" data-act="shop-add" data-name="${escapeHtml(nameOf(s))}">Add to shopping list</button>
          <button class="choice" data-act="discard" data-id="${s.storage_id}">Discard</button>
          <button class="btn btn-soft mt12" data-act="close-sheet">Cancel</button>
        </div>`;
        $("#phone").appendChild(backdrop);
        backdrop.addEventListener("click", (ev) => {
          if (ev.target === backdrop) closeOverlay();
        });
        break;
      }
      case "close-sheet":
        closeOverlay();
        break;
      case "freeze": {
        const s = storageById(id);
        if (s) {
          freeze(s);
          closeOverlay();
          toast(`${nameOf(s)} moved to freezer`);
          render();
        }
        break;
      }
      case "qty": {
        const s = storageById(route.params.id);
        if (!s) break;
        const step = s.unit === "g" || s.unit === "ml" ? 10 : 1;
        const next = Number(s.current_quantity) + Number(act.dataset.delta) * step;
        const floor = Number(s.allocated_quantity || 0);
        if (next < floor) {
          toast(`Keep at least ${qtyLabel(floor, s.unit)} (already reserved)`);
          break;
        }
        updateQty(s, next);
        render();
        break;
      }
      case "consume": {
        const s = storageById(id);
        if (s && consume(s, remaining(s), "CONSUMED")) {
          closeOverlay();
          toast("Marked as eaten");
          go("plan");
        }
        break;
      }
      case "discard": {
        const s = storageById(id);
        if (s && consume(s, remaining(s), "DISCARDED")) {
          closeOverlay();
          toast("Recorded as waste");
          go("plan");
        }
        break;
      }
      case "shop-add":
        addToShopping(act.dataset.name, "Added from pantry");
        closeOverlay();
        toast("Added to shopping list");
        render();
        break;
      case "shop-toggle": {
        const row = state.shopping.find((x) => x.id === id);
        if (row) {
          row.bought = !row.bought;
          if (row.bought && !row.stocked) {
            const known = state.items.find((i) => i.name.toLowerCase() === row.name.toLowerCase());
            createStorage({
              name: row.name,
              quantity: known?.default_unit === "ml" ? 1000 : known?.default_unit === "g" ? 200 : 1,
              unit: known?.default_unit || "piece",
              category: known?.category || "Other",
              expiry: toISODate(addDays(5)),
              location: "Refrigerator"
            });
            row.stocked = true;
            toast(`${row.name} added to pantry`);
          }
          save();
          render();
        }
        break;
      }
      case "pantry-check":
        state.pantryChecked = true;
        availableStorage().filter((s) => dayDiff(s.expiry_date) <= 2).forEach((s) => addToShopping(nameOf(s), "Use soon — pantry check"));
        save();
        toast("Pantry check complete");
        render();
        break;
      case "meal-filter":
        ui.mealFilter = act.dataset.value;
        render();
        break;
      case "pantry-filter":
        ui.pantryFilter = act.dataset.value;
        render();
        break;
      case "food-state":
        captureAddDraft();
        route.params.draft.state = act.dataset.value;
        render();
        break;
      case "add-tab":
        ui.addTab = act.dataset.value;
        captureAddDraft();
        render();
        break;
      case "plan-recipe": {
        const recipe = state.recipes.find((r) => r.recipe_id === id);
        if (!recipe) break;
        const meal = ensureMeal(todayISO(), "DINNER", recipe.name);
        meal.recipe_id = recipe.recipe_id;
        save();
        toast("Added to tonight's dinner");
        go("meals");
        break;
      }
      case "reset":
        resetDemo();
        break;
      default:
        break;
    }
  }

  function tickClock() {
    const el = $("#status-time");
    if (el) {
      const n = new Date();
      el.textContent = `${n.getHours()}:${String(n.getMinutes()).padStart(2, "0")}`;
    }
  }

  window.addEventListener("popstate", (e) => {
    route = e.state || { name: "plan", params: {} };
    render();
  });

  tabbarEl.addEventListener("click", onClick);
  screenEl.addEventListener("click", onClick);
  tickClock();
  setInterval(tickClock, 30000);
  history.replaceState(route, "", "#/plan");

  if (!availableStorage().length) {
    ui.loading = true;
    render();
    setTimeout(() => { ui.loading = false; render(); }, 650);
  } else {
    render();
  }
})();
