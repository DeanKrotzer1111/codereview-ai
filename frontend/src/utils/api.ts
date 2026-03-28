/**
 * API client for the CodeReview AI backend.
 */

const API_BASE = "/api";

interface RequestOptions extends RequestInit {
  params?: Record<string, string>;
}

class ApiClient {
  private baseUrl: string;
  private token: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
    this.token = localStorage.getItem("auth_token");
  }

  setToken(token: string | null): void {
    this.token = token;
    if (token) {
      localStorage.setItem("auth_token", token);
    } else {
      localStorage.removeItem("auth_token");
    }
  }

  getToken(): string | null {
    return this.token;
  }

  private async request<T>(
    path: string,
    options: RequestOptions = {}
  ): Promise<T> {
    const { params, ...fetchOptions } = options;

    let url = `${this.baseUrl}${path}`;
    if (params) {
      const searchParams = new URLSearchParams(params);
      url += `?${searchParams.toString()}`;
    }

    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string>),
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    const response = await fetch(url, {
      ...fetchOptions,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Request failed" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    return response.json();
  }

  // Auth
  getLoginUrl(): Promise<{ url: string }> {
    return this.request("/auth/login");
  }

  loginCallback(code: string): Promise<{ access_token: string; user: User }> {
    return this.request("/auth/callback", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
  }

  getMe(): Promise<User> {
    return this.request("/auth/me");
  }

  // Reviews
  getReviews(params?: Record<string, string>): Promise<ReviewList> {
    return this.request("/reviews", { params });
  }

  getReview(id: number): Promise<Review> {
    return this.request(`/reviews/${id}`);
  }

  // Repositories
  getRepositories(): Promise<Repository[]> {
    return this.request("/repositories");
  }

  createRepository(data: Partial<Repository>): Promise<Repository> {
    return this.request("/repositories", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  updateRepository(
    id: number,
    data: Partial<Repository>
  ): Promise<Repository> {
    return this.request(`/repositories/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  deleteRepository(id: number): Promise<void> {
    return this.request(`/repositories/${id}`, { method: "DELETE" });
  }

  // Rulesets
  getRulesets(): Promise<Ruleset[]> {
    return this.request("/rulesets");
  }

  createRuleset(data: Partial<Ruleset>): Promise<Ruleset> {
    return this.request("/rulesets", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  updateRuleset(id: number, data: Partial<Ruleset>): Promise<Ruleset> {
    return this.request(`/rulesets/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  deleteRuleset(id: number): Promise<void> {
    return this.request(`/rulesets/${id}`, { method: "DELETE" });
  }

  // Analytics
  getAnalytics(): Promise<Analytics> {
    return this.request("/analytics");
  }
}

// Types
export interface User {
  id: number;
  github_id: number;
  username: string;
  email: string | null;
  avatar_url: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface Repository {
  id: number;
  github_id: number;
  full_name: string;
  name: string;
  description: string | null;
  default_branch: string;
  is_active: boolean;
  auto_review: boolean;
  language: string | null;
  owner_id: number;
  ruleset_id: number | null;
  created_at: string;
  updated_at: string | null;
}

export interface Review {
  id: number;
  pr_number: number;
  pr_title: string;
  pr_url: string;
  head_sha: string;
  base_branch: string;
  head_branch: string;
  status: "pending" | "in_progress" | "completed" | "failed";
  summary: string | null;
  score: number | null;
  files_reviewed: number;
  issues_found: number;
  llm_provider: string | null;
  llm_model: string | null;
  tokens_used: number;
  duration_seconds: number | null;
  repository_id: number;
  user_id: number | null;
  created_at: string;
  completed_at: string | null;
  comments: ReviewComment[];
}

export interface ReviewComment {
  id: number;
  file_path: string;
  line_number: number | null;
  body: string;
  severity: "info" | "warning" | "error" | "critical";
  category: string;
  suggestion: string | null;
  is_posted: boolean;
  review_id: number;
  created_at: string;
}

export interface ReviewList {
  items: Review[];
  total: number;
  page: number;
  page_size: number;
}

export interface Ruleset {
  id: number;
  name: string;
  description: string | null;
  is_default: boolean;
  categories: string[];
  rules: Record<string, unknown>;
  severity_threshold: string;
  max_comments_per_file: number;
  max_comments_per_review: number;
  custom_instructions: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface Analytics {
  total_reviews: number;
  total_comments: number;
  total_repositories: number;
  average_score: number | null;
  average_issues_per_review: number;
  reviews_by_status: Record<string, number>;
  reviews_by_day: Array<{ date: string; count: number }>;
  top_categories: Array<{ category: string; count: number }>;
  top_severity: Array<{ severity: string; count: number }>;
}

export const api = new ApiClient(API_BASE);
export default api;
