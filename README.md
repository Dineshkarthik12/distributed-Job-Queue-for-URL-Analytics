# Distributed Job Queue + Link Analytics Platform

Production-style backend using FastAPI, MySQL, Redis, and a minimal React + Tailwind frontend.

## What this demonstrates

- Stateless JWT auth (`/signup`, `/login`) with bcrypt password hashing.
- Cache-aside redirect path (`GET /{short_code}`) for low-latency synchronous redirects.
- Fire-and-forget analytics event ingestion using Redis queue + async worker.
- Distributed job processing with:
  - Pessimistic locking: `SELECT ... FOR UPDATE SKIP LOCKED`
  - Optimistic locking: `version` column in state transitions
  - Idempotency keys to prevent duplicate job submission/execution
  - Retries with exponential backoff + dead-letter handling
- ACID transactions and multi-tenant query patterns (`user_id` scoping).
- Indexing strategy:
  - `short_code` B+Tree index for redirects
  - `user_id` indexes for tenant-scoped reads
  - `(status, created_at)` composite index for worker dequeue
- Eventual consistency for analytics materialized stats (`link_stats`, `daily_link_stats`).

## Architecture

- `backend/app/main.py`: FastAPI API server.
- `backend/worker.py`: background worker for analytics and job processing.
- `backend/migrations/001_init.sql`: schema + indexes + partitioned `click_events`.
- `backend/scripts/explain_queries.sql`: `EXPLAIN` examples for query optimization checks.
- `frontend/`: minimal React + Tailwind UI for auth, links, analytics, and jobs.

## Run locally

1. Start infra:

```bash
docker compose up -d
```

2. Backend setup:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. Apply schema:

```bash
mysql -h 127.0.0.1 -u app -papp job_queue < migrations/001_init.sql
```

4. Start API:

```bash
uvicorn app.main:app --reload --port 8000
```

5. Start worker (separate terminal):

```bash
cd backend
python worker.py
```

6. Frontend:

```bash
cd frontend
npm install
npm run dev
```

## DBMS concept mapping

- **ACID + Transactions**
  - Link create and job submit run in transaction scopes.
  - Worker transitions (`queued -> processing -> completed/queued/dead_letter`) are transactional.
- **Isolation levels**
  - API write flows use `READ COMMITTED`.
  - Worker dequeue flow uses `REPEATABLE READ`.
- **Pessimistic locking**
  - Worker claim query uses `FOR UPDATE SKIP LOCKED` to allow safe horizontal worker scaling.
- **Optimistic locking**
  - `version` checked in `UPDATE ... WHERE id=:id AND version=:version` to prevent lost updates.
- **Concurrency controls**
  - Idempotency key unique constraint prevents duplicate submissions.
  - Stuck-job recovery requeues `processing` jobs whose lock timestamp is stale.
- **Caching**
  - Redis cache-aside on link redirect.
- **Rate limiting**
  - Redis `INCR + EXPIRE` for per-user link create and per-IP redirect limits.
- **Async processing**
  - Redirect only enqueues analytics; DB writes happen in worker batch.
- **Partitioning**
  - `click_events` partitioned by date range for large-table lifecycle management.
- **Read replicas (concept)**
  - Redirect reads and analytics reads can be routed to replicas while writes remain on primary.

## API quick map

- `POST /signup`
- `POST /login`
- `POST /links` (JWT)
- `GET /{short_code}` (public redirect)
- `GET /analytics/links/{link_id}` (JWT)
- `POST /jobs` (JWT)
- `GET /jobs/{job_id}` (JWT)
- `GET /healthz`

## Notes for production hardening

- Move secrets to environment/secret manager.
- Add refresh token rotation and token revocation strategy.
- Add structured logs, tracing, and metrics (queue depth, retry counts, p95 redirect latency).
- Add per-route integration tests and load tests.
