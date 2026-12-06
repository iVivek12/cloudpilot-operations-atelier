from fastapi import APIRouter, Depends
from app.api.deps import current_user
from app.models.user import User
router = APIRouter(prefix="/deployments", tags=["deployments"])
@router.get("")
def list_deployments(user: User = Depends(current_user)):
    # No fake deployment records: this stays empty until a real provider is configured.
    return []
