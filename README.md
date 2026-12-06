# CloudPilot — Operations Atelier

## Stack
- Frontend: React + TypeScript + Vite
- API: FastAPI + SQLAlchemy
- Database: SQLite for local development; PostgreSQL-ready
- Authentication: Argon2 password hashing + JWT access tokens

## Run frontend
```bash
npm install
cp .env.example .env
npm run dev
```
Frontend: http://localhost:5173

## Run API in a second terminal
```bash
cd backend
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

`src/lib/api.ts` is the typed frontend API client; `src/lib/types.ts` contains shared response contracts. Set `VITE_API_URL` to the API base URL. The existing dashboard screens are still being migrated from prototype state to API-backed state. Treat the old sample telemetry as illustrative, not live infrastructure data.

No cloud, CI/CD, Kubernetes, Terraform, monitoring or LLM provider is assumed to be connected. Integration slots report `not_configured`; deployment history is empty until a real deployment provider and approval policy exist. The next milestone is to connect auth/session state and project views to these API endpoints, then deliver the first provider integration end-to-end.


## React authentication integration
Login and registration use the FastAPI auth endpoints. After authentication, the frontend validates the session with `/auth/me` and loads projects from `/projects`. The access token is held in `sessionStorage` for this local MVP and cleared on sign out. The profile panel displays API-backed account details. The left navigation rail has its own vertical scrollbar so long navigation lists remain accessible independently of the main page.

## First live provider integration: GitHub
The Pipelines screen now reads repositories and GitHub Actions workflow runs from GitHub's REST API through the FastAPI backend. Configure a fine-grained GitHub personal access token in `backend/.env` as `GITHUB_TOKEN`. Grant read-only access to repository metadata and Actions. Restart the backend after saving `.env`. The token is only used server-side and is never returned to React. This integration is read-only; triggering workflows and deployment execution are intentionally not enabled yet.


### Infrastructure demo mode

The Infrastructure page now uses the authenticated FastAPI endpoint `/api/v1/infrastructure/overview`. It displays a clearly labelled simulated AWS environment (EC2, S3, RDS, VPC, alarms, and estimated costs). No AWS account or credentials are required. This is demo data, not a live AWS connection.

## AWS infrastructure lab (demo mode)

The Infrastructure workspace now includes:

- Clickable EC2, S3, RDS and VPC inventory rows with a right-side resource inspector.
- Per-resource simulated CPU, memory, disk and network telemetry.
- Simulated CloudWatch-style alert rules. Rules can be created, opened by clicking the row, edited (name, resource, metric, above/below condition, threshold, severity and enabled state), paused/resumed, and deleted.
- Alert rules are stored in the local SQL database and scoped to the signed-in user. They survive backend restarts. Existing users receive the two starter rules once; deleting them does not cause them to be recreated.
- Cost explorer with working 7-day, 30-day and 90-day illustrative service breakdowns and timeline filters. The `range` query parameter no longer shadows Python's built-in `range()` function.
- AWS connection readiness panel describing the recommended read-only cross-account IAM role approach.

### AWS demo API

All endpoints require the existing CloudPilot bearer token:

- `GET /api/v1/infrastructure/overview`
- `GET /api/v1/infrastructure/resources/{resource_id}/metrics`
- `GET /api/v1/infrastructure/alerts`
- `POST /api/v1/infrastructure/alerts`
- `PATCH /api/v1/infrastructure/alerts/{alert_id}`
- `DELETE /api/v1/infrastructure/alerts/{alert_id}`
- `GET /api/v1/infrastructure/costs?range=7d|30d|90d`
- `GET /api/v1/infrastructure/connection/status`

**Important:** this is an offline simulation. No AWS SDK is used, no AWS credentials are collected, and no live CloudWatch or Cost Explorer requests are made. The cost and telemetry values are illustrative. For a production connection, use cross-account IAM role assumption with an external ID and narrowly scoped read-only policies; do not store long-lived AWS access keys in the browser or commit them to source control.


## Operations modules (demo providers)

Kubernetes, Containers, Observability, AI Copilot, Terraform review, Incidents, Releases and Activity are served by `backend/app/api/routes/ops_demo.py`. Cluster, container, telemetry and AI data are **simulated**; no live cluster, registry, Prometheus or LLM is connected, and nothing is executed (Terraform records review decisions only; it never runs `apply`). Incidents, releases, the Terraform review decision and the activity feed are stored in the database and **persist across backend restarts**. They are workspace-wide rather than per-user, and role-based access control is not yet implemented.

**Demo login (development only):** `demo@cloudpilot.dev` / `CloudPilot#Demo2026`, created automatically when `APP_ENV=development`.
