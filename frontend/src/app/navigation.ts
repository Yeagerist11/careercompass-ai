import {
  LayoutDashboard,
  UserRound,
  FileText,
  BriefcaseBusiness,
  ChartNoAxesColumn,
  ListChecks,
  Map,
  Compass,
  Settings,
  ClipboardList,
} from 'lucide-react';

export const modules = [
  {
    path: '/app',
    title: 'Dashboard',
    icon: LayoutDashboard,
    description: 'Review career readiness, skill evidence and learning progress.',
  },
  {
    path: '/app/profile',
    title: 'My Profile',
    icon: UserRound,
    description: 'Build a reviewed profile with education, experience, projects and skills.',
  },
  {
    path: '/app/resumes',
    title: 'Resume Analyzer',
    icon: FileText,
    description: 'Upload a resume, review extracted information and confirm corrections.',
  },
  {
    path: '/app/jobs',
    title: 'Job Matching',
    icon: BriefcaseBusiness,
    description: 'Enter job requirements and compare explainable compatibility results.',
  },
  {
    path: '/app/gaps',
    title: 'Skill-Gap Analysis',
    icon: ChartNoAxesColumn,
    description: 'Identify required and preferred skills that need stronger evidence.',
  },
  {
    path: '/app/assessments',
    title: 'Skill Assessments',
    icon: ListChecks,
    description: 'Demonstrate knowledge with curated question-based assessments.',
  },
  {
    path: '/app/roadmap',
    title: 'Learning Roadmap',
    icon: Map,
    description: 'Plan learning tasks from prioritized gaps and track completion.',
  },
  {
    path: '/app/simulator',
    title: 'Career Simulator',
    icon: Compass,
    description: 'Explore hypothetical skill improvements using the shared scorer.',
  },
  {
    path: '/app/applications',
    title: 'Application Tracker',
    icon: ClipboardList,
    description: 'Track job applications and follow-up dates. Stretch feature.',
  },
  {
    path: '/app/settings',
    title: 'Settings',
    icon: Settings,
    description: 'Manage appearance, account preferences and privacy controls.',
  },
] as const;

export type CareerModule = (typeof modules)[number];
