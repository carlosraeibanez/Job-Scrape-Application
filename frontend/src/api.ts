import type { Company, JobPosting, JobStatus, ScanResult, SummaryResponse } from "./types";

const API_BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export function fetchJobs(params: {
  status: JobStatus;
  racingOnly: boolean;
  earlyOnly: boolean;
  q: string;
}): Promise<JobPosting[]> {
  const search = new URLSearchParams({ status: params.status });
  if (params.racingOnly) search.set("racing_only", "true");
  if (params.earlyOnly) search.set("early_only", "true");
  if (params.q.trim()) search.set("q", params.q.trim());
  return request<JobPosting[]>(`/jobs/?${search.toString()}`);
}

export function fetchSummary(): Promise<SummaryResponse> {
  return request<SummaryResponse>("/jobs/summary/");
}

export function createJob(payload: {
  company_name: string;
  role: string;
  apply_url: string;
  status: JobStatus;
  is_racing: boolean;
}): Promise<JobPosting> {
  return request<JobPosting>("/jobs/", {
    method: "POST",
    body: JSON.stringify({ ...payload, source: "manual" }),
  });
}

export function updateJob(
  id: number,
  payload: Partial<Pick<JobPosting, "company_name" | "role" | "apply_url" | "status">>
): Promise<JobPosting> {
  return request<JobPosting>(`/jobs/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteJob(id: number): Promise<void> {
  return request<void>(`/jobs/${id}/`, { method: "DELETE" });
}

export function seedCompanies(): Promise<{ seeded: number; total: number }> {
  return request<{ seeded: number; total: number }>("/companies/seed/", {
    method: "POST",
  });
}

export function scanAllCompanies(options: {
  racing_only: boolean;
  only_intern_or_new_grad: boolean;
}): Promise<{ results: ScanResult[] }> {
  return request<{ results: ScanResult[] }>("/companies/scan_all/", {
    method: "POST",
    body: JSON.stringify(options),
  });
}

export function fetchCompanies(): Promise<Company[]> {
  return request<Company[]>("/companies/");
}

export function addCompany(payload: {
  name: string;
  website_url: string;
  careers_url?: string;
  is_racing: boolean;
}): Promise<Company> {
  return request<Company>("/companies/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
