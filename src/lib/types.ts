export type HealthResponse = { status: "ok" | "degraded"; service: string; version: string; database: "connected" | "disconnected" };
export type User = { id: number; email: string; full_name: string; is_active: boolean; created_at: string };
export type Project = { id: number; name: string; description: string | null; environment: string; created_at: string; updated_at: string };
export type Integration = { id: string; provider: string; display_name: string; status: "not_configured" | "connected" | "error"; last_checked_at: string | null };
export type Deployment = { id: string; project_id: string; version: string; environment: string; status: "queued" | "running" | "succeeded" | "failed" | "cancelled"; created_at: string };


export type AwsResource = { id: string; name: string; type: "EC2" | "S3" | "RDS" | "VPC"; region: string; state: string; cpu_percent: number | null; monthly_cost_usd: number };
export type AwsAlarm = { id: string; severity: "Warning" | "Critical"; title: string; resource: string; metric: string; current_value: string; threshold: string };
export type AwsInfrastructureOverview = { provider: "demo"; account_label: string; generated_at: string; regions: string[]; summary: { ec2_instances: number; running_instances: number; stopped_instances: number; s3_buckets: number; storage_tb: number; rds_databases: number; available_databases: number; monthly_cost_usd: number; cost_change: string }; resources: AwsResource[]; alarms: AwsAlarm[]; cost_breakdown: { service: string; amount_usd: number }[] };


export type AwsMetricPoint = { time: string; cpu: number; memory: number; disk: number; network_in: number; network_out: number };
export type AwsAlertRule = { id: string; name: string; resource_id: string; metric: "cpu" | "memory" | "disk"; operator: "gt" | "lt"; threshold: number; severity: "Warning" | "Critical"; enabled: boolean; current_value: number };
export type AwsCostPoint = { period: string; ec2: number; rds: number; s3: number; other: number; total: number };
export type AwsCostResponse = { range: string; currency: "USD"; points: AwsCostPoint[]; services: { service: string; amount_usd: number }[]; total_usd: number };

export type K8sOverview = { provider: string; cluster: { name: string; version: string; status: string; ready_nodes: number; total_nodes: number; running_pods: number; namespaces: number; restarts_24h: number }; nodes: { name: string; zone: string; cpu_percent: number; memory_percent: number; pods: number; state: string }[]; namespaces: { name: string; pods: number }[]; pods: { name: string; namespace: string; ready: string; cpu: string; memory: string; restarts: number; state: string }[]; events: { time: string; type: string; reason: string; object: string; message: string }[] };
export type ContainersOverview = { provider: string; summary: { active: number; running: number; stopped: number; images: number; findings: number; scan_coverage: number }; containers: { name: string; image: string; host: string; cpu: string; memory: string; state: string }[]; findings: { image: string; cve: string; severity: string; package: string; fixed_in: string }[] };
export type ObservabilityOverview = { provider: string; summary: { throughput_rps: number; p95_ms: number; error_rate: number; uptime_30d: number }; services: { service: string; uptime: number; p95_ms: number; error_rate: number; slo: number; state: string }[]; logs: { time: string; level: string; service: string; message: string }[]; timeseries: Record<string, { labels: string[]; cpu: number[]; memory: number[] }> };
export type Incident = { id: string; title: string; severity: string; status: "Open" | "Acknowledged" | "Resolved"; assignee: string | null; service: string; summary: string };
export type Investigation = { mode: string; question: string; finding: string; evidence: string[]; next_steps: string[]; disclaimer: string };
export type TerraformPlan = { id: string; workspace: string; add: number; change: number; destroy: number; cost_delta_usd: number; decision: string; decided_by: string | null; output: string[]; note?: string };
export type Release = { id: string; service: string; version: string; environment: string; released_by: string; time: string; status: string };
export type ActivityEvent = { id: string; event: string; actor: string; system: string; time: string; outcome: string };
