## Backend setup

Install Docker with Docker Compose.

Run the following commands from the repository root.

### 1. Configure the environment

Copy the environment template:

```bash
cp deploy/docker/.env.example deploy/docker/.env
```

Edit `deploy/docker/.env` and set the host IP, port and session lifetime for your machine.

### 2. Create the database password file

Copy the password template:

```bash
cp deploy/docker/.secrets/postgres_password.example deploy/docker/.secrets/postgres_password
```

Replace the placeholder with your own database password.

Do not commit `.env` or the actual password file.

### 3. Start the backend and PostgreSQL

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
up --build
```

## Demo test account

The backend starts with an empty database apart from the shared food item
dictionary. To create the demo account and give it a kitchen worth looking at:

```bash
python3 deploy/docker/seed_demo.py
```

This creates (or reuses, so it is safe to run again):

| What | Details |
| --- | --- |
| Test user | `admin@example.com` / `12345678` |
| Household | `Home` |
| Stock | 20 records across Refrigerator, Freezer, Pantry and Counter |
| Recipes | 5 household recipes |
| Meals | 12 meals for the current week (Mon–Sun) |
| Attendance | `I'm in` for every meal from today onwards |
| Reservations | Food reserved for the upcoming meals |

Override the target with environment variables if needed:

```bash
API_BASE=http://127.0.0.1:8000 \
SEED_EMAIL=admin@example.com \
SEED_PASSWORD=12345678 \
python3 deploy/docker/seed_demo.py
```

## Useful commands

### Stop and remove containers

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
down
```

### Reset the database

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
down --volumes
```

### View recent backend logs

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
logs --tail=30 backend
```

### Run the tests

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
run --rm \
-v "$PWD/apps/backend/tests:/app/tests:ro" \
-v "$PWD/apps/backend/sql:/app/sql:ro" \
backend \
uv run --locked \
python -m pytest tests -v -p no:cacheprovider
```
