# Installation

## Frontend

Android application can be run with Android Studio.

[It can also be run with apk in [directory] which points to Render backend.]

Project path: apps/android

### Connect to the backend

There are two ways to connect with the backend.

Edit `config.local.js` to point to your backend.

```bash
cp apps/android/app/src/main/assets/www/js/config.local.example.js apps/android/app/src/main/assets/www/js/config.local.js
```

#### 1. Using backend hosted in Render

export const API_BASE_URL = "https://foodplan-backend-pn66.onrender.com";

#### 2. Using Docker Compose

export const API_BASE_URL = "http://[ip-address]:[port]";

## Backend

### Using backend hosted in Render

There is no need to install anything.

Connect to "https://foodplan-backend-pn66.onrender.com".

The connection with database had been set inside Render.

### Using Docker Compose

Install Docker with Docker Compose.

Run the following commands from the repository root.

#### 1. Configure the environment

Copy the environment template:

```bash
cp deploy/docker/.env.example deploy/docker/.env
```

Edit `deploy/docker/.env` and set the host IP, port and session lifetime for your machine.

#### 2. Create the secret files

For Postgres, copy the password template:

```bash
cp deploy/docker/.secrets/postgres_password.example deploy/docker/.secrets/postgres_password
```

Replace the placeholder with your own database password.

For Qwen (AI service), create the Qwen key file in the same way:

```bash
cp deploy/docker/.secrets/qwen_api_key.example deploy/docker/.secrets/qwen_api_key
```

Replace its placeholder with your Qwen API key, or leave the file empty.

For GitHub sign-in (optional), create the GitHub client secret file in the same way:

```bash
cp deploy/docker/.secrets/github_client_secret.example deploy/docker/.secrets/github_client_secret
```

Paste your GitHub client secret into that file, or leave the file empty (sign-in will be hidden and email/password login will still work).

Then, in `.env` you just copied from [.env.example](../deploy/docker/.env.example), set `GITHUB_CLIENT_ID` to your GitHub App's client ID, and change `GITHUB_CLIENT_SECRET_FILE` from `./.secrets/github_client_secret.example` to `./.secrets/github_client_secret`.

#### 3. Start the backend and PostgreSQL

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
up --build
```

#### 4. Useful commands

- Stop and remove containers

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
down
```

- Reset the database

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
down --volumes
```

- View recent backend logs

```bash
docker compose \
--env-file deploy/docker/.env \
-f deploy/docker/compose.yaml \
logs --tail=30 backend
```

- Run the tests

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
