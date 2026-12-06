export type GitHubStatus = {
  provider: "github";
  configured: boolean;
  connected: boolean;
  account?: string;
  name?: string | null;
  avatar_url?: string | null;
  message?: string;
};
export type GitHubRepository = {
  id: number;
  name: string;
  full_name: string;
  description: string | null;
  private: boolean;
  default_branch: string;
  html_url: string;
  updated_at: string;
  language: string | null;
  stars: number;
};
export type GitHubWorkflowRun = {
  id: number;
  name: string;
  display_title: string | null;
  branch: string | null;
  event: string | null;
  status: string;
  conclusion: string | null;
  html_url: string;
  created_at: string;
  updated_at: string;
};
