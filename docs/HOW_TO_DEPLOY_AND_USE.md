# How to Deploy and Use the Agent

Step-by-step guide to deploy and use the **Automated Refund & Fraud Detection Agent** — the service that evaluates refund requests, scores fraud risk (rule-based + optional ML), and approves/rejects or escalates for review.

---

## 1. Prerequisites

- **Docker** and **Docker Compose** (recommended path).
- Optional: **Node 18+** and **Python 3.12+** if you run the admin UI or the seed script from the host.

---

## 2. Deploy the Backend

1. Clone the repo and go to the project root:

   ```bash
   cd /path/to/aifraud
   ```

2. Copy environment template (Docker Compose overrides key vars for `api`/`db`/`redis`; you can leave `.env` as-is for local Docker):

   ```bash
   cp .env.example .env
   # Edit .env if needed: SECRET_KEY, optional STRIPE_* / PAYPAL_*
   ```

3. Start the database and Redis, then the API:

   ```bash
   docker compose up -d db redis
   docker compose up -d api
   ```

   Optional: start the Celery worker for background jobs:

   ```bash
   docker compose up -d celery_worker
   ```

4. Verify the API is up:

   - API: http://localhost:8000  
   - Health: http://localhost:8000/health  
   - Docs: http://localhost:8000/docs  

   Example:

   ```bash
   curl -s http://localhost:8000/health
   ```

**Schema:** The DB schema is applied automatically on first run via `sql/schema.sql` in the `db` service’s `docker-entrypoint-initdb.d`. If the Postgres volume already existed before that was configured, apply the schema manually from the project root:

```bash
cat sql/schema.sql | docker compose exec -T db psql -U postgres -d aifraud
```

Or from the host (if you have `psql` and the DB port is exposed):

```bash
psql -U postgres -h localhost -p 5432 -d aifraud -f sql/schema.sql
```

**License:** In production, a valid `LICENSE_KEY` is required when license enforcement is on (default). Set `LICENSE_KEY` to the key provided when you purchase; optionally set `LICENSE_VALIDATION_URL` (for remote validation) or `LICENSE_SECRET` (for local HMAC verification). In development, you can leave `LICENSE_KEY` unset and the check is skipped.

---

## 3. Create an Admin User

Default credentials used in this guide: **email** `admin@example.com`, **password** `admin123`.

### Option A: Insert via Docker (recommended when DB is in Docker)

1. Generate a bcrypt hash for the password:

   ```bash
   docker compose exec api python -c "import bcrypt; print(bcrypt.hashpw(b'admin123', bcrypt.gensalt()).decode())"
   ```

   Copy the output (e.g. `$2b$12$...`).

2. Insert the admin user (replace `<paste_hash>` with the value from step 1):

   ```bash
   docker compose exec db psql -U postgres -d aifraud -c "
   INSERT INTO users (id, email, password_hash, full_name, role, is_active, created_at, updated_at)
   VALUES (
     uuid_generate_v4(),
     'admin@example.com',
     '<paste_hash>',
     'Admin',
     'admin',
     true,
     NOW(),
     NOW()
   );
   "
   ```

### Option B: Run the seed script from the host

Requires a virtualenv with dependencies and a DB reachable at `localhost:5432`:

```bash
python3 -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/aifraud python scripts/seed_admin.py
# Optional: python scripts/seed_admin.py your@email.com yourpassword
```

### Verify login

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'
```

Expect **200** and JSON with `access_token`, `refresh_token`, and `token_type: "bearer"`.

---

## 4. Deploy and Use the Admin UI (Optional)

1. From the project root:

   ```bash
   cd admin
   cp .env.example .env
   npm install
   npm run dev
   ```

2. Open http://localhost:5173 and sign in with the admin credentials (e.g. `admin@example.com` / `admin123`).

3. You can:
   - **Refunds** — List and open refunds; see evaluation details (triggered rules, risk score).
   - **Fraud rules** — View and toggle rules on/off.
   - **Analytics** — Risk distribution (0–30, 31–70, 71–100) for the last 7/30/90 days.
   - **User risk profile** — From a refund or via `/users/<user-uuid>/risk`.

For more API usage, see [API_EXAMPLES.md](API_EXAMPLES.md) or the main [README](../README.md).

---

## 5. Using the Agent via API

1. **Login** to get a JWT:

   ```bash
   curl -s -X POST http://localhost:8000/api/v1/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@example.com","password":"admin123"}'
   ```

   Use the `access_token` from the response in the `Authorization` header for protected endpoints.

2. **Example: list refunds**

   ```bash
   export TOKEN="<access_token>"
   curl -s http://localhost:8000/api/v1/refunds \
     -H "Authorization: Bearer $TOKEN"
   ```

3. **Example: list fraud rules**

   ```bash
   curl -s http://localhost:8000/api/v1/fraud/rules \
     -H "Authorization: Bearer $TOKEN"
   ```

Full set of cURL examples: [docs/API_EXAMPLES.md](API_EXAMPLES.md).

---

## 6. Troubleshooting

| Issue | What to do |
|-------|------------|
| **Login returns 500** | Check API logs: `docker compose logs api --tail 80`. Common causes: (1) SQLAlchemy relationship errors — should be fixed in code; (2) passlib/bcrypt — ensure `bcrypt<4.0.0` in `requirements.txt` and rebuild the API image; (3) DB unreachable or schema missing — ensure `db` is healthy and schema is applied (see “Schema” in section 2). |
| **Login returns 401** | No admin user or wrong password. Repeat section 3 (Create an admin user) and verify with the curl login command. |
| **Admin UI cannot reach API** | API must be on port 8000. The Vite dev server proxies `/api` to `http://localhost:8000` (`admin/vite.config.ts`). If the API is elsewhere, set `VITE_API_BASE` in `admin/.env`. |

---

## 7. Next Steps

- **Features and schema:** [README](../README.md) — project structure, fraud rules, schema summary.
- **API examples:** [API_EXAMPLES.md](API_EXAMPLES.md) — auth, refunds, fraud rules, analytics, user risk.
- **Production:** Set a strong `SECRET_KEY`, use a dedicated DB and Redis, and restrict CORS and network access as needed; see README for config options.
