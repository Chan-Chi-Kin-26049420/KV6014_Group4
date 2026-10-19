BEGIN;

CREATE TABLE recipes (

    recipe_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    instructions TEXT NOT NULL,
    servings INTEGER NOT NULL,
    source_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT check_recipe_servings
        CHECK (servings > 0),

    CONSTRAINT unique_household_recipe
        UNIQUE (household_id, recipe_id)

);

CREATE TABLE meals (

    meal_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    recipe_id UUID,
    meal_date DATE NOT NULL,
    meal_type TEXT NOT NULL,
    description TEXT NOT NULL,
    remarks TEXT,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_meals_recipe
        FOREIGN KEY (household_id, recipe_id)
        REFERENCES recipes (household_id, recipe_id),

    CONSTRAINT check_meal_type
        CHECK (meal_type IN ('BREAKFAST', 'LUNCH', 'DINNER', 'SNACK')),

    CONSTRAINT check_meal_status
        CHECK (status IN ('PLANNED', 'COMPLETED', 'CANCELLED')),

    CONSTRAINT unique_household_meal
        UNIQUE (household_id, meal_id)

);

ALTER TABLE food_allocations
    ADD CONSTRAINT fk_food_allocations_meal
        FOREIGN KEY (household_id, meal_id)
        REFERENCES meals (household_id, meal_id);

COMMIT;