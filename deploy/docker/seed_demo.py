#!/usr/bin/env python3
"""
Fill the FoodPlan demo account with realistic household data.

Creates (only when missing, so it is safe to run again):
  * the test user              admin@example.com / 12345678
  * one household              Home
  * food items + stock         ~20 items across pantry, fridge and freezer
  * recipes                    5 household recipes
  * meals for this week        12 planned meals (Mon-Sun)
  * attendance                 "I'm in" for every meal from today onwards
  * allocations                reserved stock for the upcoming meals

Usage (from the repository root, with the backend running):

    python3 deploy/docker/seed_demo.py

Environment overrides:

    API_BASE=http://127.0.0.1:8000 SEED_EMAIL=admin@example.com \
    SEED_PASSWORD=12345678 python3 deploy/docker/seed_demo.py
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

API = os.environ.get("API_BASE", "http://127.0.0.1:8000").rstrip("/")
EMAIL = os.environ.get("SEED_EMAIL", "admin@example.com")
PASSWORD = os.environ.get("SEED_PASSWORD", "12345678")
HOUSEHOLD_NAME = os.environ.get("SEED_HOUSEHOLD", "Home")


def request(path, method="GET", body=None, token=None, form=False):
    """Minimal JSON/form client. Exits with the backend detail on failure."""
    url = f"{API}{path}"
    headers = {}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        detail = error.read().decode()
        raise SystemExit(f"{method} {path} -> {error.code}: {detail}")


def login_or_register():
    """Log in as the demo user, registering the account on a fresh database."""
    try:
        session = request("/auth/login", "POST",
                          {"username": EMAIL, "password": PASSWORD}, form=True)
        print("logged in as", EMAIL)
        return session["access_token"]
    except SystemExit:
        pass
    request("/auth/register", "POST",
            {"display_name": "Admin", "email": EMAIL, "password": PASSWORD})
    print("registered", EMAIL)
    session = request("/auth/login", "POST",
                      {"username": EMAIL, "password": PASSWORD}, form=True)
    return session["access_token"]


def main():
    token = login_or_register()

    household = next(
        (h for h in request("/households", token=token) if h["display_name"] == HOUSEHOLD_NAME),
        None,
    )
    if household is None:
        household = request("/households", "POST", {"display_name": HOUSEHOLD_NAME}, token=token)
        print("created household", HOUSEHOLD_NAME)
    hid = household["household_id"]
    base = f"/households/{hid}"

    # ---------- 1. food items (the shared dictionary) ----------
    wanted_items = [
        # name, category, default_unit
        ("Spinach", "Vegetables", "g"),
        ("Tomato", "Vegetables", "g"),
        ("Broccoli", "Vegetables", "g"),
        ("Onion", "Vegetables", "piece"),
        ("Garlic", "Vegetables", "piece"),
        ("Avocado", "Vegetables", "piece"),
        ("Greek yogurt", "Dairy", "g"),
        ("Cheddar cheese", "Dairy", "g"),
        ("Butter", "Dairy", "g"),
        ("Bread", "Grains", "piece"),
        ("Pasta", "Grains", "g"),
        ("Oatmeal", "Grains", "g"),
        ("Banana", "Snacks", "piece"),
        ("Apple", "Snacks", "piece"),
        ("Salmon", "Seafood", "g"),
        ("Shrimp", "Seafood", "g"),
        ("Tofu", "Vegetables", "g"),
        ("Lemon", "Drinks", "piece"),
        ("Olive oil", "Snacks", "l"),
        ("Rice cakes", "Snacks", "piece"),
    ]
    items = {item["name"]: item for item in request(f"{base}/food/items", token=token)}
    for name, category, unit in wanted_items:
        if name not in items:
            items[name] = request(f"{base}/food/items", "POST",
                                  {"name": name, "category": category, "default_unit": unit},
                                  token=token)
            print("  + item", name)

    # ---------- 2. stock records ----------
    # (name, quantity, unit, location, food_state, opened, leftover)
    wanted_storage = [
        ("Spinach",        300,  "g",     "Refrigerator", "RAW",    False, False),
        ("Egg",            10,   "piece", "Refrigerator", "RAW",    False, False),
        ("Egg",            6,    "piece", "Refrigerator", "COOKED", False, True),
        ("Milk",           1000, "ml",    "Refrigerator", "RAW",    True,  False),
        ("Chicken",        600,  "g",     "Freezer",      "RAW",    False, False),
        ("Pork",           250,  "g",     "Refrigerator", "COOKED", False, True),
        ("Rice",           2000, "g",     "Pantry",       "RAW",    False, False),
        ("Carrot",         500,  "g",     "Refrigerator", "RAW",    False, False),
        ("Tomato",         400,  "g",     "Counter",      "RAW",    False, False),
        ("Greek yogurt",   500,  "g",     "Refrigerator", "RAW",    True,  False),
        ("Bread",          1,    "piece", "Counter",      "RAW",    False, False),
        ("Cheddar cheese", 250,  "g",     "Refrigerator", "RAW",    True,  False),
        ("Broccoli",       400,  "g",     "Refrigerator", "RAW",    False, False),
        ("Salmon",         350,  "g",     "Freezer",      "RAW",    False, False),
        ("Pasta",          500,  "g",     "Pantry",       "RAW",    False, False),
        ("Oatmeal",        750,  "g",     "Pantry",       "RAW",    False, False),
        ("Banana",         5,    "piece", "Counter",      "RAW",    False, False),
        ("Apple",          6,    "piece", "Refrigerator", "RAW",    False, False),
        ("Tofu",           300,  "g",     "Refrigerator", "RAW",    True,  False),
        ("Olive oil",      1,    "l",     "Pantry",       "RAW",    True,  False),
    ]

    existing = request(f"{base}/food/storage", token=token)
    # Reuse one AVAILABLE row per food item so re-running does not duplicate stock.
    reusable = {}
    for row in existing:
        if row["status"] == "AVAILABLE":
            reusable.setdefault(row["fooditem_id"], row)

    storage = {}
    for name, qty, unit, location, state, opened, leftover in wanted_storage:
        item = items[name]
        row = reusable.get(item["fooditem_id"])
        if row is None:
            row = request(f"{base}/food/storage", "POST", {
                "fooditem_id": item["fooditem_id"],
                "current_quantity": qty,
                "unit": unit,
                "storage_location": location,
                "food_state": state,
                "is_opened": opened,
                "is_leftover": leftover,
            }, token=token)
            print("  + stock", name, qty, unit)
        storage.setdefault(name, row)

    # ---------- 3. recipes ----------
    wanted_recipes = [
        ("Spinach & egg fried rice",
         "1. Cook the rice and let it cool.\n"
         "2. Beat the eggs and scramble them in a hot wok.\n"
         "3. Add spinach and carrot, stir for two minutes.\n"
         "4. Fold in the rice, season with soy sauce and serve.",
         2),
        ("Chicken & broccoli stir-fry",
         "1. Slice the chicken and marinate with garlic and soy sauce.\n"
         "2. Blanch the broccoli for one minute.\n"
         "3. Stir-fry the chicken until golden.\n"
         "4. Add broccoli and a splash of water, cover for three minutes.",
         3),
        ("Creamy tomato pasta",
         "1. Boil the pasta in salted water.\n"
         "2. Soften onion and garlic in olive oil.\n"
         "3. Add chopped tomatoes and simmer for ten minutes.\n"
         "4. Stir in cheese and butter, then toss with the pasta.",
         2),
        ("Salmon rice bowl",
         "1. Season the salmon with lemon and salt.\n"
         "2. Pan-sear skin side down for four minutes.\n"
         "3. Serve over warm rice with avocado and spinach.",
         2),
        ("Apple & oat breakfast",
         "1. Simmer oats with milk for five minutes.\n"
         "2. Grate an apple into the pot.\n"
         "3. Top with yogurt and a spoon of honey.",
         1),
    ]
    recipes = {recipe["name"]: recipe for recipe in request(f"{base}/recipes", token=token)}
    for name, instructions, servings in wanted_recipes:
        if name not in recipes:
            recipes[name] = request(f"{base}/recipes", "POST", {
                "name": name,
                "instructions": instructions,
                "servings": servings,
                "source_type": "USER",
            }, token=token)
            print("  + recipe", name)

    # ---------- 4. this week's meal plan ----------
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    wanted_meals = [
        # day offset, meal type, description, recipe name, remarks
        (0, "LUNCH", "Chicken rice bowls", None, None),
        (0, "DINNER", "Creamy tomato pasta", "Creamy tomato pasta", "Double the sauce, freeze half."),
        (1, "BREAKFAST", "Apple & oat breakfast", "Apple & oat breakfast", None),
        (1, "LUNCH", "Spinach & egg fried rice", "Spinach & egg fried rice", None),
        (1, "DINNER", "Salmon rice bowl", "Salmon rice bowl", "Use the avocado before it turns."),
        (2, "DINNER", "Chicken & broccoli stir-fry", "Chicken & broccoli stir-fry", None),
        (3, "LUNCH", "Leftover pork with rice", None, "Leftovers night."),
        (3, "DINNER", "Tofu and vegetable soup", None, None),
        (4, "BREAKFAST", "Yogurt, banana and oats", None, None),
        (4, "DINNER", "Pasta bake", "Creamy tomato pasta", None),
        (5, "DINNER", "Family hotpot", None, "Shopping needed: shrimp, tofu."),
        (6, "LUNCH", "Roast chicken and carrots", None, None),
    ]

    meals = {}
    for meal in request(f"{base}/meals", token=token):
        meals.setdefault((meal["meal_date"], meal["meal_type"]), meal)

    for offset, meal_type, description, recipe_name, remarks in wanted_meals:
        meal_date = (monday + timedelta(days=offset)).isoformat()
        key = (meal_date, meal_type)
        if key in meals:
            continue
        body = {"meal_date": meal_date, "meal_type": meal_type, "description": description}
        if recipe_name:
            body["recipe_id"] = recipes[recipe_name]["recipe_id"]
        if remarks:
            body["remarks"] = remarks
        meals[key] = request(f"{base}/meals", "POST", body, token=token)
        print("  + meal", meal_date, meal_type, description)

    # ---------- 5. attendance from today onwards ----------
    for (meal_date, meal_type), meal in sorted(meals.items()):
        if meal_date < today.isoformat():
            continue
        request(f"{base}/meals/{meal['meal_id']}/attendance/me", "PUT",
                {"attendance_status": "ATTENDING"}, token=token)

    # ---------- 6. reserve stock for the upcoming meals ----------
    allocations = [
        (1, "LUNCH", "Spinach", 150),
        (1, "LUNCH", "Egg", 4),
        (1, "DINNER", "Salmon", 300),
        (1, "DINNER", "Rice", 400),
        (2, "DINNER", "Chicken", 500),
        (2, "DINNER", "Broccoli", 300),
        (4, "DINNER", "Pasta", 400),
    ]
    for offset, meal_type, food, qty in allocations:
        meal_date = (monday + timedelta(days=offset)).isoformat()
        meal = meals.get((meal_date, meal_type))
        row = storage.get(food)
        if not meal or not row or meal.get("status") != "PLANNED":
            continue
        current = request(f"{base}/meals/{meal['meal_id']}/allocations", token=token)
        if any(a["storage_id"] == row["storage_id"] for a in current):
            continue
        try:
            request(f"{base}/meals/{meal['meal_id']}/allocations", "POST",
                    {"storage_id": row["storage_id"], "allocated_quantity": qty}, token=token)
            print("  + reserved", food, qty, "for", meal_date, meal_type)
        except SystemExit as error:
            print("  ! reservation skipped:", error)

    print(f"\nDone. Sign in with {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
