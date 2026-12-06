# CloudPilot API

## Local setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy .env.example to .env, then:
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

SQLite is the local default. For PostgreSQL set `DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/cloudpilot`.

## Endpoints
- GET `/api/v1/health`
- POST `/api/v1/auth/register`
- POST `/api/v1/auth/login`
- GET `/api/v1/auth/me` (Bearer token)
- GET/POST `/api/v1/projects` (Bearer token)
- GET `/api/v1/integrations` (provider slots explicitly report `not_configured`)
- GET `/api/v1/deployments` (empty until a real provider is integrated)

## Before production
Add Alembic migrations, rate limiting, refresh-token rotation/revocation, managed secrets, audit logging, authorization tests, structured logs, monitoring and backup/restore tests. Never expose provider credentials to the browser.


## Infrastructure demo provider

`GET /api/v1/infrastructure/overview` returns a clearly labelled simulated AWS-style estate for authenticated users. It requires no AWS account, credentials, boto3 package, or outbound AWS calls. All resource, alarm, and cost values are illustrative demo fixtures and must not be represented as live AWS telemetry. A future production AWS provider should replace the fixture provider behind the same response contract and use least-privilege read-only IAM permissions.
