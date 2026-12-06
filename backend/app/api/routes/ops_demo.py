"""Simulated operations modules: Kubernetes, containers, observability, incidents,
AI investigation, Terraform review, releases and activity.

Everything here is clearly demo data. Nothing connects to a real cluster, registry,
LLM or Terraform backend, and nothing is ever executed. Mutable records
(incidents, releases, Terraform review decisions, activity) are stored in the
database and survive backend restarts. They are workspace-wide, not per-user.
"""
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.api.deps import current_user
from app.db import SessionLocal, get_db
from app.models.ops import ActivityEvent, Incident, Release, TerraformPlan
from app.models.user import User

router = APIRouter(tags=["Operations (demo)"], dependencies=[Depends(current_user)])


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------- activity feed
def log_activity(db: Session, event: str, actor: str, system: str, outcome: str = "Healthy") -> None:
    db.add(ActivityEvent(event=event, actor=actor, system=system, outcome=outcome))
    db.commit()


def _activity_dict(a: ActivityEvent) -> dict:
    return {"id": f"act-{a.seq:04d}", "event": a.event, "actor": a.actor, "system": a.system, "time": a.time.isoformat(), "outcome": a.outcome}


@router.get("/activity")
def activity(db: Session = Depends(get_db)):
    rows = db.scalars(select(ActivityEvent).order_by(ActivityEvent.time.desc(), ActivityEvent.seq.desc()).limit(100))
    return [_activity_dict(a) for a in rows]


# ------------------------------------------------------------------ kubernetes
NODES = [
    {"name": "ip-10-0-1-21", "zone": "us-east-1a", "cpu_percent": 54, "memory_percent": 61, "pods": 46, "state": "Ready"},
    {"name": "ip-10-0-1-22", "zone": "us-east-1b", "cpu_percent": 68, "memory_percent": 66, "pods": 52, "state": "Ready"},
    {"name": "ip-10-0-2-14", "zone": "us-east-1c", "cpu_percent": 89, "memory_percent": 84, "pods": 51, "state": "Degraded"},
    {"name": "ip-10-0-2-16", "zone": "us-east-1a", "cpu_percent": 42, "memory_percent": 48, "pods": 35, "state": "Ready"},
]
PODS = [
    {"name": "api-deployment-7d8f", "namespace": "production", "ready": "3/3", "cpu": "42m", "memory": "380Mi", "restarts": 0, "state": "Healthy"},
    {"name": "payments-6b2a", "namespace": "production", "ready": "2/2", "cpu": "28m", "memory": "240Mi", "restarts": 0, "state": "Healthy"},
    {"name": "orders-worker-2", "namespace": "production", "ready": "1/2", "cpu": "890m", "memory": "1.8Gi", "restarts": 4, "state": "Watch"},
    {"name": "catalog-api-55c1", "namespace": "production", "ready": "0/2", "cpu": "-", "memory": "-", "restarts": 2, "state": "Failed"},
    {"name": "identity-7f91", "namespace": "production", "ready": "2/2", "cpu": "18m", "memory": "190Mi", "restarts": 0, "state": "Healthy"},
    {"name": "prometheus-0", "namespace": "monitoring", "ready": "1/1", "cpu": "120m", "memory": "900Mi", "restarts": 0, "state": "Healthy"},
]
NAMESPACES = [{"name": "production", "pods": 84}, {"name": "staging", "pods": 58}, {"name": "monitoring", "pods": 24}, {"name": "data", "pods": 18}]
K8S_EVENTS = [
    {"time": "17:38", "type": "Warning", "reason": "BackOff", "object": "pod/catalog-api-55c1", "message": "Back-off restarting failed container"},
    {"time": "17:31", "type": "Warning", "reason": "NodePressure", "object": "node/ip-10-0-2-14", "message": "CPU sustained above 85%"},
    {"time": "17:12", "type": "Normal", "reason": "ScalingReplicaSet", "object": "deployment/api-deployment", "message": "Scaled up replica set to 3"},
]


