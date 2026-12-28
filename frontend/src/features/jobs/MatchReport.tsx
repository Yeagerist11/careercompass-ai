import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { Factor, Match } from './api';
import { matchModeLabel } from './api';

export const factorLabels = {
  required: 'Required skill coverage',
  preferred: 'Preferred skill coverage',
  semantic: 'Semantic similarity',
  experience: 'Relevant experience',
};
const asPercent = (value: number) => `${(value * 100).toFixed(1)}%`;
const humanize = (value: string) => value.replaceAll('_', ' ');
export { matchModeLabel };
export function reasonLabel(reason: string) {
  const reasons: Record<string, string> = {
    baseline_requested: 'Baseline selected',
    semantic_disabled: 'Semantic inference disabled',
    model_unavailable_or_unverified: 'Local model unavailable or unverified',
    model_runtime_unavailable: 'Local inference runtime unavailable',
    semantic_inference_failed: 'Local inference failed',
    safe_projection_empty: 'Insufficient safe responsibility text',
    safe_projection_limit: 'Safe text exceeds processing limits',
    ranking_common_baseline: 'Common baseline for this comparison',
    available: 'Local semantic inference available',
    no_experience_requirement: 'No explicit positive duration requirement',
    experience_context_unknown: 'Relevant experience context unclear',
    experience_unknown: 'Experience information unknown',
    experience_incomplete: 'Relevant work dates or context incomplete',
    known_zero_relevant_experience: 'No relevant months recorded',
    recorded_relevant_experience: 'Recorded relevant work months',
  };
  return reasons[reason] || humanize(reason);
}

