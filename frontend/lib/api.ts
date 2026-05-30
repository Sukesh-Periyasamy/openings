/**
 * API client for the Global Admission Intelligence Platform backend.
 * Wraps fetch calls to the FastAPI backend endpoints.
 */

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// --- Type Definitions ---

export enum AdmissionStatus {
  OPEN = "OPEN",
  CLOSED = "CLOSED",
  UPCOMING = "UPCOMING",
  EXTENDED = "EXTENDED",
}

export interface DateFields {
  application_open_date: string | null;
  application_deadline: string | null;
  decision_date: string | null;
}

export interface Requirements {
  ielts_required: boolean | null;
  ielts_score: number | null;
  toefl_required: boolean | null;
  toefl_score: number | null;
  gre_required: boolean | null;
  minimum_gpa: number | null;
  lor_count: number | null;
  sop_required: boolean | null;
  work_experience_required: boolean | null;
}

export interface Fee {
  amount: number | null;
  currency: string | null;
}

export interface Finance {
  application_fee: Fee | null;
  tuition_fee: Fee | null;
}

export interface Links {
  program_page: string | null;
  admission_page: string | null;
  apply_link: string | null;
}

export interface ProgramRecord {
  _id: string;
  university_id: string;
  university_name: string;
  program_name: string;
  degree_type: string | null;
  department: string | null;
  admission_status: AdmissionStatus;
  intake: string | null;
  dates: DateFields;
  requirements: Requirements;
  finance: Finance;
  links: Links;
  content_hash: string | null;
  source_url: string | null;
  last_checked_at: string | null;
  last_updated_at: string | null;
  created_at: string | null;
}

export interface University {
  _id: string;
  name: string;
  short_name: string;
  country: string;
  city: string;
  website: string;
}

export interface UpdateRecord {
  _id: string;
  program_id: string;
  university_name: string;
  program_name: string;
  change_type: string;
  previous_value: string | null;
  new_value: string | null;
  timestamp: string;
}

export interface FeedItem {
  _id: string;
  program_id: string;
  university_name: string;
  program_name: string;
  event_type: string;
  title: string;
  details: Record<string, unknown>;
  created_at: string;
  expires_at: string;
}

export interface SearchResponse {
  results: ProgramRecord[];
  count: number;
}

export interface FeedResponse {
  items: FeedItem[];
  count: number;
}

export interface UpdatesResponse {
  items: UpdateRecord[];
  count: number;
}

export interface HealthResponse {
  status: string;
  db_connected: boolean;
  timestamp: string;
}

// --- Search Filters ---

export interface SearchFilters {
  country?: string;
  degree?: string;
  ielts_max?: number;
  gre_required?: boolean;
  tuition_min?: number;
  tuition_max?: number;
}

// --- API Functions ---

export async function searchPrograms(
  query: string,
  filters?: SearchFilters
): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query });

  if (filters?.country) params.set("country", filters.country);
  if (filters?.degree) params.set("degree", filters.degree);
  if (filters?.ielts_max !== undefined)
    params.set("ielts_max", String(filters.ielts_max));
  if (filters?.gre_required !== undefined)
    params.set("gre_required", String(filters.gre_required));
  if (filters?.tuition_min !== undefined)
    params.set("tuition_min", String(filters.tuition_min));
  if (filters?.tuition_max !== undefined)
    params.set("tuition_max", String(filters.tuition_max));

  const res = await fetch(`${API_BASE_URL}/search?${params.toString()}`);
  if (!res.ok) throw new Error(`Search failed: ${res.statusText}`);
  return res.json();
}

export async function getProgram(id: string): Promise<ProgramRecord> {
  const res = await fetch(`${API_BASE_URL}/program/${id}`);
  if (res.status === 404) throw new Error("Program not found");
  if (!res.ok) throw new Error(`Failed to fetch program: ${res.statusText}`);
  return res.json();
}

export async function getFeed(
  limit = 20,
  offset = 0
): Promise<FeedResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  const res = await fetch(`${API_BASE_URL}/feed?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch feed: ${res.statusText}`);
  return res.json();
}

export async function getUpdates(
  limit = 20,
  offset = 0
): Promise<UpdatesResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  const res = await fetch(`${API_BASE_URL}/updates?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch updates: ${res.statusText}`);
  return res.json();
}

export async function getUniversities(): Promise<University[]> {
  const res = await fetch(`${API_BASE_URL}/universities`);
  if (!res.ok)
    throw new Error(`Failed to fetch universities: ${res.statusText}`);
  const data = await res.json();
  return data.universities;
}

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/health`);
  if (!res.ok)
    throw new Error(`Health check failed: ${res.statusText}`);
  return res.json();
}
