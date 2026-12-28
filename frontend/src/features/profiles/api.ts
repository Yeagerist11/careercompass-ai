import axios from 'axios';
import { api } from '../../services/api';

export interface Role {
  id: string;
  slug: string;
  title: string;
  description: string;
}
export interface Skill {
  id: string;
  slug: string;
  name: string;
  category: string;
  active: boolean;
}
export type Proficiency = 'unspecified' | 'beginner' | 'intermediate' | 'advanced';
export interface Evidence {
  id: string;
  source_type: 'manual' | 'resume' | 'assessment';
  confirmation_state: string;
  proficiency: Proficiency;
  note: string;
  resume_id: string | null;
  attempt_id: string | null;
}
export interface EvidenceSummary {
  skill: Skill;
  strength: number;
  status: string;
  evidence: Evidence[];
  assessment_score: number | null;
}
export interface Education {
  id: string;
  institution: string;
  qualification: string;
  field: string;
  start_date: string | null;
  end_date: string | null;
}
export interface Experience {
  id: string;
  organization: string;
  title: string;
  description: string;
  start_date: string | null;
  end_date: string | null;
  is_current: boolean;
}
export interface Project {
  id: string;
  title: string;
  description: string;
  url: string | null;
  start_date: string | null;
  end_date: string | null;
}
export interface Certification {
  id: string;
  name: string;
  issuer: string;
  issued_on: string | null;
  expires_on: string | null;
  credential_url: string | null;
}
export interface Profile {
  id: string;
  revision: number;
  headline: string;
  summary: string;
  location_preference: string;
  employment_preference: 'unspecified' | 'remote' | 'hybrid' | 'onsite';
  available_hours_per_week: number | null;
  experience_known: boolean;
  profile_confirmed_at: string | null;
  primary_role_id: string | null;
  target_role_ids: string[];
  education: Education[];
  experience: Experience[];
  projects: Project[];
  certifications: Certification[];
  skills: EvidenceSummary[];
}
export type ProfileFields = Partial<
  Pick<
    Profile,
    | 'headline'
    | 'summary'
    | 'location_preference'
    | 'employment_preference'
    | 'available_hours_per_week'
    | 'experience_known'
    | 'primary_role_id'
    | 'target_role_ids'
  >
>;
export type RecordKind = 'education' | 'experience' | 'projects' | 'certifications';
export type ProfileRecord = Education | Experience | Project | Certification;
export type FormValue = string | boolean | null;
interface Page<T> {
  results: T[];
  count: number;
  next: string | null;
}

export async function fetchProfile(): Promise<Profile | null> {
  try {
    return (await api.get<Profile>('profile/')).data;
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 404) return null;
    throw error;
  }
}

export async function fetchRoles() {
  return (await api.get<Page<Role>>('roles/', { params: { page_size: 100 } })).data.results;
}
export async function fetchSkills() {
  return (await api.get<Page<Skill>>('skills/', { params: { page_size: 100 } })).data.results;
}
const headers = (profile: Profile) => ({ 'If-Match': `"profile:${profile.revision}"` });

export async function saveProfile(profile: Profile | null, body: ProfileFields) {
  return (
    profile
      ? await api.patch<Profile>('profile/', body, { headers: headers(profile) })
      : await api.post<Profile>('profile/', body)
  ).data;
}

export async function saveRecord(
  profile: Profile,
  kind: RecordKind,
  body: Record<string, FormValue>,
  id?: string,
) {
  const url = `profile/${kind}/`;
  if (id) await api.patch(`${url}${id}/`, body, { headers: headers(profile) });
  else await api.post(url, body, { headers: headers(profile) });
}

export async function removeRecord(profile: Profile, kind: RecordKind | 'skills', id: string) {
  await api.delete(`profile/${kind}/${id}/`, { headers: headers(profile) });
}

export async function saveSkill(
  profile: Profile,
  body: { skill_id?: string; proficiency: Proficiency; note: string },
  evidenceId?: string,
) {
  if (evidenceId)
    await api.patch(
      `profile/skills/${evidenceId}/`,
      { proficiency: body.proficiency, note: body.note },
      { headers: headers(profile) },
    );
  else await api.post('profile/skills/', body, { headers: headers(profile) });
}

export async function confirmProfile(profile: Profile) {
  return (
    await api.post<Profile>(
      'profile/confirm/',
      { experience_known: profile.experience_known },
      { headers: headers(profile) },
    )
  ).data;
}

export function completion(profile: Profile | null) {
  return milestoneProgress({
    personal: !!profile?.headline.trim() && !!profile.summary.trim(),
    education: !!profile?.education.length,
    skills: !!profile?.skills.length,
    experience: !!(
      profile?.experience.length ||
      profile?.projects.length ||
      profile?.experience_known
    ),
    goals: !!profile?.primary_role_id,
  });
}

export function milestoneProgress(saved: {
  personal: boolean;
  education: boolean;
  skills: boolean;
  experience: boolean;
  goals: boolean;
}) {
  const milestones = [
    { label: 'Personal details', done: saved.personal },
    { label: 'Education', done: saved.education },
    { label: 'Skills', done: saved.skills },
    { label: 'Experience and projects', done: saved.experience },
    { label: 'Career goals', done: saved.goals },
  ];
  const completed = milestones.filter((item) => item.done).length;
  return {
    milestones,
    completed,
    percent: completed * 20,
    next: milestones.find((item) => !item.done)?.label,
  };
}