function FactorChart({ factors }: { factors: Factor[] }) {
  const data = factors.map((factor) => ({
    label: factorLabels[factor.key],
    points: Number(factor.contribution.toFixed(2)),
    maximum: 100 * factor.active_weight,
  }));
  return (
    <div className="match-chart" role="img" aria-label="Weighted factor contributions chart">
      <ResponsiveContainer width="100%" height={220} minWidth={0}>
        <BarChart
          accessibilityLayer={false}
          data={data}
          layout="vertical"
          margin={{ left: 0, right: 16, top: 5, bottom: 5 }}
        >
          <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 100]}
            tick={{ fill: 'var(--muted)', fontSize: 11 }}
            unit=" pts"
          />
          <YAxis
            type="category"
            width={125}
            dataKey="label"
            tick={{ fill: 'var(--text)', fontSize: 11 }}
          />
          <Tooltip
            formatter={(value) => [`${Number(value).toFixed(2)} pts`, 'Contribution']}
            contentStyle={{
              background: 'var(--surface)',
              borderColor: 'var(--border)',
              color: 'var(--text)',
            }}
          />
          <Bar
            dataKey="points"
            fill="var(--primary)"
            radius={[0, 4, 4, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MatchReport({ match }: { match: Match }) {
  const required = match.gaps.filter((item) => item.priority === 'required');
  const matched = required.filter((item) => item.status === 'matched').length;
  const missing = match.gaps.filter((item) => item.status !== 'matched');
  const contributors = [...match.factors]
    .filter((item) => item.contribution > 0)
    .sort((a, b) => b.contribution - a.contribution)
    .slice(0, 3);
  return (
    <div className="match-report">
      <section className="card profile-section" aria-labelledby="match-heading">
        <div className="resume-section-heading">
          <div>
            <h2 id="match-heading">Compatibility report</h2>
            <p>
              {match.job_title}
              {match.company ? ` · ${match.company}` : ''}
            </p>
          </div>
          <span className="evidence-badge">{matchModeLabel(match.mode)}</span>
        </div>
        {match.stale && (
          <p className="match-warning" role="status">
            Outdated result. Recalculate using the current reviewed profile and job.
          </p>
        )}
        <div className="match-score-summary">
          <div className="match-score-number">
            <strong>{Number(match.score).toFixed(2)}</strong>
            <span> / 100</span>
            <p>Compatibility score</p>
          </div>
          <div>
            <strong>
              {matched} of {required.length}
            </strong>
            <p>Required skills matched</p>
          </div>
          <div>
            <strong>
              {match.experience.known_months ?? 'Unknown'}
              {match.experience.known_months !== null ? ' months' : ''}
            </strong>
            <p>
              {match.experience.required_months
                ? `Relevant work · ${match.experience.required_months} requested`
                : 'No duration requirement'}
            </p>
          </div>
        </div>
        <progress max={100} value={Number(match.score)} aria-label="Compatibility score" />
        <p className="card-detail">
          Alignment of recorded evidence with the selected job requirements. Scores measure the
          documented factors.
        </p>
        <p className={match.mode === 'baseline' ? 'match-warning' : 'notice'}>
          {match.mode === 'baseline'
            ? `Semantic similarity unavailable in this result. ${reasonLabel(match.semantic_reason)}. Active weights are normalized.`
            : `MiniLM used ${match.semantic.candidate_phrases} candidate and ${match.semantic.job_phrases} job responsibility phrases. Local inference.`}
        </p>
      </section>
      <section className="card profile-section">
        <h2>Factor contributions</h2>
        <p className="card-detail">
          Points add up to the stored compatibility score, using active weights.
        </p>
        <FactorChart factors={match.factors} />
        <div className="factor-list">
          {match.factors.map((factor) => (
            <article key={factor.key} className="factor-row">
              <div>
                <h3>{factorLabels[factor.key]}</h3>
                <p>{reasonLabel(factor.reason_code)}</p>
              </div>
              <div>
                <strong>{factor.value === null ? 'N/A' : asPercent(factor.value)}</strong>
                <p>Factor value</p>
              </div>
              <div>
                <strong>{asPercent(factor.active_weight)}</strong>
                <p>Active weight</p>
              </div>
              <div>
                <strong>{factor.contribution.toFixed(2)} pts</strong>
                <p>Contribution</p>
              </div>
            </article>
          ))}
        </div>
        <p className="card-detail">
          Scoring configuration {match.config_version} · {match.as_of_month}
          {match.model_revision ? ` · model ${match.model_revision.slice(0, 8)}` : ''}
        </p>
      </section>
      <section className="card profile-section">
        <h2>Matched and missing skills</h2>
        <p className="card-detail">
          Evidence strength reflects recorded claims. Confirmed self-reported and resume-reported
          claims contribute 0.75. Assessment evidence contributes 0.50 for partial knowledge or 1.00
          for a pass.
        </p>
        {(['required', 'preferred'] as const).map((priority) => (
          <div key={priority} className="match-skill-group">
            <h3>{priority === 'required' ? 'Required skills' : 'Preferred skills'}</h3>
            {!match.gaps.some((gap) => gap.priority === priority) && (
              <p className="empty-inline">No {priority} skills specified.</p>
            )}
            <div className="match-skill-list">
              {match.gaps
                .filter((gap) => gap.priority === priority)
                .map((gap) => (
                  <article className="match-skill-row" key={gap.skill_id}>
                    <div>
                      <strong>{gap.name}</strong>
                      <p>
                        {gap.evidence_types.length
                          ? gap.evidence_types
                              .map((source) =>
                                source === 'manual'
                                  ? 'Self-reported'
                                  : source === 'resume_confirmed'
                                    ? 'Resume-reported · reviewed'
                                    : source === 'assessment'
                                      ? 'Assessment evidence'
                                      : 'Resume-reported · unconfirmed',
                              )
                              .join(' · ')
                          : 'No recorded evidence'}
                      </p>
                    </div>
                    <span className={`match-status ${gap.status}`}>{gap.status}</span>
                    <strong>{gap.strength.toFixed(2)}</strong>
                  </article>
                ))}
            </div>
          </div>
        ))}
      </section>
      <section className="card profile-section">
        <h2>Experience alignment</h2>
        <p>
          {match.experience.required_months
            ? `The job requests ${match.experience.required_months} months of relevant experience. ${match.experience.known_months === null ? 'Relevant recorded duration is unknown.' : `${match.experience.known_months} distinct relevant months were found in reviewed work records.`}`
            : 'No explicit positive experience minimum was confirmed.'}
        </p>
        <p className="card-detail">
          {reasonLabel(match.experience.reason)}. Overlapping calendar months count once; current
          incomplete month is excluded.
        </p>
      </section>
      <section className="card profile-section">
        <h2>Recommendations and limitations</h2>
        {contributors.length > 0 && (
          <>
            <h3>Largest positive contributors</h3>
            <ul className="resume-recommendations">
              {contributors.map((factor) => (
                <li key={factor.key}>
                  {factorLabels[factor.key]} · {factor.contribution.toFixed(2)} points
                </li>
              ))}
            </ul>
          </>
        )}
        {missing.length > 0 && (
          <>
            <h3>Important requirements to review</h3>
            <ul className="resume-recommendations">
              {missing.slice(0, 8).map((gap) => (
                <li key={gap.skill_id}>
                  {gap.name} ({gap.priority}) —{' '}
                  {gap.status === 'missing' ? 'no recorded evidence' : 'limited recorded evidence'}
                </li>
              ))}
            </ul>
          </>
        )}
        <h3>Result limitations</h3>
        <ul className="resume-recommendations">
          {match.limitations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
