BEGIN;

-- Demo households for development; integration tests skip this file
-- Every account's password is 12345678; each hash has its own salt
-- Household A is Riverside Flat and B is Oak Lane House; member 1 owns each household

INSERT INTO users (
    user_id,
    email,
    display_name,
    password_hash
)
VALUES
    ('a0000000-0000-4000-8000-000000000001', 'ha-p1@foodplan.com', 'Amelia Hart', '$argon2id$v=19$m=65536,t=3,p=4$TzSz+PEfSCvFTHLC3GzDeA$9KE7MdspduZyBEcEUDQTTcP97OI2l4nDxtASMaxy9Ng'),
    ('a0000000-0000-4000-8000-000000000002', 'ha-p2@foodplan.com', 'Ben Carter', '$argon2id$v=19$m=65536,t=3,p=4$isgHdiUE/jqv3KmXUjGoYA$jcjzGevyZ+8jito0fSpUlphsI4Z9WgyhGMaDrACh9To'),
    ('a0000000-0000-4000-8000-000000000003', 'ha-p3@foodplan.com', 'Chloe Nguyen', '$argon2id$v=19$m=65536,t=3,p=4$oblVPLg7YJHLb9Rf/CkgWg$8ZPqO37GIoSElQRzqC3cBohMX6bs7t5vkaPdKELCZsw'),
    ('b0000000-0000-4000-8000-000000000001', 'hb-p1@foodplan.com', 'Daniel Okafor', '$argon2id$v=19$m=65536,t=3,p=4$ZI1CbJby4t4UEgYSlDmzdw$UeV+rhE6v7pLup5I+rVAoYAMRTUyQ/76ScmKAytoDSY'),
    ('b0000000-0000-4000-8000-000000000002', 'hb-p2@foodplan.com', 'Emma Lewis', '$argon2id$v=19$m=65536,t=3,p=4$1720BddxQoDLwibwlnhYKA$6rqO+c17Rz80+LRkuvJNhgzB5cOfoBXsE7GL3Wnq0p8');

INSERT INTO households (
    household_id,
    display_name
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'Riverside Flat'),
    ('b1000000-0000-4000-8000-000000000000', 'Oak Lane House');

