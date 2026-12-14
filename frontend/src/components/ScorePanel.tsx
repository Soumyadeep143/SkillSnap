import type { Analysis } from "../types";

export function ScorePanel({ result }: { result: Analysis }) {
  const { score } = result;
  return (
    <div className="card">
      <div className="card__head">
        <div>
          <p className="card__title">Match score</p>
          <p className="card__meta">
            {result.job.requirements} skills required by the job · {result.job.required} required · {result.job.preferred} preferred
          </p>
        </div>
      </div>

      <div className="score">
        <div>
          <div className="score__value">{score.value.toFixed(1)}</div>
          <div className="score__of">out of 100</div>
          <span className="score__verdict" data-v={score.verdict}>
            {score.verdict} match
          </span>
        </div>

        <div style={{ display: "grid", gap: 10 }}>
          <p className="formula">
            {`100 × (${score.numerator.toFixed(1)} earned) ÷ (${score.denominator.toFixed(1)} available) = ${score.value.toFixed(1)}\n`}
            {`weights: required ${score.weights.required} · preferred ${score.weights.preferred}   credit: proven ${score.credit.proven} · listed-only ${score.credit.listed} · missing ${score.credit.missing}`}
          </p>
          <p className="method">{score.method}</p>
          <p className="method">
            Bands:{" "}
            {score.bands
              .map(([threshold, label]) => (threshold > 0 ? `${threshold.toFixed(0)} and above reads ${label}` : `below that reads ${label}`))
              .join(", ")}
            . The score is about the skills this job names, and nothing else.
          </p>
          <div className="counts">
            <div className="count">
              <span className="count__value">{score.counts.proven}</span>
              <span className="count__label">proven</span>
            </div>
            <div className="count">
              <span className="count__value">{score.counts.missing}</span>
              <span className="count__label">no line</span>
            </div>
            <div className="count">
              <span className="count__value">{score.counts.listed_only}</span>
              <span className="count__label">listed only</span>
            </div>
            <div className="count">
              <span className="count__value">{result.resume.lines}</span>
              <span className="count__label">resume lines</span>
            </div>
          </div>
        </div>
      </div>

      {result.by_category.length ? (
        <div className="bars">
          {result.by_category.map((row) => (
            <div className="bar-row" key={row.category}>
              <span>
                {row.category} <span style={{ color: "var(--muted-2)" }}>({row.proven}/{row.total})</span>
              </span>
              <span className="bar">
                <span className="bar__fill" style={{ width: `${Math.round(row.ratio * 100)}%` }} />
              </span>
              <span className="bar-row__value">{Math.round(row.ratio * 100)}%</span>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
