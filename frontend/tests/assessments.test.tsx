import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { beforeEach, expect, it, vi } from 'vitest';
import { AssessmentPage } from '../src/features/assessments/AssessmentPage';
import { api } from '../src/services/api';

vi.mock('../src/services/api', () => ({ api: { get: vi.fn(), post: vi.fn() } }));
vi.mock('../src/services/auth', () => ({ errorMessage: () => 'Request failed' }));

const question = {
  id: 'q',
  topic: 'Collections',
  prompt: 'Which type stores unique values?',
  options: [
    { key: 'A', text: 'List' },
    { key: 'B', text: 'Set' },
  ],
};
const attempt = {
  id: 'attempt',
  title: 'Python',
  assessment_id: 'python',
  status: 'started',
  created_at: '2026-12-28T00:00:00Z',
  questions: [question],
};
const result = {
  title: 'Python',
  score: 0,
  correct_count: 0,
  total_count: 1,
  strength: 0,
  questions: [
    {
      ...question,
      selected_option_key: 'A',
      correct_option_key: 'B',
      is_correct: false,
      explanation: 'Sets store unique values.',
    },
  ],
};
const catalog = {
  results: [
    {
      id: 'python',
      title: 'Python',
      question_count: 1,
      partial_threshold: '50.00',
      pass_threshold: '80.00',
    },
  ],
};

function openPage() {
  render(
    <MemoryRouter>
      <AssessmentPage />
    </MemoryRouter>,
  );
}
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data: url === 'assessments/' ? catalog : { results: [] },
  }));
});

it('shows only the skill selected from a roadmap until the user opens the full catalog', async () => {
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data:
      url === 'assessments/'
        ? {
            results: [
              {
                id: 'python',
                skill_id: 'py',
                title: 'Python',
                question_count: 5,
                pass_threshold: 80,
                partial_threshold: 50,
              },
              {
                id: 'docker',
                skill_id: 'docker',
                title: 'Docker',
                question_count: 5,
                pass_threshold: 80,
                partial_threshold: 50,
              },
            ],
          }
        : { results: [] },
  }));
  render(
    <MemoryRouter initialEntries={['/app/assessments?skill_id=docker']}>
      <AssessmentPage />
    </MemoryRouter>,
  );
  expect(await screen.findByRole('button', { name: 'Start Docker' })).toBeVisible();
  expect(screen.queryByRole('button', { name: 'Start Python' })).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole('link', { name: 'Show all assessments' }));
  expect(await screen.findByRole('button', { name: 'Start Python' })).toBeVisible();
});

it('requires selections, sends only answer keys, and displays server explanations after grading', async () => {
  const user = userEvent.setup();
  vi.mocked(api.post)
    .mockResolvedValueOnce({ data: attempt })
    .mockResolvedValueOnce({ data: result });
  openPage();
  await user.click(await screen.findByRole('button', { name: 'Start Python' }));
  const submit = await screen.findByRole('button', { name: 'Submit answers' });
  expect(submit).toBeDisabled();
  expect(screen.queryByText('Sets store unique values.')).not.toBeInTheDocument();
  await user.click(screen.getByRole('radio', { name: 'List' }));
  await user.click(submit);
  expect(api.post).toHaveBeenLastCalledWith('assessment-attempts/attempt/submit/', {
    answers: [{ question_id: 'q', option_key: 'A' }],
  });
  expect(await screen.findByText('Correct answer: Set')).toBeVisible();
  expect(screen.getByText('Sets store unique values.')).toBeVisible();
  expect(screen.getByText(/Below evidence threshold/)).toBeVisible();
});

it('loads submitted history and reopens results without submitting again', async () => {
  vi.mocked(api.get).mockImplementation(async (url) => ({
    data:
      url === 'assessments/'
        ? catalog
        : url === 'assessment-attempts/'
          ? { results: [{ ...attempt, status: 'submitted', score: '0.00', strength: 0 }] }
          : result,
  }));
  openPage();
  await userEvent.click(await screen.findByRole('button', { name: 'Review answers' }));
  expect(await screen.findByText('Correct answer: Set')).toBeVisible();
  expect(api.get).toHaveBeenCalledWith('assessment-attempts/attempt/result/');
  expect(api.post).not.toHaveBeenCalled();
});

it('keeps selected answers when submission fails', async () => {
  vi.mocked(api.post).mockResolvedValueOnce({ data: attempt }).mockRejectedValueOnce(new Error());
  openPage();
  await userEvent.click(await screen.findByRole('button', { name: 'Start Python' }));
  await userEvent.click(await screen.findByRole('radio', { name: 'Set' }));
  await userEvent.click(screen.getByRole('button', { name: 'Submit answers' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('Request failed');
  expect(screen.getByRole('radio', { name: 'Set' })).toBeChecked();
});
