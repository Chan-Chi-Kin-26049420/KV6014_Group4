BEGIN;

INSERT INTO food_items (
    scope_household_id,
    name,
    category,
    default_unit
)
VALUES
    (NULL, 'Spinach', 'Vegetables', 'g'),
    (NULL, 'Carrot', 'Vegetables', 'g'),
    (NULL, 'Broccoli', 'Vegetables', 'g'),
    (NULL, 'Potato', 'Vegetables', 'g'),
    (NULL, 'Onion', 'Vegetables', 'piece'),
    (NULL, 'Garlic', 'Vegetables', 'piece'),
    (NULL, 'Tomato', 'Vegetables', 'piece'),
    (NULL, 'Cherry tomatoes', 'Vegetables', 'g'),
    (NULL, 'Apple', 'Fruit', 'piece'),
    (NULL, 'Banana', 'Fruit', 'piece'),
    (NULL, 'Lemon', 'Fruit', 'piece'),
    (NULL, 'Avocado', 'Fruit', 'piece'),
    (NULL, 'Chicken', 'Meat', 'g'),
    (NULL, 'Pork', 'Meat', 'g'),
    (NULL, 'Beef', 'Meat', 'g'),
    (NULL, 'Fish', 'Seafood', 'g'),
    (NULL, 'Salmon', 'Seafood', 'g'),
    (NULL, 'Shrimp', 'Seafood', 'g'),
    (NULL, 'Egg', 'Eggs', 'piece'),
    (NULL, 'Milk', 'Dairy', 'ml'),
    (NULL, 'Cheese', 'Dairy', 'g'),
    (NULL, 'Butter', 'Dairy', 'g'),
    (NULL, 'Yogurt', 'Dairy', 'g'),
    (NULL, 'Greek yogurt', 'Dairy', 'g'),
    (NULL, 'Rice', 'Grains', 'g'),
    (NULL, 'Bread', 'Grains', 'piece'),
    (NULL, 'Pasta', 'Grains', 'g'),
    (NULL, 'Noodles', 'Grains', 'g'),
    (NULL, 'Oatmeal', 'Grains', 'g'),
    (NULL, 'Rice cakes', 'Snacks', 'piece');

COMMIT;