@router.get("/kubernetes/overview")
def kubernetes_overview():
    return {"provider": "demo", "cluster": {"name": "prod-demo-cluster", "version": "v1.31.2", "status": "Degraded", "ready_nodes": 3, "total_nodes": 4,
            "running_pods": 184, "namespaces": len(NAMESPACES), "restarts_24h": sum(p["restarts"] for p in PODS)},
            "nodes": NODES, "namespaces": NAMESPACES, "pods": PODS, "events": K8S_EVENTS}


# ------------------------------------------------------------------ containers
CONTAINERS = [
    {"name": "api-gateway", "image": "nginx:1.27", "host": "ip-10-0-1-21", "cpu": "18%", "memory": "240 MB", "state": "Healthy"},
    {"name": "payments-api", "image": "acme/payments:2.8.1", "host": "ip-10-0-1-22", "cpu": "32%", "memory": "480 MB", "state": "Healthy"},
    {"name": "orders-worker", "image": "acme/orders:2.4.6", "host": "ip-10-0-2-14", "cpu": "88%", "memory": "1.8 GB", "state": "Watch"},
    {"name": "catalog-api", "image": "acme/catalog:3.2.0", "host": "ip-10-0-2-16", "cpu": "-", "memory": "-", "state": "Failed"},
]
FINDINGS = [
    {"image": "acme/catalog:3.2.0", "cve": "CVE-2025-1001", "severity": "Critical", "package": "openssl 3.0.2", "fixed_in": "3.0.15"},
    {"image": "acme/catalog:3.2.0", "cve": "CVE-2025-1187", "severity": "High", "package": "libxml2 2.9.13", "fixed_in": "2.9.14"},
    {"image": "acme/catalog:3.2.0", "cve": "CVE-2025-0942", "severity": "High", "package": "zlib 1.2.11", "fixed_in": "1.3.1"},
    {"image": "acme/orders:2.4.6", "cve": "CVE-2024-8821", "severity": "Medium", "package": "curl 7.81", "fixed_in": "8.5.0"},
]


@router.get("/containers")
def containers():
    return {"provider": "demo", "summary": {"active": 86, "running": 82, "stopped": 4, "images": 142, "findings": len(FINDINGS), "scan_coverage": 98.2},
            "containers": CONTAINERS, "findings": FINDINGS}


# ---------------------------------------------------------------- observability
SERVICES = [
    {"service": "API Gateway", "uptime": 99.99, "p95_ms": 82, "error_rate": 0.1, "slo": 99.9, "state": "Optimal"},
    {"service": "Payments Core", "uptime": 99.95, "p95_ms": 124, "error_rate": 0.2, "slo": 99.9, "state": "Optimal"},
    {"service": "Orders Cluster", "uptime": 98.72, "p95_ms": 186, "error_rate": 1.4, "slo": 99.5, "state": "Watch"},
    {"service": "Identity Service", "uptime": 99.99, "p95_ms": 45, "error_rate": 0.05, "slo": 99.9, "state": "Optimal"},
    {"service": "Notification Worker", "uptime": 99.90, "p95_ms": 91, "error_rate": 0.3, "slo": 99.5, "state": "Optimal"},
]
LOGS = [
    {"time": "17:39:12Z", "level": "INFO", "service": "api-gateway", "message": "request completed status=200 duration=82ms"},
    {"time": "17:39:11Z", "level": "INFO", "service": "payments-service", "message": "healthcheck=passing"},
    {"time": "17:39:08Z", "level": "WARN", "service": "orders-worker-02", "message": "cpu_usage=89 threshold=85"},
    {"time": "17:39:05Z", "level": "INFO", "service": "identity-service", "message": "token_validation=success"},
    {"time": "17:38:57Z", "level": "ERROR", "service": "catalog-api", "message": "deployment healthcheck timeout"},
]


