from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.alert_rule import AlertRule, AlertInitialization
from app.api.deps import current_user
from app.models.user import User

router = APIRouter(prefix="/infrastructure", tags=["Infrastructure"])

# Explicitly simulated fixtures. No AWS SDK, account, credentials, or network calls are used.
RESOURCES = [
    {"id": "i-0a12bc34de56f7890", "name": "prod-api-node-01", "type": "EC2", "region": "us-east-1", "state": "Running", "cpu_percent": 42, "monthly_cost_usd": 74},
    {"id": "i-0b23cd45ef67a8901", "name": "prod-api-node-02", "type": "EC2", "region": "us-east-1", "state": "Running", "cpu_percent": 68, "monthly_cost_usd": 74},
    {"id": "i-0c34de56fa78b9012", "name": "orders-worker-02", "type": "EC2", "region": "us-west-2", "state": "Attention", "cpu_percent": 89, "monthly_cost_usd": 112},
    {"id": "i-0d45ef67ab89c0123", "name": "staging-api-node-01", "type": "EC2", "region": "ap-south-1", "state": "Stopped", "cpu_percent": 0, "monthly_cost_usd": 18},
    {"id": "bucket-001", "name": "cloudpilot-prod-assets", "type": "S3", "region": "us-east-1", "state": "Available", "cpu_percent": None, "monthly_cost_usd": 38},
    {"id": "bucket-002", "name": "cloudpilot-logs-archive", "type": "S3", "region": "us-west-2", "state": "Available", "cpu_percent": None, "monthly_cost_usd": 26},
    {"id": "bucket-003", "name": "cloudpilot-backups", "type": "S3", "region": "ap-south-1", "state": "Available", "cpu_percent": None, "monthly_cost_usd": 19},
    {"id": "db-01", "name": "orders-primary-db", "type": "RDS", "region": "us-east-1", "state": "Available", "cpu_percent": 56, "monthly_cost_usd": 186},
    {"id": "db-02", "name": "identity-replica-db", "type": "RDS", "region": "us-west-2", "state": "Available", "cpu_percent": 31, "monthly_cost_usd": 142},
    {"id": "db-03", "name": "analytics-staging-db", "type": "RDS", "region": "ap-south-1", "state": "Maintenance", "cpu_percent": 17, "monthly_cost_usd": 96},
    {"id": "vpc-0a12bc34", "name": "production-vpc", "type": "VPC", "region": "us-east-1", "state": "Available", "cpu_percent": None, "monthly_cost_usd": 0},
    {"id": "vpc-0b23cd45", "name": "analytics-vpc", "type": "VPC", "region": "ap-south-1", "state": "Available", "cpu_percent": None, "monthly_cost_usd": 0},
]

@router.get("/overview")
def infrastructure_overview(user: User = Depends(current_user)):
    return {
        "provider": "demo",
        "account_label": "CloudPilot Demo Account",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "regions": ["ap-south-1", "us-east-1", "us-west-2"],
        "summary": {"ec2_instances": 4, "running_instances": 3, "stopped_instances": 1, "s3_buckets": 3, "storage_tb": 12.4, "rds_databases": 3, "available_databases": 2, "monthly_cost_usd": 785, "cost_change": "+4.1%"},
        "resources": RESOURCES,
        "alarms": [
            {"id": "alarm-001", "severity": "Critical", "title": "Elevated worker CPU utilization", "resource": "orders-worker-02", "metric": "CPU", "current_value": "89%", "threshold": "85%"},
            {"id": "alarm-002", "severity": "Warning", "title": "Database maintenance window", "resource": "analytics-staging-db", "metric": "Status", "current_value": "Maintenance", "threshold": "Available"},
            {"id": "alarm-003", "severity": "Warning", "title": "Stopped staging instance", "resource": "staging-api-node-01", "metric": "Instance state", "current_value": "Stopped", "threshold": "Running"},
        ],
        "cost_breakdown": [
            {"service": "EC2 compute", "amount_usd": 278},
            {"service": "RDS databases", "amount_usd": 424},
            {"service": "S3 storage", "amount_usd": 83},
        ],
    }


