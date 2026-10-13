## Backend setup

Install Docker with Docker Compose.

Run the following commands from the repository root.

### 1. Configure the environment

Review `deploy/docker/.env.example` and set the host IP and port for your machine.

### 2. Create the database password file

Copy `deploy/docker/.secrets/postgres_password.example` to `deploy/docker/.secrets/postgres_password`.

Replace the placeholder with your own database password.

### 3. Start the backend and PostgreSQL

```bash
docker compose \
--env-file deploy/docker/.env.example \
-f deploy/docker/compose.yaml \
up --build
```

## Useful commands

### Stop and remove containers

```bash
docker compose \
--env-file deploy/docker/.env.example \
-f deploy/docker/compose.yaml \
down
```

### Reset the database

```bash
docker compose \
--env-file deploy/docker/.env.example \
-f deploy/docker/compose.yaml \
down --volumes
```

### View recent backend logs

```bash
docker compose \
--env-file deploy/docker/.env.example \
-f deploy/docker/compose.yaml \
logs --tail=30 backend
```