INSERT INTO household_memberships (
    household_id,
    user_id,
    role
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000001', 'OWNER'),
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000002', 'MEMBER'),
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000003', 'MEMBER'),
    ('b1000000-0000-4000-8000-000000000000', 'b0000000-0000-4000-8000-000000000001', 'OWNER'),
    ('b1000000-0000-4000-8000-000000000000', 'b0000000-0000-4000-8000-000000000002', 'MEMBER');

-- Members joined by accepting the owner's invitation; Emma has also been invited to Riverside Flat
INSERT INTO household_invitations (
    household_id,
    inviter_id,
    invitee_id,
    status,
    expires_at
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000001', 'a0000000-0000-4000-8000-000000000002', 'ACCEPTED', CURRENT_TIMESTAMP + INTERVAL '7 days'),
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000001', 'a0000000-0000-4000-8000-000000000003', 'ACCEPTED', CURRENT_TIMESTAMP + INTERVAL '7 days'),
    ('b1000000-0000-4000-8000-000000000000', 'b0000000-0000-4000-8000-000000000001', 'b0000000-0000-4000-8000-000000000002', 'ACCEPTED', CURRENT_TIMESTAMP + INTERVAL '7 days'),
    ('a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000001', 'b0000000-0000-4000-8000-000000000002', 'PENDING', CURRENT_TIMESTAMP + INTERVAL '7 days');

-- Food not in the common list belongs to the household that added it
INSERT INTO food_items (
    fooditem_id,
    scope_household_id,
    name,
    category,
    default_unit
)
VALUES
    ('a5000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'Chicken curry', 'Leftovers', 'g');

-- Stock; allocated_quantity matches the active reservations below
-- Rice, cheese and bananas have been at home over a week, so they show under Use first
INSERT INTO food_storage (
    storage_id,
    household_id,
    fooditem_id,
    current_quantity,
    allocated_quantity,
    unit,
    is_opened,
    food_state,
    is_leftover,
    storage_location,
    created_at,
    updated_at
)
VALUES
    ('a2000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Milk'), 1000, 0, 'ml', TRUE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '2 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000002', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Rice'), 2, 0.6, 'kg', FALSE, 'RAW', FALSE, 'Pantry', CURRENT_TIMESTAMP - INTERVAL '12 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000003', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Chicken'), 600, 400, 'g', FALSE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '1 day', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000004', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Carrot'), 500, 400, 'g', FALSE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '3 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000005', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Egg'), 1, 2, 'piece', FALSE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '4 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000006', 'a1000000-0000-4000-8000-000000000000', 'a5000000-0000-4000-8000-000000000001', 400, 0, 'g', FALSE, 'COOKED', TRUE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '1 day', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000007', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Cheese'), 200, 0, 'g', TRUE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '9 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000008', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Bread'), 1, 0, 'loaf', TRUE, 'RAW', FALSE, 'Counter', CURRENT_TIMESTAMP - INTERVAL '2 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000009', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Banana'), 5, 0, 'piece', FALSE, 'RAW', FALSE, 'Counter', CURRENT_TIMESTAMP - INTERVAL '8 days', CURRENT_TIMESTAMP),
    ('a2000000-0000-4000-8000-000000000010', 'a1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Salmon'), 300, 300, 'g', FALSE, 'RAW', FALSE, 'Freezer', CURRENT_TIMESTAMP - INTERVAL '5 days', CURRENT_TIMESTAMP),
    ('b2000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Pasta'), 500, 250, 'g', FALSE, 'RAW', FALSE, 'Pantry', CURRENT_TIMESTAMP - INTERVAL '10 days', CURRENT_TIMESTAMP),
    ('b2000000-0000-4000-8000-000000000002', 'b1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Tomato'), 4, 3, 'piece', FALSE, 'RAW', FALSE, 'Counter', CURRENT_TIMESTAMP - INTERVAL '2 days', CURRENT_TIMESTAMP),
    ('b2000000-0000-4000-8000-000000000003', 'b1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Beef'), 500, 500, 'g', FALSE, 'RAW', FALSE, 'Freezer', CURRENT_TIMESTAMP - INTERVAL '3 days', CURRENT_TIMESTAMP),
    ('b2000000-0000-4000-8000-000000000004', 'b1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Yogurt'), 500, 0, 'g', TRUE, 'RAW', FALSE, 'Refrigerator', CURRENT_TIMESTAMP - INTERVAL '4 days', CURRENT_TIMESTAMP),
    ('b2000000-0000-4000-8000-000000000005', 'b1000000-0000-4000-8000-000000000000', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Apple'), 6, 0, 'piece', FALSE, 'RAW', FALSE, 'Counter', CURRENT_TIMESTAMP - INTERVAL '1 day', CURRENT_TIMESTAMP);

-- Each food was added by its household's owner; five eggs have since been eaten
INSERT INTO food_history (
    household_id,
    storage_id,
    event_type,
    change_type,
    change_value,
    user_id,
    occurred_at
)
SELECT storage.household_id, storage.storage_id, 'CREATED', 'CURRENT_QUANTITY',
    CASE WHEN storage.storage_id = 'a2000000-0000-4000-8000-000000000005' THEN '6.00' ELSE storage.current_quantity::text END,
    memberships.user_id, storage.created_at
FROM food_storage AS storage
JOIN household_memberships AS memberships ON memberships.household_id = storage.household_id AND memberships.role = 'OWNER'
WHERE storage.household_id IN ('a1000000-0000-4000-8000-000000000000', 'b1000000-0000-4000-8000-000000000000');

INSERT INTO food_history (
    household_id,
    storage_id,
    event_type,
    change_type,
    change_value,
    user_id
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000005', 'CONSUMED', 'CURRENT_QUANTITY', '-5', 'a0000000-0000-4000-8000-000000000002');

INSERT INTO recipes (
    recipe_id,
    household_id,
    name,
    instructions,
    servings,
    source_type
)
VALUES
    ('a3000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'Chicken fried rice', 'Cook the rice the day before. Fry the chicken, add the rice, egg and carrot, then season.', 3, 'USER'),
    ('a3000000-0000-4000-8000-000000000002', 'a1000000-0000-4000-8000-000000000000', 'Carrot soup', 'Soften onion and carrot, add stock, simmer for 20 minutes and blend.', 4, 'USER'),
    ('b3000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000000', 'Tomato pasta', 'Cook the pasta. Soften chopped tomato with garlic and olive oil, then toss together.', 2, 'USER');

-- Recipe ingredients; onion and garlic are not at home, so they show as food to buy
INSERT INTO recipe_ingredients (
    household_id,
    recipe_id,
    fooditem_id,
    quantity,
    unit
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Chicken'), 400, 'g'),
    ('a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Rice'), 300, 'g'),
    ('a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Egg'), 2, 'piece'),
    ('a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000002', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Carrot'), 400, 'g'),
    ('a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000002', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Onion'), 1, 'piece'),
    ('b1000000-0000-4000-8000-000000000000', 'b3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Pasta'), 250, 'g'),
    ('b1000000-0000-4000-8000-000000000000', 'b3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Tomato'), 3, 'piece'),
    ('b1000000-0000-4000-8000-000000000000', 'b3000000-0000-4000-8000-000000000001', (SELECT fooditem_id FROM food_items WHERE scope_household_id IS NULL AND name = 'Garlic'), 2, 'piece');

-- Meals for today and the next two days
INSERT INTO meals (
    meal_id,
    household_id,
    recipe_id,
    meal_date,
    meal_type,
    description
)
VALUES
    ('a4000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000001', CURRENT_DATE, 'DINNER', 'Chicken fried rice'),
    ('a4000000-0000-4000-8000-000000000002', 'a1000000-0000-4000-8000-000000000000', 'a3000000-0000-4000-8000-000000000002', CURRENT_DATE + 1, 'LUNCH', 'Carrot soup'),
    ('a4000000-0000-4000-8000-000000000003', 'a1000000-0000-4000-8000-000000000000', NULL, CURRENT_DATE + 2, 'DINNER', 'Salmon with rice'),
    ('b4000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000000', 'b3000000-0000-4000-8000-000000000001', CURRENT_DATE, 'DINNER', 'Tomato pasta'),
    ('b4000000-0000-4000-8000-000000000002', 'b1000000-0000-4000-8000-000000000000', NULL, CURRENT_DATE + 1, 'DINNER', 'Beef stew');

-- Two eggs are reserved for tonight but only one is left, so Shopping shows one to buy
INSERT INTO food_allocations (
    household_id,
    storage_id,
    meal_id,
    allocated_quantity
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000003', 'a4000000-0000-4000-8000-000000000001', 400),
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000002', 'a4000000-0000-4000-8000-000000000001', 0.3),
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000005', 'a4000000-0000-4000-8000-000000000001', 2),
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000004', 'a4000000-0000-4000-8000-000000000002', 400),
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000010', 'a4000000-0000-4000-8000-000000000003', 300),
    ('a1000000-0000-4000-8000-000000000000', 'a2000000-0000-4000-8000-000000000002', 'a4000000-0000-4000-8000-000000000003', 0.3),
    ('b1000000-0000-4000-8000-000000000000', 'b2000000-0000-4000-8000-000000000001', 'b4000000-0000-4000-8000-000000000001', 250),
    ('b1000000-0000-4000-8000-000000000000', 'b2000000-0000-4000-8000-000000000002', 'b4000000-0000-4000-8000-000000000001', 3),
    ('b1000000-0000-4000-8000-000000000000', 'b2000000-0000-4000-8000-000000000003', 'b4000000-0000-4000-8000-000000000002', 500);

-- What members would like to eat
-- What members would like for meals already planned; the planner caters for them or declines
INSERT INTO meal_suggestions (
    household_id,
    meal_id,
    user_id,
    description
)
VALUES
    ('a1000000-0000-4000-8000-000000000000', 'a4000000-0000-4000-8000-000000000002', 'a0000000-0000-4000-8000-000000000002', 'Grilled cheese with the soup'),
    ('a1000000-0000-4000-8000-000000000000', 'a4000000-0000-4000-8000-000000000003', 'a0000000-0000-4000-8000-000000000003', 'Beef'),
    ('b1000000-0000-4000-8000-000000000000', 'b4000000-0000-4000-8000-000000000002', 'b0000000-0000-4000-8000-000000000002', 'Something spicy');

INSERT INTO meal_attendance (
    meal_id,
    household_id,
    user_id,
    attendance_status
)
VALUES
    ('a4000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000001', 'ATTENDING'),
    ('a4000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000002', 'NOT_ATTENDING'),
    ('a4000000-0000-4000-8000-000000000001', 'a1000000-0000-4000-8000-000000000000', 'a0000000-0000-4000-8000-000000000003', 'ATTENDING'),
    ('b4000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000000', 'b0000000-0000-4000-8000-000000000001', 'ATTENDING'),
    ('b4000000-0000-4000-8000-000000000001', 'b1000000-0000-4000-8000-000000000000', 'b0000000-0000-4000-8000-000000000002', 'ATTENDING');

COMMIT;
