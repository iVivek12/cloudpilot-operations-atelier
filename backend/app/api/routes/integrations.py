from fastapi import APIRouter, Depends
from app.api.deps import current_user
from app.models.user import User
router = APIRouter(prefix="/integrations", tags=["integrations"])
@router.get("")
def list_integrations(user: User = Depends(current_user)):
    # Provider connection slots only; never imply a provider is connected until verified.
    providers = [("github", "GitHub"), ("jenkins", "Jenkins"), ("aws", "Amazon Web Services"), ("kubernetes", "Kubernetes"), ("terraform", "Terraform Cloud"), ("prometheus", "Prometheus"), ("grafana", "Grafana")]
    return [{"id": key, "provider": key, "display_name": name, "status": "not_configured", "last_checked_at": None} for key, name in providers]
