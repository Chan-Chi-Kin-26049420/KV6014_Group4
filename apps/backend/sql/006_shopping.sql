BEGIN;

CREATE TABLE shopping_plans (

    plan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    shop_date DATE,
    status TEXT NOT NULL DEFAULT 'OPEN',
    created_by UUID REFERENCES users (user_id) ON DELETE SET NULL,
    completed_by UUID REFERENCES users (user_id) ON DELETE SET NULL,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT check_shopping_plan_status
        CHECK (status IN ('OPEN', 'COMPLETED')),

    CONSTRAINT unique_household_shopping_plan
        UNIQUE (household_id, plan_id)

);

CREATE TABLE shopping_items (

    shopping_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    plan_id UUID NOT NULL,
    fooditem_id UUID NOT NULL REFERENCES food_items (fooditem_id),
    planned_quantity NUMERIC(12, 2),
    unit TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    bought_quantity NUMERIC(12, 2),
    bought_unit TEXT,
    storage_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_shopping_items_plan
        FOREIGN KEY (household_id, plan_id)
        REFERENCES shopping_plans (household_id, plan_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_shopping_items_storage
        FOREIGN KEY (household_id, storage_id)
        REFERENCES food_storage (household_id, storage_id),

    CONSTRAINT check_shopping_item_planned_quantity
        CHECK (planned_quantity IS NULL OR planned_quantity > 0),

    CONSTRAINT check_shopping_item_bought_quantity
        CHECK (bought_quantity IS NULL OR bought_quantity >= 0),

    CONSTRAINT check_shopping_item_status
        CHECK (status IN ('PLANNED', 'BOUGHT', 'NOT_BOUGHT')),

    CONSTRAINT unique_household_shopping_item
        UNIQUE (household_id, shopping_item_id)

);

ALTER TABLE food_history
    ADD CONSTRAINT fk_food_history_shopping_item
        FOREIGN KEY (household_id, shopping_item_id)
        REFERENCES shopping_items (household_id, shopping_item_id)
        ON DELETE SET NULL (shopping_item_id);

COMMIT;
