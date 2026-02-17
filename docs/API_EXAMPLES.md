# Example API Requests (cURL)

Base URL: `http://localhost:8000`  
API prefix: `/api/v1`

## Health & Info

```bash
# Health check
curl -s http://localhost:8000/health

# Root
curl -s http://localhost:8000/
```

## Auth

```bash
# Login
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'

# Response: {"access_token":"...", "refresh_token":"...", "token_type":"bearer"}

# Refresh token
curl -s -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh_token>"}'

# Me (current user)
curl -s http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer <access_token>"
```

## Users (Admin)

Admins can create and list users. Use an admin Bearer token.

```bash
export TOKEN="<admin_access_token>"

# List users
curl -s http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer $TOKEN"

# Create user (email, password, full_name, role: user|admin|support)
curl -s -X POST http://localhost:8000/api/v1/users \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "secure-password",
    "full_name": "New User",
    "role": "user"
  }'
# Response: 201 with user id, email, full_name, role, is_active (no password)
```

## Refunds

```bash
export TOKEN="<access_token>"
export ORDER_ID="<order-uuid>"

# Create refund (idempotency key optional)
curl -s -X POST http://localhost:8000/api/v1/refunds \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"order_id\": \"$ORDER_ID\",
    \"amount_cents\": 5000,
    \"currency\": \"USD\",
    \"reason\": \"defective\",
    \"reason_detail\": \"Item arrived broken\",
    \"idempotency_key\": \"refund-unique-key-123\"
  }"

# List refunds (admin)
curl -s "http://localhost:8000/api/v1/refunds?skip=0&limit=20" \
  -H "Authorization: Bearer $TOKEN"

# List refunds by status
curl -s "http://localhost:8000/api/v1/refunds?status=escalated" \
  -H "Authorization: Bearer $TOKEN"

# Get refund by ID (admin, includes evaluation)
curl -s http://localhost:8000/api/v1/refunds/<refund-uuid> \
  -H "Authorization: Bearer $TOKEN"
```

## Fraud Rules (Admin)

```bash
# List all rules
curl -s http://localhost:8000/api/v1/fraud/rules \
  -H "Authorization: Bearer $TOKEN"

# Update rule (enable/disable, weight, config)
curl -s -X PUT http://localhost:8000/api/v1/fraud/rules/<rule-uuid> \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "is_enabled": true,
    "weight": 20,
    "config": {"threshold_cents": 60000, "score_contribution": 25}
  }'
```

## Analytics (Admin)

```bash
# Risk distribution (last 30 days)
curl -s "http://localhost:8000/api/v1/analytics/risk-distribution?days=30" \
  -H "Authorization: Bearer $TOKEN"

# User risk profile
curl -s http://localhost:8000/api/v1/users/<user-uuid>/risk-profile \
  -H "Authorization: Bearer $TOKEN"
```

## Metrics (Prometheus)

```bash
curl -s http://localhost:8000/metrics
```
