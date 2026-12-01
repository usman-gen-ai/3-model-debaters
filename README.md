# MindShare (skeleton)

Multi-model debate backend: FastAPI + SQLAlchemy 2 (async) + Alembic + PostgreSQL + S3 + Bedrock config.
This repo is the skeleton only; debate/agent logic comes in Prompt 2.

## 1. System packages (Ubuntu, Python 3.12)

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3-pip build-essential libpq-dev curl unzip zip
```

## 2. Virtualenv + dependencies

```bash
cd mindshare
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt
```

## 3. PostgreSQL

### Option A: Docker Compose
```bash
sudo apt install -y docker.io docker-compose-v2   # skip if Docker is already installed
sudo systemctl enable --now docker
sudo docker compose up -d db
# creates DB "mindshare" and (on first init) "mindshare_test"
# If the volume already existed, create the test DB manually:
# sudo docker exec -it mindshare-db psql -U mindshare -c "CREATE DATABASE mindshare_test;"
```

### Option B: apt (no Docker)
```bash
sudo apt install -y postgresql postgresql-contrib
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "CREATE USER mindshare WITH PASSWORD 'mindshare';"
sudo -u postgres psql -c "CREATE DATABASE mindshare OWNER mindshare;"
sudo -u postgres psql -c "CREATE DATABASE mindshare_test OWNER mindshare;"
```

## 4. Configure + migrate + run

```bash
cp .env.example .env
python scripts/check_db.py            # optional connectivity check
alembic upgrade head
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## 5. curl examples

```bash
curl -s localhost:8000/health
curl -s localhost:8000/health/db

# create a run
curl -s -X POST localhost:8000/api/runs -H 'Content-Type: application/json' \
  -d '{"title":"Rate limiter","problem":"Design a distributed rate limiter."}'

# get a run / list runs
curl -s localhost:8000/api/runs/<RUN_ID>
curl -s 'localhost:8000/api/runs?limit=10&offset=0'

# SSE stream (-N disables buffering). Stays open while the run is non-terminal.
curl -N localhost:8000/api/runs/<RUN_ID>/events
# resume after event 1
curl -N -H 'Last-Event-ID: 1' localhost:8000/api/runs/<RUN_ID>/events
# drain stored events and exit
curl -N 'localhost:8000/api/runs/<RUN_ID>/events?follow=false'
```

## 6. Tests and lint

```bash
pytest          # uses TEST_DATABASE_URL (mindshare_test); tables are created/dropped per test
ruff check .
ruff format --check .
```

## 7. AWS credentials and Bedrock smoke test

Credentials use the standard boto3 chain. Pick one:

```bash
# a) environment variables
export AWS_ACCESS_KEY_ID=...  AWS_SECRET_ACCESS_KEY=...  # (+ AWS_SESSION_TOKEN if temporary)
# b) shared credentials file
aws configure            # or: pip install awscli
# c) named profile: set AWS_PROFILE=<name> in .env
# d) SSO: aws sso login --profile <name>
```

Set `AWS_REGION` and the model IDs (`DEBATER_1_MODEL_ID`, ..., `OBSERVER_MODEL_ID`) in `.env`
(use IDs / inference profiles enabled for your account in the Bedrock console), then:

```bash
python scripts/check_bedrock.py
```

## 8. Storage

`STORAGE_BACKEND=local` (default, writes under `LOCAL_STORAGE_DIR`) or `s3` (requires `S3_BUCKET`).

See `docs/ARCHITECTURE.md` and `docs/ASSUMPTIONS.md`.
