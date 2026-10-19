BEGIN;

INSERT INTO food_items (
    scope_household_id,
    name,
    category,
    default_unit
)
VALUES
    (NULL, 'Chicken', 'Meat', 'g'),
    (NULL, 'Pork', 'Meat', 'g'),
    (NULL, 'Fish', 'Seafood', 'g'),
    (NULL, 'Egg', 'Eggs', 'piece'),
    (NULL, 'Milk', 'Dairy', 'ml'),
    (NULL, 'Rice', 'Grains', 'g'),
    (NULL, 'Carrot', 'Vegetables', 'g');

COMMIT;