# Automated Refund & Fraud Detection Agent

Production-ready service for e-commerce platforms: evaluate refund requests, detect fraud with rule-based + ML logic, approve/reject/escalate, and integrate with payment providers (Stripe, PayPal).

## Why Python (FastAPI)

- **ML ecosystem**: Fraud detection benefits from scikit-learn, pandas, and future model serving; Python dominates here.
- **Async**: FastAPI + asyncpg for non-blocking I/O and high throughput.
- **Validation**: Pydantic gives request/response validation and OpenAPI generation.
- **Maturity**: Celery + Redis is a proven background job stack.

## Features

- **Hybrid fraud engine**: Configurable rule-based rules (from DB) + optional ML probability; weighted risk score 0–100.
- **Thresholds**: 0–30 auto-approve, 31–70 manual review, 71–100 auto-reject.
- **Explainability**: Every decision returns `triggered_rules`, `rule_contributions`, `final_score`, `decision_reason`.
- **Refund workflow**: Submit → pull order/payment/user data → evaluate → approve (trigger refund) / reject / escalate (review task).
- **Admin API**: List/update fraud rules, list refunds, risk distribution, user risk profile.
- **Security**: JWT auth, admin-only endpoints, rate limiting (Redis), audit logging, idempotency for refund creation.
- **Observability**: Structured logging, Prometheus metrics, request ID, error middleware.

## Project structure

```
aifraud/
├── app/
│   ├── main.py              # FastAPI app, middleware, routes
│   ├── config.py            # Settings from env
│   ├── api/
│   │   ├── deps.py          # Auth, DB, rate limit dependencies
│   │   └── v1/              # Refunds, fraud, analytics, users, auth
│   ├── core/                # Security, rate limit, middleware
│   ├── db/                  # Async session, engine
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic request/response
│   ├── services/
│   │   ├── refund_service.py
│   │   ├── audit_service.py
│   │   ├── fraud_engine/    # Rule engine, risk scorer, rules/, ml_interface
│   │   └── payment_providers/
│   └── tasks/               # Celery tasks
├── sql/
│   └── schema.sql           # PostgreSQL schema + seed rules
├── tests/
├── admin/                  # React admin dashboard (Vite + TypeScript)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Setup

For a step-by-step deploy and use guide, see [How to deploy and use the agent](docs/HOW_TO_DEPLOY_AND_USE.md).

### 1. Environment

```bash
cp .env.example .env
# Edit .env: SECRET_KEY, DATABASE_URL, REDIS_URL, optional STRIPE_* / PAYPAL_*
# For production, set LICENSE_KEY (see [How to deploy and use the agent](docs/HOW_TO_DEPLOY_AND_USE.md)).
```

### 2. Database

PostgreSQL 11+ required (trigger syntax uses `EXECUTE FUNCTION`).

```bash
# Create DB and run schema (or use Docker)
createdb aifraud
psql -U postgres -d aifraud -f sql/schema.sql
```

### 3. Run with Docker (recommended)

```bash
docker-compose up -d db redis
docker-compose up api
# Optional: celery worker
docker-compose up celery_worker
```

API: http://localhost:8000  
Docs: http://localhost:8000/docs  
Metrics: http://localhost:8000/metrics  

### 4. Run locally (no Docker)

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
# Ensure PostgreSQL and Redis are running
uvicorn app.main:app --reload
```

### 5. Create admin user (for API access)

Insert a user and hash the password:

```python
from app.core.security import get_password_hash
# In Python shell or a seed script:
# get_password_hash("your-admin-password")
# INSERT INTO users (email, password_hash, full_name, role) VALUES ('admin@example.com', '<hash>', 'Admin', 'admin');
```

Or use a small script:

```bash
python -c "
from app.core.security import get_password_hash
print(get_password_hash('admin123'))
"
# Then: INSERT INTO users (id, email, password_hash, full_name, role) VALUES (gen_random_uuid(), 'admin@example.com', '<paste_hash>', 'Admin', 'admin');
```

## Example API requests (cURL)

### Health

```bash
curl -s http://localhost:8000/health
```

### Login (get JWT)

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'
```

Use the `access_token` from the response in subsequent requests.

### Create refund request (authenticated)

```bash
export TOKEN="<access_token>"
export ORDER_ID="<uuid-of-order>"

curl -s -X POST http://localhost:8000/api/v1/refunds \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"order_id\": \"$ORDER_ID\",
    \"amount_cents\": 5000,
    \"currency\": \"USD\",
    \"reason\": \"defective\",
    \"idempotency_key\": \"refund-$(date +%s)\"
  }"
