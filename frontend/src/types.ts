export type JobStatus = "apply" | "in_progress" | "done";

export interface JobPosting {
  id: number;
  company: number | null;
  company_name: string;
  role: string;
  apply_url: string;
  status: JobStatus;
  location: string;
  category: string;
  is_racing: boolean;
  is_intern_or_new_grad: boolean;
  source: "scraper" | "manual";
  notes: string;
  posted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Company {
  id: number;
  name: string;
  website_url: string;
  careers_url: string;
  ats_type: string;
  ats_identifier: string;
  is_racing: boolean;
  priority: number;
  last_scanned_at: string | null;
  last_scan_status: string;
  last_scan_error: string;
  job_count: number;
}

export interface SummaryResponse {
  counts: Record<JobStatus, number>;
  companies: number;
  racing_companies: number;
}

export interface ScanResult {
  company: string;
  status: string;
  matched: number;
  created: number;
  error: string;
}
