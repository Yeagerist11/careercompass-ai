import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ResumePage } from '../src/features/resumes/ResumePage';
import * as endpoints from '../src/features/resumes/api';
import type { Analysis, Resume } from '../src/features/resumes/api';

vi.mock('../src/features/resumes/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/resumes/api')>()),
  resumeLimits: vi.fn(),
  listResumes: vi.fn(),
  uploadResume: vi.fn(),
  extractResume: vi.fn(),
  getAnalysis: vi.fn(),
  correctResume: vi.fn(),
  confirmResume: vi.fn(),
  deleteResume: vi.fn(),
}));
vi.mock('../src/features/profiles/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../src/features/profiles/api')>()),
  fetchSkills: vi.fn().mockResolvedValue([]),
  fetchProfile: vi.fn().mockResolvedValue({ id: 'profile', revision: 1 }),
}));
vi.mock('../src/services/auth', () => ({
  errorMessage: (err: unknown) => (err instanceof Error ? err.message : 'Request failed'),
}));

const resume: Resume = {
  id: 'resume-fixture',
  original_name: 'synthetic.docx',
  media_type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  size_bytes: 300,
  status: 'draft',
  analysis_revision: 1,
  error_code: '',
  extraction_version: 'resume-rules-v1',
  created_at: '2026-12-22T00:00:00Z',
  warnings: [],
};
const analysis: Analysis = {
  resume,
  draft: {
    personal: { name: 'Synthetic Candidate', email: 'candidate@example.invalid', phone: '' },
    summary: 'Synthetic summary',
    skills: [
      {
        skill_id: 'python-fixture',
        name: 'Python',
        category: 'language',
        source_excerpt: 'Skills: Python',
        confidence_label: 'taxonomy_match',
      },
    ],
    education: [
      {
        institution: 'Synthetic Institute',
        qualification: 'Degree',
        field: '',
        start_date: null,
        end_date: null,
      },
    ],
    experience: [],
    projects: [],
    certifications: [],
    sections: { skills: 1, education: 1 },
    missing_sections: ['experience'],
    quality: [
      {
        key: 'contact',
        label: 'Contact information',
        passed: false,
        suggestion: 'Review contact details.',
      },
    ],
    suggestions: ['Review contact details.'],
    warnings: ['Review boundaries.'],
    methodology: 'resume-rules-v1',
  },
};

function openPage() {
  return render(
    <MemoryRouter>
      <ResumePage />
    </MemoryRouter>,
  );
}
async function choose() {
  const input = await screen.findByLabelText('Choose resume file');
  await userEvent.upload(input, new File(['synthetic'], 'synthetic.docx'));
}
async function openAnalysis() {
  openPage();
  await userEvent.click(await screen.findByRole('button', { name: 'View' }));
  await screen.findByRole('heading', { name: 'Extracted skills & evidence' });
}

describe('resume workspace', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(endpoints.resumeLimits).mockResolvedValue({
      max_bytes: 1024,
      formats: ['pdf', 'docx'],
    });
    vi.mocked(endpoints.listResumes).mockResolvedValue([resume]);
    vi.mocked(endpoints.getAnalysis).mockResolvedValue(analysis);
    vi.mocked(endpoints.uploadResume).mockResolvedValue(resume);
    vi.mocked(endpoints.extractResume).mockResolvedValue(analysis);
    vi.mocked(endpoints.correctResume).mockResolvedValue({
      ...analysis,
      resume: { ...resume, analysis_revision: 2 },
    });
    vi.mocked(endpoints.confirmResume).mockResolvedValue({
      resume: { ...resume, status: 'confirmed', analysis_revision: 2 },
      profile: {} as never,
      duplicates_skipped: 0,
    });
    vi.mocked(endpoints.deleteResume).mockResolvedValue(204);
  });
  it('validates unsupported and oversized files before upload', async () => {
    openPage();
    const input = await screen.findByLabelText('Choose resume file');
    await userEvent.setup({ applyAccept: false }).upload(input, new File(['bad'], 'fixture.txt'));
    expect(await screen.findByRole('alert')).toHaveTextContent('Select a PDF or DOCX');
    await userEvent.upload(input, new File(['x'.repeat(2048)], 'fixture.pdf'));
    expect(await screen.findByRole('alert')).toHaveTextContent('nonempty document');
    expect(endpoints.uploadResume).not.toHaveBeenCalled();
  });
  it('uploads a selected file and displays loading and evidence', async () => {
    let resolve: (value: Analysis) => void = () => {};
    vi.mocked(endpoints.extractResume).mockReturnValue(
      new Promise((done) => {
        resolve = done;
      }),
    );
    openPage();
    await choose();
    await userEvent.click(screen.getByRole('button', { name: 'Upload and analyze' }));
    expect(await screen.findByText('Analyzing document…')).toBeVisible();
    resolve(analysis);
    expect(
      await screen.findByRole('heading', { name: 'Extracted skills & evidence' }),
    ).toBeVisible();
    expect(screen.getByText('Skills: Python')).toBeVisible();
    expect(screen.getByText('Review contact details.')).toBeVisible();
  });
  it('shows API upload and analysis failures', async () => {
    vi.mocked(endpoints.uploadResume).mockRejectedValue(new Error('Document rejected.'));
    openPage();
    await choose();
    await userEvent.click(screen.getByRole('button', { name: 'Upload and analyze' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Document rejected.');
  });
  it('edits extracted values and confirms selected imports', async () => {
    await openAnalysis();
    const field = screen.getByLabelText('Institution', { exact: true });
    await userEvent.clear(field);
    await userEvent.type(field, 'Corrected Institute');
    await userEvent.click(screen.getByRole('button', { name: 'Review selected import' }));
    await userEvent.click(screen.getByRole('button', { name: 'Confirm profile import' }));
    await waitFor(() =>
      expect(endpoints.correctResume).toHaveBeenCalledWith(
        resume.id,
        expect.objectContaining({
          education: [expect.objectContaining({ institution: 'Corrected Institute' })],
        }),
      ),
    );
    expect(await screen.findByText('Profile import confirmed.', { exact: false })).toBeVisible();
    expect(endpoints.confirmResume).toHaveBeenCalledWith(
      resume.id,
      expect.objectContaining({ revision: 1 }),
      expect.objectContaining({
        analysis_revision: 2,
        skills: [{ skill_id: 'python-fixture', include: true, confirmation_state: 'confirmed' }],
      }),
    );
  });
  it('requires confirmation before deletion and refreshes history', async () => {
    openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Delete synthetic.docx' }));
    expect(endpoints.deleteResume).not.toHaveBeenCalled();
    vi.mocked(endpoints.listResumes).mockResolvedValue([]);
    await userEvent.click(screen.getByRole('button', { name: 'Confirm delete' }));
    expect(await screen.findByRole('heading', { name: 'No resumes yet' })).toBeVisible();
    expect(endpoints.deleteResume).toHaveBeenCalledWith(resume.id);
  });
});
