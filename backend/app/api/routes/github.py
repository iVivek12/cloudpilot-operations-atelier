from fastapi import APIRouter, Depends, HTTPException, Query
import httpx
from app.api.deps import current_user
from app.core.config import settings
from app.models.user import User

router = APIRouter(prefix="/integrations/github", tags=["GitHub"])

def github_headers():
    if not settings.github_token:
        raise HTTPException(status_code=409, detail="GitHub is not configured. Add GITHUB_TOKEN to backend/.env and restart the API.")
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {settings.github_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

async def github_get(path: str, params: dict | None = None):
    url = settings.github_api_base.rstrip("/") + path
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(url, headers=github_headers(), params=params)
    if response.status_code == 401:
        raise HTTPException(status_code=502, detail="GitHub rejected the configured token. Check its validity and permissions.")
    if response.status_code == 403:
        raise HTTPException(status_code=502, detail="GitHub API access was denied or rate-limited. Check token permissions and API rate limits.")
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="The requested GitHub resource was not found or is not accessible to this token.")
    if response.is_error:
        raise HTTPException(status_code=502, detail=f"GitHub API returned HTTP {response.status_code}.")
    return response.json()

@router.get("/status")
async def github_status(user: User = Depends(current_user)):
    if not settings.github_token:
        return {"provider": "github", "configured": False, "connected": False, "message": "Add GITHUB_TOKEN to backend/.env"}
    data = await github_get("/user")
    return {"provider": "github", "configured": True, "connected": True, "account": data.get("login"), "name": data.get("name"), "avatar_url": data.get("avatar_url")}

@router.get("/repositories")
async def github_repositories(
    visibility: str = Query(default="all", pattern="^(all|public|private)$"),
    user: User = Depends(current_user),
):
    repos = await github_get("/user/repos", {"visibility": visibility, "sort": "updated", "per_page": 50})
    return [{
        "id": repo["id"],
        "name": repo["name"],
        "full_name": repo["full_name"],
        "description": repo.get("description"),
        "private": repo["private"],
        "default_branch": repo.get("default_branch"),
        "html_url": repo["html_url"],
        "updated_at": repo.get("updated_at"),
        "language": repo.get("language"),
        "stars": repo.get("stargazers_count", 0),
    } for repo in repos]

@router.get("/workflows")
async def github_workflows(
    owner: str = Query(min_length=1, max_length=100),
    repo: str = Query(min_length=1, max_length=100),
    user: User = Depends(current_user),
):
    data = await github_get(f"/repos/{owner}/{repo}/actions/runs", {"per_page": 20})
    return [{
        "id": run["id"],
        "name": run.get("name") or run.get("display_title") or "Workflow",
        "display_title": run.get("display_title"),
        "branch": run.get("head_branch"),
        "event": run.get("event"),
        "status": run.get("status"),
        "conclusion": run.get("conclusion"),
        "html_url": run.get("html_url"),
        "created_at": run.get("created_at"),
        "updated_at": run.get("updated_at"),
    } for run in data.get("workflow_runs", [])]