def _series(seed: int, base: int, n: int = 13) -> list[int]:
    wobble = [-9, -4, 2, 7, 1, -6, 3, 9, 4, -2, 6, 11, 8]
    return [max(8, min(95, base + wobble[(i + seed) % len(wobble)] + i // 2)) for i in range(n)]


TIMESERIES = {
    "24 hours": {"labels": ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00", "NOW"], "cpu": _series(0, 42), "memory": _series(3, 55)},
    "7 days": {"labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "cpu": _series(5, 46), "memory": _series(8, 58)},
    "30 days": {"labels": ["W1", "W1.5", "W2", "W2.5", "W3", "W3.5", "NOW"], "cpu": _series(2, 50), "memory": _series(6, 60)},
}


@router.get("/observability/overview")
def observability_overview():
    return {"provider": "demo", "summary": {"throughput_rps": 2800, "p95_ms": 186, "error_rate": 0.42, "uptime_30d": 99.96}, "services": SERVICES, "logs": LOGS, "timeseries": TIMESERIES}


# ------------------------------------------------------------------- incidents
INCIDENT_SEED = [
    {"id": "INC-2048", "title": "Catalog Engine deployment failure", "severity": "Critical", "status": "Open", "assignee": None, "service": "Catalog Engine",
     "summary": "Image assurance found one critical and two high-severity findings. Production remains on the previous stable release."},
    {"id": "INC-2047", "title": "Elevated CPU · orders-worker-02", "severity": "High", "status": "Open", "assignee": None, "service": "Orders Worker",
     "summary": "CPU sustained above 85% for ten minutes. Queue depth is increasing."},
    {"id": "INC-2046", "title": "Memory pressure · staging node pool", "severity": "High", "status": "Open", "assignee": None, "service": "Staging",
     "summary": "Memory utilization reached 82%. No customer impact detected."},
    {"id": "INC-2045", "title": "Slow queries · analytics-staging-db", "severity": "Medium", "status": "Open", "assignee": None, "service": "Analytics",
     "summary": "Query latency regressed after the maintenance window."},
]


class IncidentPatch(BaseModel):
    status: Literal["Open", "Acknowledged", "Resolved"] | None = None
    assignee: str | None = Field(default=None, max_length=80)


def _inc_dict(i: Incident) -> dict:
    return {"id": i.id, "title": i.title, "severity": i.severity, "status": i.status, "assignee": i.assignee, "service": i.service, "summary": i.summary}


@router.get("/incidents")
def list_incidents(db: Session = Depends(get_db)):
    return [_inc_dict(i) for i in db.scalars(select(Incident).order_by(Incident.id.desc()))]


@router.patch("/incidents/{incident_id}")
def update_incident(incident_id: str, payload: IncidentPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    inc = db.get(Incident, incident_id)
    if not inc:
        raise HTTPException(404, "Incident not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("status"):
        inc.status = changes["status"]
    if "assignee" in changes:
        inc.assignee = (changes["assignee"] or "").strip() or None
    db.commit()
    if changes.get("status"):
        log_activity(db, f"Incident {changes['status'].lower()}: {incident_id}", user.full_name, inc.service, "Healthy" if changes["status"] == "Resolved" else "Watch")
    if "assignee" in changes:
        log_activity(db, f"Incident {incident_id} assigned to {inc.assignee or 'nobody'}", user.full_name, inc.service, "Healthy")
    return _inc_dict(inc)


# ---------------------------------------------------------------- AI copilot
class InvestigateRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


@router.post("/ai/investigate")
def investigate(payload: InvestigateRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = payload.question.lower()
    if "catalog" in q:
        out = ("The Catalog Engine release was stopped at the image assurance gate.",
               ["acme/catalog:3.2.0 has 1 critical (CVE-2025-1001) and 2 high findings", "catalog-api-55c1 is 0/2 ready with 2 restarts", "ERROR 17:38:57Z catalog-api deployment healthcheck timeout"],
               ["Keep the last known-good release serving traffic", "Patch the base image (openssl 3.0.15+)", "Rebuild and rerun the scan before approval"])
    elif "cpu" in q or "orders" in q:
        out = ("orders-worker-02 is above its 85% CPU threshold.",
               ["Node ip-10-0-2-14 CPU 89%, memory 84%", "orders-worker-2 has 4 restarts and 1/2 ready", "WARN 17:39:08Z cpu_usage=89 threshold=85"],
               ["Correlate queue depth and retry volume", "Validate memory headroom and cost before scaling", "Review the INC-2047 timeline"])
    elif "cost" in q:
        out = ("Spend is dominated by RDS and EC2.",
               ["RDS databases are about 54% of the monthly run rate", "staging-api-node-01 is stopped but still billed for attached storage"],
               ["Right-size analytics-staging-db", "Review reserved capacity for steady EC2 nodes"])
    else:
        out = ("Overall health is acceptable with three items needing attention.",
               ["Open incidents: " + str(db.query(Incident).filter(Incident.status != "Resolved").count()), "Orders Cluster uptime 98.72% is below its SLO"],
               ["Correlate recent deployments with service metrics and logs", "Collect evidence before any remediation"])
    log_activity(db, "AI investigation requested", user.full_name, "AI Copilot", "Healthy")
    return {"mode": "demo", "question": payload.question, "finding": out[0], "evidence": out[1], "next_steps": out[2],
            "disclaimer": "Simulated, rule-based analysis. Advisory only; no commands are executed."}


# ------------------------------------------------------------------- terraform
PLAN_SEED = {"id": "plan-0042", "workspace": "production", "add": 4, "change": 7, "destroy": 1, "cost_delta_usd": 124.60, "decision": "Pending", "decided_by": None,
        "output": ["Terraform v1.9.8", "Initializing modules...", "✓ module.vpc initialized", "✓ module.eks initialized", "~ aws_instance.api_worker updated",
                   "+ cloudwatch alarm created", "- aws_instance.legacy_batch destroyed", "Plan: 4 to add, 7 to change, 1 to destroy."]}
NOTE = "Review records only. terraform apply is never executed."


class Decision(BaseModel):
    decision: Literal["Approved", "Rejected"]


def _plan_dict(p: TerraformPlan) -> dict:
    return {"id": p.id, "workspace": p.workspace, "add": p.add, "change": p.change, "destroy": p.destroy, "cost_delta_usd": p.cost_delta_usd,
            "decision": p.decision, "decided_by": p.decided_by, "output": p.output.split("\n"), "note": NOTE}


def _plan(db: Session) -> TerraformPlan:
    plan = db.scalar(select(TerraformPlan).order_by(TerraformPlan.id.desc()))
    if not plan:
        raise HTTPException(404, "No Terraform plan available")
    return plan


@router.get("/terraform/plan")
def get_plan(db: Session = Depends(get_db)):
    return _plan_dict(_plan(db))


@router.post("/terraform/plan/decision")
def decide_plan(payload: Decision, user: User = Depends(current_user), db: Session = Depends(get_db)):
    plan = _plan(db)
    plan.decision, plan.decided_by = payload.decision, user.full_name
    db.commit()
    log_activity(db, f"Terraform plan {payload.decision.lower()} (apply not executed)", user.full_name, "Terraform", "Healthy" if payload.decision == "Approved" else "Failed")
    return _plan_dict(plan)


@router.post("/terraform/plan/reset")
def reset_plan(user: User = Depends(current_user), db: Session = Depends(get_db)):
    plan = _plan(db)
    plan.decision, plan.decided_by = "Pending", None
    db.commit()
    log_activity(db, "Terraform plan review reopened", user.full_name, "Terraform", "Watch")
    return _plan_dict(plan)


# -------------------------------------------------------------------- releases
RELEASE_SEED = [
    {"id": "rel-004", "service": "Payments API", "version": "v2.8.1", "environment": "Production", "released_by": "release-bot", "time": "2026-11-21T16:42:00+00:00", "status": "Healthy"},
    {"id": "rel-003", "service": "Identity Core", "version": "v1.14.0", "environment": "Production", "released_by": "release-bot", "time": "2026-11-21T15:28:00+00:00", "status": "Healthy"},
    {"id": "rel-002", "service": "Catalog Engine", "version": "v3.2.0", "environment": "Production", "released_by": "release-bot", "time": "2026-11-21T15:10:00+00:00", "status": "Failed"},
    {"id": "rel-001", "service": "Orders Worker", "version": "v2.4.6", "environment": "Staging", "released_by": "release-bot", "time": "2026-11-21T14:55:00+00:00", "status": "Healthy"},
]


class ReleaseCreate(BaseModel):
    service: Literal["Payments API", "Catalog Engine", "Identity Core", "Orders Worker"]
    version: str = Field(pattern=r"^v?\d+\.\d+\.\d+(-[\w.]+)?$", max_length=40)
    environment: Literal["Development", "Staging", "Production"]


def _rel_dict(r: Release) -> dict:
    return {"id": f"rel-{r.seq:03d}", "service": r.service, "version": r.version, "environment": r.environment, "released_by": r.released_by, "time": r.time.isoformat(), "status": r.status}


@router.get("/releases")
def list_releases(db: Session = Depends(get_db)):
    return [_rel_dict(r) for r in db.scalars(select(Release).order_by(Release.time.desc(), Release.seq.desc()))]


@router.post("/releases", status_code=201)
def create_release(payload: ReleaseCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    version = payload.version if payload.version.startswith("v") else "v" + payload.version
    rel = Release(service=payload.service, version=version, environment=payload.environment, released_by=user.full_name, status="Queued")
    db.add(rel); db.commit(); db.refresh(rel)
    log_activity(db, f"Release recorded: {rel.service} {version}", user.full_name, payload.environment, "Healthy")
    return _rel_dict(rel)


class ReleasePatch(BaseModel):
    status: Literal["Queued", "Deploying", "Healthy", "Failed"]


@router.patch("/releases/{release_id}")
def update_release(release_id: str, payload: ReleasePatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        seq = int(release_id.removeprefix("rel-"))
    except ValueError:
        raise HTTPException(404, "Release not found")
    rel = db.get(Release, seq)
    if not rel:
        raise HTTPException(404, "Release not found")
    rel.status = payload.status
    db.commit()
    log_activity(db, f"Release {rel.service} {rel.version} marked {payload.status}", user.full_name, rel.environment, {"Healthy": "Healthy", "Failed": "Failed"}.get(payload.status, "Watch"))
    return _rel_dict(rel)


# ------------------------------------------------------------------------ seed
def seed_ops_data() -> None:
    """Insert starter records once. Existing rows are never overwritten, so user changes persist."""
    with SessionLocal() as db:
        if not db.scalar(select(Incident.id).limit(1)):
            db.add_all(Incident(**i) for i in INCIDENT_SEED)
        if not db.scalar(select(TerraformPlan.id).limit(1)):
            p = dict(PLAN_SEED); p["output"] = "\n".join(p["output"])
            db.add(TerraformPlan(**p))
        if not db.scalar(select(Release.seq).limit(1)):
            for r in sorted(RELEASE_SEED, key=lambda x: x["time"]):
                db.add(Release(service=r["service"], version=r["version"], environment=r["environment"], released_by=r["released_by"], time=datetime.fromisoformat(r["time"]), status=r["status"]))
        if not db.scalar(select(ActivityEvent.seq).limit(1)):
            for ev in [("CPU threshold exceeded", "monitoring", "Orders Worker", "Watch"), ("Image scan blocked release", "security-gate", "Catalog Engine", "Failed"),
                       ("Deployment initiated", "release-bot", "Identity Core", "Healthy"), ("Pipeline completed", "ci-bot", "Payments API", "Healthy")]:
                db.add(ActivityEvent(event=ev[0], actor=ev[1], system=ev[2], outcome=ev[3]))
        db.commit()
