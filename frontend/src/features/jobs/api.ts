import { api } from '../../services/api';
import type { Skill } from '../profiles/api';

export type Priority = 'required' | 'preferred' | 'unspecified';
export type MatchMode = 'auto' | 'baseline';
export type ActualMode = 'semantic' | 'baseline';
export const matchModeLabel = (mode: ActualMode) =>
  mode === 'semantic' ? 'Hybrid · local MiniLM' : 'Rule-based baseline';
export interface JobFields {
  title: string;
  company: string;
  body: string;
  role_id: string | null;
  employment_type: 'unspecified' | 'full_time' | 'part_time' | 'contract' | 'internship' | 'other';
  location: string;
  workplace: 'unspecified' | 'remote' | 'hybrid' | 'onsite';
}
export interface Requirement {
  id: string;
  skill_id: string;
  skill: Skill;
  priority: Priority;
  confirmed: boolean;
  source_excerpt: string;
}
export interface Job extends JobFields {
  id: string;
  revision: number;
  requirements_state: 'draft' | 'confirmed';
  requirements: Requirement[];
  min_experience_months: number | null;
  experience_context: string;
  responsibilities: string;
  education: string;
  certifications: string;
  extracted_title: string;
  domain_keywords: string[];
  extraction_warnings: string[];
  extractor_version: string;
  created_at: string;
  updated_at: string;
}
export interface ConfirmFields {
  requirements: { skill_id: string; priority: 'required' | 'preferred' }[];
  min_experience_months: number | null;
  experience_context: string;
  responsibilities: string;
  education: string;
  certifications: string;
}
export interface Factor {
  key: 'required' | 'preferred' | 'semantic' | 'experience';
  value: number | null;
  base_weight: number;
  active_weight: number;
  contribution: number;
  reason_code: string;
}
export interface Gap {
  skill_id: string;
  name: string;
  priority: 'required' | 'preferred';
  status: 'matched' | 'partial' | 'missing';
  strength: number;
  evidence_types: string[];
  reason_code: string;
}
export interface Match {
  id: string;
  job_id: string;
  job_title: string;
  company: string;
  score: number;
  mode: ActualMode;
  semantic_reason: string;
  model_revision: string;
  config_version: string;
  taxonomy_version: string;
  as_of_month: string;
  profile_revision: number;
  job_revision: number;
  factors: Factor[];
  gaps: Gap[];
  experience: {
    value: number | null;
    required_months: number | null;
    known_months: number | null;
    reason: string;
    incomplete: boolean;
  };
  semantic: { candidate_phrases: number; job_phrases: number };
  limitations: string[];
  stale: boolean;
  created_at: string;
}
export interface Ranking {
  mode: ActualMode;
  results: Match[];
  limitations: string[];
}
const headers = (job: Job) => ({ 'If-Match': `"job:${job.revision}"` });
export async function listJobs() {
  return (await api.get<{ results: Job[] }>('jobs/', { params: { page_size: 100 } })).data.results;
}
export async function saveJob(fields: JobFields, job?: Job) {
  return (
    job
      ? await api.patch<Job>(`jobs/${job.id}/`, fields, { headers: headers(job) })
      : await api.post<Job>('jobs/', fields)
  ).data;
}
export async function extractJob(job: Job) {
  return (
    await api.post<Job>(`jobs/${job.id}/extract/`, {}, { headers: headers(job), timeout: 30000 })
  ).data;
}
export async function confirmJob(job: Job, fields: ConfirmFields) {
  return (await api.put<Job>(`jobs/${job.id}/requirements/`, fields, { headers: headers(job) }))
    .data;
}
export async function removeJob(job: Job) {
  await api.delete(`jobs/${job.id}/`, { headers: headers(job) });
}
export async function calculateMatch(job: Job, mode: MatchMode) {
  return (await api.post<Match>(`jobs/${job.id}/match/`, { mode }, { timeout: 60000 })).data;
}
export async function rankJobs(job_ids: string[], mode: MatchMode) {
  return (await api.post<Ranking>('matches/rank/', { job_ids, mode }, { timeout: 90000 })).data;
}
export async function listMatches(job: Job) {
  return (
    await api.get<{ results: Match[] }>('matches/', { params: { job_id: job.id, page_size: 20 } })
  ).data.results;
}
export async function matchExplanation(id: string) {
  return (await api.get<Match>(`matches/${id}/explanation/`)).data;
}
