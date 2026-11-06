BEGIN;

CREATE TABLE food_items (

    fooditem_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scope_household_id UUID REFERENCES households (household_id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT,
    default_unit TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);

CREATE TABLE food_storage (

    storage_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    fooditem_id UUID NOT NULL REFERENCES food_items (fooditem_id),
    current_quantity NUMERIC(12, 2) NOT NULL,
    allocated_quantity NUMERIC(12, 2) NOT NULL DEFAULT 0,
    unit TEXT NOT NULL,
    is_opened BOOLEAN NOT NULL DEFAULT FALSE,
    food_state TEXT NOT NULL DEFAULT 'RAW',
    is_leftover BOOLEAN NOT NULL DEFAULT FALSE,
    storage_location TEXT,
    is_converted BOOLEAN NOT NULL DEFAULT FALSE,
    frozen_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'AVAILABLE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT check_food_quantity
        CHECK (current_quantity >= 0),

    CONSTRAINT check_storage_allocated_quantity
        CHECK (allocated_quantity >= 0),

    CONSTRAINT check_food_state
        CHECK (food_state IN ('RAW', 'COOKED')),

    CONSTRAINT check_storage_status
        CHECK (status IN ('AVAILABLE', 'CONSUMED', 'DISCARDED')),

    CONSTRAINT unique_household_storage
        UNIQUE (household_id, storage_id)

);

CREATE TABLE food_history (

    history_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    storage_id UUID NOT NULL,
    event_type TEXT NOT NULL,
    change_type TEXT NOT NULL,
    change_value TEXT,
    user_id UUID NOT NULL REFERENCES users (user_id),
    shopping_item_id UUID,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_food_history_storage
        FOREIGN KEY (household_id, storage_id)
        REFERENCES food_storage (household_id, storage_id),

    CONSTRAINT check_food_history_event_type
        CHECK (event_type IN ('CREATED', 'UPDATED', 'CONSUMED', 'DISCARDED', 'CONVERTED'))

);

CREATE TABLE food_allocations (

    allocation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    storage_id UUID NOT NULL,
    meal_id UUID NOT NULL,
    allocated_quantity NUMERIC(12, 2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_food_allocations_storage
        FOREIGN KEY (household_id, storage_id)
        REFERENCES food_storage (household_id, storage_id),

    CONSTRAINT check_allocated_quantity
        CHECK (allocated_quantity > 0),

    CONSTRAINT check_allocation_status
        CHECK (status IN ('ACTIVE', 'RELEASED', 'CONSUMED'))

);

CREATE TABLE food_conversions (

    conversion_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    storage_id UUID NOT NULL,
    source_storage_id UUID NOT NULL,
    quantity NUMERIC(12, 2) NOT NULL,
    unit TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_food_conversions_storage
        FOREIGN KEY (household_id, storage_id)
        REFERENCES food_storage (household_id, storage_id),

    CONSTRAINT fk_food_conversions_source
        FOREIGN KEY (household_id, source_storage_id)
        REFERENCES food_storage (household_id, storage_id),

    CONSTRAINT check_food_conversion_quantity
        CHECK (quantity > 0),

    CONSTRAINT check_food_conversion_source
        CHECK (storage_id <> source_storage_id)

);

COMMIT;