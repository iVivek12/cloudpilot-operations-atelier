import type { Deployment, HealthResponse, Integration, Project, User, AwsInfrastructureOverview, AwsAlertRule, AwsCostResponse, AwsMetricPoint, K8sOverview, ContainersOverview, ObservabilityOverview, Incident, Investigation, TerraformPlan, Release, ActivityEvent } from "./types";
import type { GitHubRepository, GitHubStatus, GitHubWorkflowRun } from "./githubTypes";
const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1").replace(/\/+$/, "");
type ErrorBody = { detail?: string | { msg?: string }[] };
export class ApiError extends Error { constructor(message: string, public readonly status: number) { super(message); this.name = "ApiError"; } }
async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try { const body = await response.json() as ErrorBody; if (typeof body.detail === "string") message = body.detail; else if (Array.isArray(body.detail)) message = body.detail.map(x => x.msg).filter(Boolean).join(", "); } catch { /* fallback */ }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
export const api = {
  health: () => request<HealthResponse>("/health"),
  register: (payload: { email: string; password: string; full_name: string }) => request<{ access_token: string; token_type: string; user: User }>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) => request<{ access_token: string; token_type: string; user: User }>("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: (token: string) => request<User>("/auth/me", {}, token),
  updateProfile: (token: string, full_name: string) => request<User>("/auth/me", { method: "PATCH", body: JSON.stringify({ full_name }) }, token),
  projects: (token: string) => request<Project[]>("/projects", {}, token),
  createProject: (token: string, payload: Pick<Project, "name" | "description" | "environment">) => request<Project>("/projects", { method: "POST", body: JSON.stringify(payload) }, token),
  integrations: (token: string) => request<Integration[]>("/integrations", {}, token),
  deployments: (token: string) => request<Deployment[]>("/deployments", {}, token),
  infrastructure: (token: string) => request<AwsInfrastructureOverview>("/infrastructure/overview", {}, token),
  infrastructureMetrics: (token: string, resourceId: string) => request<AwsMetricPoint[]>(`/infrastructure/resources/${encodeURIComponent(resourceId)}/metrics`, {}, token),
  infrastructureAlerts: (token: string) => request<AwsAlertRule[]>("/infrastructure/alerts", {}, token),
  saveInfrastructureAlert: (token: string, payload: Omit<AwsAlertRule, "id" | "current_value">) => request<AwsAlertRule>("/infrastructure/alerts", { method: "POST", body: JSON.stringify(payload) }, token),
  updateInfrastructureAlert: (token: string, alertId: string, payload: Partial<AwsAlertRule>) => request<AwsAlertRule>(`/infrastructure/alerts/${encodeURIComponent(alertId)}`, { method: "PATCH", body: JSON.stringify(payload) }, token),
  deleteInfrastructureAlert: (token: string, alertId: string) => request<void>(`/infrastructure/alerts/${encodeURIComponent(alertId)}`, { method: "DELETE" }, token),
  infrastructureCosts: (token: string, range: string) => request<AwsCostResponse>(`/infrastructure/costs?range=${encodeURIComponent(range)}`, {}, token),
  awsConnectionStatus: (token: string) => request<{ mode: string; connected: boolean; message: string; recommended_auth: string }>("/infrastructure/connection/status", {}, token),
  kubernetes: (token: string) => request<K8sOverview>("/kubernetes/overview", {}, token),
  containers: (token: string) => request<ContainersOverview>("/containers", {}, token),
  observability: (token: string) => request<ObservabilityOverview>("/observability/overview", {}, token),
  incidents: (token: string) => request<Incident[]>("/incidents", {}, token),
  updateIncident: (token: string, id: string, payload: { status?: string; assignee?: string | null }) => request<Incident>(`/incidents/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(payload) }, token),
  investigate: (token: string, question: string) => request<Investigation>("/ai/investigate", { method: "POST", body: JSON.stringify({ question }) }, token),
  terraformPlan: (token: string) => request<TerraformPlan>("/terraform/plan", {}, token),
  terraformDecision: (token: string, decision: "Approved" | "Rejected") => request<TerraformPlan>("/terraform/plan/decision", { method: "POST", body: JSON.stringify({ decision }) }, token),
  terraformReset: (token: string) => request<TerraformPlan>("/terraform/plan/reset", { method: "POST" }, token),
  releases: (token: string) => request<Release[]>("/releases", {}, token),
  createRelease: (token: string, payload: { service: string; version: string; environment: string }) => request<Release>("/releases", { method: "POST", body: JSON.stringify(payload) }, token),
  updateRelease: (token: string, id: string, status: string) => request<Release>(`/releases/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify({ status }) }, token),
  activity: (token: string) => request<ActivityEvent[]>("/activity", {}, token),
  githubStatus: (token: string) => request<GitHubStatus>("/integrations/github/status", {}, token),
  githubRepositories: (token: string) => request<GitHubRepository[]>("/integrations/github/repositories", {}, token),
  githubWorkflows: (token: string, owner: string, repo: string) =>
    request<GitHubWorkflowRun[]>(`/integrations/github/workflows?owner=${encodeURIComponent(owner)}&repo=${encodeURIComponent(repo)}`, {}, token),
};