class AlertInput(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    resource_id: str
    metric: Literal["cpu", "memory", "disk"]
    operator: Literal["gt", "lt"] = "gt"
    threshold: float = Field(ge=0, le=100)
    severity: Literal["Warning", "Critical"] = "Warning"
    enabled: bool = True

class AlertPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    resource_id: str | None = None
    metric: Literal["cpu", "memory", "disk"] | None = None
    operator: Literal["gt", "lt"] | None = None
    threshold: float | None = Field(default=None, ge=0, le=100)
    severity: Literal["Warning", "Critical"] | None = None
    enabled: bool | None = None

def _alert_dict(rule: AlertRule):
    resource = next((r for r in RESOURCES if r["id"] == rule.resource_id), None)
    metric_values = {"cpu": (resource or {}).get("cpu_percent") or 0, "memory": 63, "disk": 60}
    return {"id": rule.public_id, "name": rule.name, "resource_id": rule.resource_id,
            "metric": rule.metric, "operator": rule.operator, "threshold": rule.threshold,
            "severity": rule.severity, "enabled": rule.enabled,
            "current_value": metric_values.get(rule.metric, 0)}

def _seed_user_alerts(db: Session, user: User):
    initialized = db.get(AlertInitialization, user.id)
    if initialized:
        return
    defaults = [
        ("Worker CPU high", "i-0c34de56fa78b9012", "cpu", 85, "Critical"),
        ("API memory pressure", "i-0a12bc34de56f7890", "memory", 80, "Warning"),
    ]
    db.add(AlertInitialization(owner_id=user.id))
    for name, resource_id, metric, threshold, severity in defaults:
        db.add(AlertRule(public_id=f"rule-{uuid4().hex[:12]}", owner_id=user.id,
                         name=name, resource_id=resource_id, metric=metric,
                         operator="gt", threshold=threshold, severity=severity, enabled=True))
    db.commit()

@router.get("/resources/{resource_id}/metrics")
def resource_metrics(resource_id: str, user: User = Depends(current_user)):
    resource = next((r for r in RESOURCES if r["id"] == resource_id), None)
    if not resource: raise HTTPException(status_code=404, detail="Resource not found")
    base = resource.get("cpu_percent") or 28
    return [{"time": f"{(i*2):02d}:00", "cpu": max(4, min(98, round(base + [ -9,-4,2,7,1,-5,4,0,8,-3,2,5][i]))), "memory": max(20, min(95, round(48 + [0,3,5,2,8,4,1,7,3,6,2,5][i]))), "disk": max(20, min(95, round(52 + [0,1,2,2,3,4,4,5,6,6,7,8][i]))), "network_in": round(18 + (i*7)%31, 1), "network_out": round(12 + (i*5)%24, 1)} for i in range(12)]

@router.get("/alerts")
def list_alerts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _seed_user_alerts(db, user)
    rules = db.query(AlertRule).filter(AlertRule.owner_id == user.id).order_by(AlertRule.created_at.desc()).all()
    return [_alert_dict(rule) for rule in rules]

@router.post("/alerts")
def create_alert(payload: AlertInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not any(r["id"] == payload.resource_id for r in RESOURCES):
        raise HTTPException(status_code=404, detail="Resource not found")
    rule = AlertRule(public_id=f"rule-{uuid4().hex[:12]}", owner_id=user.id, **payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _alert_dict(rule)

@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: str, payload: AlertPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rule = db.query(AlertRule).filter(AlertRule.public_id == alert_id, AlertRule.owner_id == user.id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    changes = payload.model_dump(exclude_unset=True)
    if "resource_id" in changes and not any(r["id"] == changes["resource_id"] for r in RESOURCES):
        raise HTTPException(status_code=404, detail="Resource not found")
    for key, value in changes.items():
        if value is not None:
            setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return _alert_dict(rule)

@router.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rule = db.query(AlertRule).filter(AlertRule.public_id == alert_id, AlertRule.owner_id == user.id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    db.delete(rule)
    db.commit()
    return None

@router.get("/costs")
def infrastructure_costs(date_range: Literal["7d", "30d", "90d"] = Query("30d", alias="range"), user: User = Depends(current_user)):
    count = {"7d": 7, "30d": 10, "90d": 12}[date_range]
    points = []
    for i in range(count):
        factor = 0.82 + ((i * 7) % 13) / 35
        ec2, rds, s3, other = round(278*factor, 2), round(424*factor, 2), round(83*factor, 2), round(46*factor, 2)
        points.append({"period": (f"Day {i+1}" if date_range == "7d" else f"W{i+1}" if date_range == "30d" else f"P{i+1}"), "ec2": ec2, "rds": rds, "s3": s3, "other": other, "total": round(ec2+rds+s3+other, 2)})
    latest = points[-1]
    services = [{"service": "EC2 compute", "amount_usd": latest["ec2"]}, {"service": "RDS databases", "amount_usd": latest["rds"]}, {"service": "S3 storage", "amount_usd": latest["s3"]}, {"service": "Other", "amount_usd": latest["other"]}]
    return {"range": date_range, "currency": "USD", "points": points, "services": services, "total_usd": latest["total"]}

@router.get("/connection/status")
def aws_connection_status(user: User = Depends(current_user)):
    return {"mode": "demo", "connected": False, "message": "Demo mode is active. No AWS account or credentials are configured.", "recommended_auth": "AWS IAM role assumption using a customer-owned role with read-only permissions and external ID. Never paste long-lived access keys into CloudPilot."}