```

### List refunds (admin)

```bash
curl -s http://localhost:8000/api/v1/refunds \
  -H "Authorization: Bearer $TOKEN"
```

### Get refund by ID (admin)

```bash
curl -s http://localhost:8000/api/v1/refunds/<refund-uuid> \
  -H "Authorization: Bearer $TOKEN"
```

### List fraud rules (admin)

```bash
curl -s http://localhost:8000/api/v1/fraud/rules \
  -H "Authorization: Bearer $TOKEN"
```

### Update fraud rule (admin)

```bash
curl -s -X PUT http://localhost:8000/api/v1/fraud/rules/<rule-uuid> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"is_enabled": false, "weight": 15}'
```

### Risk distribution (admin)

```bash
curl -s "http://localhost:8000/api/v1/analytics/risk-distribution?days=30" \
  -H "Authorization: Bearer $TOKEN"
```

### User risk profile (admin)

```bash
curl -s http://localhost:8000/api/v1/users/<user-uuid>/risk-profile \
  -H "Authorization: Bearer $TOKEN"
```

## Testing

```bash
pip install -r requirements.txt
pytest
# With coverage:
pytest --cov=app --cov-report=term-missing
```

Unit tests cover the risk engine (rules, thresholds, explainability) and the ML interface mock. Integration-style tests use mocks for the refund evaluation flow.

## Database schema (summary)

- **users** – accounts, roles (user/admin/support)
- **orders** – order_number, amount, status, shipping, IP, device
- **payments** – provider (stripe/paypal), provider_payment_id, card fingerprint
- **refund_requests** – idempotency_key, status, decision, risk_score, evaluation_id
- **fraud_rules** – rule_key, config (JSONB), weight, is_enabled, sort_order
- **fraud_evaluations** – decision trace: final_score, triggered_rules, rule_contributions, ml_score
- **chargebacks** – user, order, provider, amount, status
- **audit_logs** – action, resource_type, resource_id, details
- **review_tasks** – for escalated refunds, assigned_to, priority, status

## Fraud rules (default seed)

| Rule key                  | Description                          | Config (e.g. threshold, score) |
|---------------------------|--------------------------------------|---------------------------------|
| high_refund_frequency     | Refunds in last 90 days              | window_days, max_refunds        |
| multiple_cards            | Distinct cards per account           | max_cards                       |
| ip_mismatch               | IP country vs shipping country       | score_if_mismatch               |
| high_value_refund         | Refund amount above threshold        | threshold_cents                 |
| first_time_high_value     | First order high value + refund      | threshold_cents                 |
| chargeback_history        | Prior chargebacks                    | score_per_chargeback            |
| suspicious_geolocation    | VPN/proxy or high-risk country       | vpn_score, high_risk_countries  |

Rules are loaded from the DB and can be toggled/weighted via `PUT /api/v1/fraud/rules/:id`.

## Admin dashboard (React)

A React admin UI is in the `admin/` folder (Vite + TypeScript + React Router).

**Setup:**

```bash
cd admin
cp .env.example .env   # optional: set VITE_API_BASE if API is not on same origin
npm install
npm run dev
```

Open http://localhost:5173. Sign in with an admin user (see [Create admin user](#5-create-admin-user-for-api-access)). The dashboard provides:

- **Refunds** – List and filter refunds; open a refund to see evaluation details (triggered rules, contributions, risk score).
- **Fraud rules** – View and toggle rules on/off (config and weight are loaded from the API).
- **Analytics** – Risk distribution chart (0–30, 31–70, 71–100) for the last 7/30/90 days.
- **User risk profile** – Open a refund → click the User ID link, or go to `/users/<user-uuid>/risk` to see refund count, orders, chargebacks, distinct cards, and risk summary.

API requests from the app use the same origin by default; the Vite dev server proxies `/api` to `http://localhost:8000` (see `admin/vite.config.ts`). For production, set `VITE_API_BASE` to your API URL.

## Optional / bonus

- **Real-time anomaly detection**: Add a streaming consumer (Kafka/Redis Streams) and score events in near real time.
- **Feature flags for rules**: Store rule overrides or A/B flags in DB or Redis and branch in the rule engine.
- **Webhooks**: Add a route for Stripe/PayPal dispute webhooks; create `chargebacks` and optionally re-evaluate user risk.

## License

MIT.
