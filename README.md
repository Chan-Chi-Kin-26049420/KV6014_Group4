## Android setup

### 1. Configure the environment

```bash
cp apps/android/app/src/main/assets/www/js/config.local.example.js apps/android/app/src/main/assets/www/js/config.local.js
```

Edit `config.local.js` to point to your backend.

## Backend setup

Install Docker with Docker Compose.

Run the following commands from the repository root.

### 1. Configure the environment

Copy the environment template:

```bash
cp deploy/docker/.env.example deploy/docker/.env
```

Edit `deploy/docker/.env` and set the host IP, port and session lifetime for your machine.

### 2. Create the secret files

Copy the password template:

```bash
cp deploy/docker/.secrets/postgres_password.example deploy/docker/.secrets/postgres_password
```

Replace the placeholder with your own database password.

Create the Qwen key file in the same way:

```bash
cp deploy/docker/.secrets/qwen_api_key.example deploy/docker/.secrets/qwen_api_key
```

Replace its placeholder with your Qwen API key, or leave the file empty.

### 3. Start the backend and PostgreSQL

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
up --build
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
