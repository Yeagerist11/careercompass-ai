import { api } from '../../services/api';
import type { FormValue, Profile, RecordKind } from '../profiles/api';

export interface Resume {
  id: string;
  original_name: string;
  media_type: string;
  size_bytes: number;
  status: 'uploaded' | 'extracting' | 'draft' | 'confirmed' | 'failed' | 'deleting';
  analysis_revision: number;
  error_code: string;
  extraction_version: string;
  created_at: string;
  warnings: string[];
}
export const statusLabel = (status: Resume['status']) =>
  ({
    uploaded: 'Uploaded',
    extracting: 'Analyzing',
    draft: 'Ready for review',
    confirmed: 'Imported',
    failed: 'Analysis failed',
    deleting: 'Cleanup pending',
  })[status];

export interface ExtractedSkill {
  skill_id: string;
  name: string;
  category: string;
  source_excerpt: string;
  confidence_label: string;
}
export type RecordValues = Record<string, FormValue>;
export type DraftRecords = Record<RecordKind, RecordValues[]>;
export interface Draft extends DraftRecords {
  personal: { name: string; email: string; phone: string; confidence_label?: string };
  summary: string;
  skills: ExtractedSkill[];
  sections: Record<string, number>;
  missing_sections: string[];
  quality: { key: string; label: string; passed: boolean; suggestion: string }[];
  suggestions: string[];
  warnings: string[];
  methodology: string;
}
export interface Analysis {
  resume: Resume;
  draft: Draft | null;
}
export interface Corrections extends DraftRecords {
  analysis_revision: number;
  personal: { name: string; email: string; phone: string };
  summary: string;
  skills: { skill_id: string }[];
}
export interface ImportRequest extends DraftRecords {
  analysis_revision: number;
  skills: { skill_id: string; include: boolean; confirmation_state: 'confirmed' | 'draft' }[];
  include_summary: boolean;
}
export async function resumeLimits() {
  return (await api.get<{ max_bytes: number; formats: string[] }>('resumes/limits/')).data;
}
export async function listResumes() {
  return (await api.get<{ results: Resume[] }>('resumes/', { params: { page_size: 100 } })).data
    .results;
}
export async function uploadResume(file: File, progress: (value: number) => void) {
  const data = new FormData();
  data.append('file', file);
  return (
    await api.post<Resume>('resumes/', data, {
      timeout: 30000,
      onUploadProgress: (event) =>
        progress(event.total ? Math.round((event.loaded / event.total) * 100) : 0),
    })
  ).data;
}
export async function getAnalysis(id: string) {
  return (await api.get<Analysis>(`resumes/${id}/analysis/`)).data;
}
export async function extractResume(id: string) {
  return (await api.post<Analysis>(`resumes/${id}/extract/`, {}, { timeout: 30000 })).data;
}
export async function correctResume(id: string, payload: Corrections) {
  return (await api.patch<Analysis>(`resumes/${id}/analysis/`, payload)).data;
}
export async function confirmResume(id: string, profile: Profile, payload: ImportRequest) {
  return (
    await api.post<{ resume: Resume; profile: Profile; duplicates_skipped: number }>(
      `resumes/${id}/confirm/`,
      payload,
      { headers: { 'If-Match': `"profile:${profile.revision}"` } },
    )
  ).data;
}
export async function deleteResume(id: string) {
  return (await api.delete(`resumes/${id}/`)).status;
}
