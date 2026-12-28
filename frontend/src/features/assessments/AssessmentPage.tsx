import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { EmptyState, ErrorState, LoadingState } from '../../components/Feedback';
import { api } from '../../services/api';
import { errorMessage } from '../../services/auth';

interface Assessment {
  skill_id: string;
  id: string;
  title: string;
  question_count: number;
  partial_threshold: string;
  pass_threshold: string;
}
interface Question {
  id: string;
  topic: string;
  prompt: string;
  options: { key: string; text: string }[];
}
interface Attempt {
  id: string;
  assessment_id: string;
  title: string;
  status: 'started' | 'submitted' | 'expired';
  created_at: string;
  score: string | null;
  strength: number;
  questions: Question[];
}
interface Result {
  title: string;
  score: number;
  correct_count: number;
  total_count: number;
  strength: number;
  questions: (Question & {
    selected_option_key: string;
    correct_option_key: string;
    explanation: string;
    is_correct: boolean;
  })[];
}
interface History {
  results: Attempt[];
  next: string | null;
  previous: string | null;
}

function proficiency(strength: number) {
  if (strength === 1) return 'Passed · demonstrated knowledge';
  if (strength === 0.5) return 'Partial knowledge';
  return 'Below evidence threshold';
}

function Review({ result }: { result: Result }) {
  return (
    <section className="card profile-section">
      <h2 tabIndex={-1}>{result.title} results</h2>
      <p role="status">
        {result.score}% · {result.correct_count} of {result.total_count} correct ·{' '}
        {proficiency(result.strength)}
      </p>
      <p className="card-detail">
        {result.strength > 0
          ? 'Evidence recorded. Recalculate saved matches to include this result.'
          : 'This attempt adds no positive skill evidence.'}
      </p>
      <div className="record-list">
        {result.questions.map((q) => {
          const answer = (key: string) => q.options.find((option) => option.key === key)?.text;
          return (
            <article key={q.id} className="record-form">
              <h3>
                {q.topic} · {q.is_correct ? 'Correct' : 'Incorrect'}
              </h3>
              <p>{q.prompt}</p>
              <p>Your answer: {answer(q.selected_option_key)}</p>
              {!q.is_correct && <p>Correct answer: {answer(q.correct_option_key)}</p>}
              <p className="card-detail">{q.explanation}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
}

export function AssessmentPage() {
  const [params] = useSearchParams();
  const skillId = params.get('skill_id');
  const jobId = params.get('job_id');
  const [catalog, setCatalog] = useState<Assessment[]>([]);
  const visible = skillId ? catalog.filter((item) => item.skill_id === skillId) : catalog;
  const [history, setHistory] = useState<History>({ results: [], next: null, previous: null });
  const [page, setPage] = useState(1);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState('Loading assessments…');
  const [error, setError] = useState('');
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (attempt || result) heading.current?.focus();
  }, [attempt, result]);

  const run = useCallback(async (label: string, action: () => Promise<void>) => {
    setError('');
    setBusy(label);
    try {
      await action();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy('');
    }
  }, []);

  const loadHistory = useCallback(async (number: number) => {
    const { data } = await api.get<History>('assessment-attempts/', { params: { page: number } });
    setHistory(data);
    setPage(number);
  }, []);

  const load = useCallback(
    () =>
      run('Loading assessments…', async () => {
        const [response] = await Promise.all([
          api.get<{ results: Assessment[] }>('assessments/'),
          loadHistory(1),
        ]);
        setCatalog(response.data.results);
      }),
    [loadHistory, run],
  );

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  function start(id: string) {
    void run('Opening assessment…', async () => {
      const { data } = await api.post<Attempt>(`assessments/${id}/start/`, {});
      setAttempt(data);
      setResult(null);
      setAnswers({});
    });
  }

  function submit(current: Attempt) {
    void run('Scoring your answers…', async () => {
      const { data } = await api.post<Result>(`assessment-attempts/${current.id}/submit/`, {
        answers: current.questions.map((q) => ({ question_id: q.id, option_key: answers[q.id] })),
      });
      setResult(data);
      setAttempt(null);
      await loadHistory(1);
    });
  }

  function review(id: string) {
    void run('Loading results…', async () => {
      const { data } = await api.get<Result>(`assessment-attempts/${id}/result/`);
      setResult(data);
    });
  }

  return (
    <>
      <header className="page-heading">
        <div>
          <h1 ref={heading} tabIndex={-1}>
            Skill Assessments
          </h1>
          <p>
            These short quizzes measure knowledge of the topics shown. They cannot establish
            professional competence or certification.
          </p>
        </div>
        <Link
          to={jobId ? `/app/roadmap?job_id=${encodeURIComponent(jobId)}` : '/app/roadmap'}
          className="secondary-button"
        >
          Continue to Learning Roadmap
        </Link>
      </header>
      {busy && <LoadingState label={busy} />}
      {error && <ErrorState message={error} retry={() => void load()} />}
      {attempt ? (
        <form
          className="card profile-section form-stack"
          onSubmit={(event) => {
            event.preventDefault();
            if (!busy && attempt.questions.every((q) => answers[q.id])) submit(attempt);
          }}
        >
          <h2>{attempt.title}</h2>
          <p className="card-detail">
            Select one answer per question. Selections are saved when you submit.
          </p>
          {attempt.questions.map((q, index) => (
            <fieldset key={q.id} disabled={!!busy}>
              <legend>
                {index + 1}. {q.topic} · {q.prompt}
              </legend>
              {q.options.map((option) => (
                <label className="choice" key={option.key}>
                  <input
                    type="radio"
                    name={q.id}
                    value={option.key}
                    required
                    checked={answers[q.id] === option.key}
                    onChange={() => setAnswers((current) => ({ ...current, [q.id]: option.key }))}
                  />
                  {option.text}
                </label>
              ))}
            </fieldset>
          ))}
          <p role="status">
            {Object.keys(answers).length} of {attempt.questions.length} answered
          </p>
          <div className="record-actions">
            <button
              className="primary-button"
              disabled={!!busy || !attempt.questions.every((q) => answers[q.id])}
            >
              Submit answers
            </button>
            <button
              type="button"
              className="secondary-button"
              disabled={!!busy}
              onClick={() => {
                setAttempt(null);
                void loadHistoryPage(1);
              }}
            >
              Back to assessments
            </button>
          </div>
        </form>
      ) : (
        <>
          {result && <Review result={result} />}
          <section className="card profile-section">
            <h2>Available skills</h2>
            <p className="card-detail">
              Only the skills listed here have an assessment. Your profile retains the strongest
              evidence for each skill.
            </p>
            {skillId && (
              <Link
                to={
                  jobId
                    ? `/app/assessments?job_id=${encodeURIComponent(jobId)}`
                    : '/app/assessments'
                }
              >
                Show all assessments
              </Link>
            )}
            {visible.length ? (
              <div className="record-list">
                {visible.map((item) => (
                  <article key={item.id} className="record-row">
                    <div>
                      <h3>{item.title}</h3>
                      <p>
                        {item.question_count} questions · Partial knowledge from{' '}
                        {Number(item.partial_threshold)}% · Pass from {Number(item.pass_threshold)}%
                      </p>
                    </div>
                    <button
                      className="secondary-button"
                      disabled={!!busy}
                      onClick={() => start(item.id)}
                    >
                      Start {item.title}
                    </button>
                  </article>
                ))}
              </div>
            ) : (
              !busy &&
              !error && (
                <EmptyState title="No assessments available">
                  Check back when a skill bank is published.
                </EmptyState>
              )
            )}
          </section>
          <section className="card profile-section">
            <h2>Assessment history</h2>
            {history.results.length ? (
              <div className="record-list">
                {history.results.map((item) => (
                  <article className="record-row" key={item.id}>
                    <div>
                      <h3>{item.title}</h3>
                      <p>
                        {new Date(item.created_at).toLocaleString()} ·{' '}
                        {item.status === 'submitted'
                          ? `${Number(item.score)}% · ${proficiency(item.strength)}`
                          : item.status === 'started'
                            ? 'In progress'
                            : 'Expired'}
                      </p>
                    </div>
                    {item.status !== 'expired' && (
                      <button
                        className="secondary-button"
                        disabled={!!busy}
                        onClick={() =>
                          item.status === 'started' ? start(item.assessment_id) : review(item.id)
                        }
                      >
                        {item.status === 'started' ? 'Resume' : 'Review answers'}
                      </button>
                    )}
                  </article>
                ))}
              </div>
            ) : (
              !busy &&
              !error && (
                <p className="empty-inline">Start an assessment to see your attempts here.</p>
              )
            )}
            {(history.previous || history.next) && (
              <div className="record-actions">
                <button
                  disabled={!!busy || !history.previous}
                  className="secondary-button"
                  onClick={() => loadHistoryPage(page - 1)}
                >
                  Previous
                </button>
                <span>Page {page}</span>
                <button
                  disabled={!!busy || !history.next}
                  className="secondary-button"
                  onClick={() => loadHistoryPage(page + 1)}
                >
                  Next
                </button>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );

  function loadHistoryPage(number: number) {
    void run('Loading history…', () => loadHistory(number));
  }
}
