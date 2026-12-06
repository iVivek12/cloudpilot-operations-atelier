from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db import Base, engine
from app import models  # register ORM models
from app.api.routes import auth, deployments, health, integrations, projects, github, aws_demo, ops_demo
Base.metadata.create_all(bind=engine)  # Local bootstrap only; replace with Alembic migrations for production.
DEMO_EMAIL, DEMO_PASSWORD = "demo@cloudpilot.dev", "CloudPilot#Demo2026"
def seed_demo_user():
    """Ensure the documented demo account exists (development by default; opt in elsewhere with SEED_DEMO_USER=true)."""
    if not settings.should_seed_demo_user: return
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models.user import User
    from app.api.routes.auth import password_hash
    with SessionLocal() as db:
        if not db.scalar(select(User).where(User.email == DEMO_EMAIL)):
            db.add(User(email=DEMO_EMAIL, full_name="Demo Operator", hashed_password=password_hash.hash(DEMO_PASSWORD))); db.commit()
seed_demo_user()
ops_demo.seed_ops_data()
app = FastAPI(title=settings.app_name, version="0.2.0", description="CloudPilot operations platform API")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
prefix = settings.api_v1_prefix
for router in (health.router, auth.router, projects.router, integrations.router, deployments.router, github.router, aws_demo.router, ops_demo.router): app.include_router(router, prefix=prefix)
@app.get("/")
def root(): return {"service": "CloudPilot API", "docs": "/docs", "health": f"{prefix}/health"}
