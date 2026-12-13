import type { Evaluation } from "../types";
import { ErrorState, Skeleton } from "./States";

export function EvaluationPanel({ evaluation, error, onRetry }: { evaluation: Evaluation | null; error: string | null; onRetry: () => void }) {
  if (error) {
    return <ErrorState title="Evaluation unavailable" message={error} onRetry={onRetry} />;
  }
  if (!evaluation) {
    return (
      <div style={{ display: "grid", gap: 10 }} aria-busy="true">
        <Skeleton className="skeleton--block" />
        <Skeleton className="skeleton--line" />
      </div>
    );
  }

  const overall = evaluation.overall;
  return (
    <div className="card">
      <div className="card__head">
        <div>
          <p className="card__title">Measured on a labelled test set</p>
          <p className="card__meta">
            {evaluation.pairs} pairs · {overall.skills_compared} skills compared · generated {new Date(evaluation.generated_at).toLocaleString()} ·
            commit {evaluation.git_commit} · {evaluation.duration_ms} ms
          </p>
        </div>
      </div>

      <div className="eval-grid">
        <div className="eval-stat">
          <span className="eval-stat__label">Bucket accuracy</span>
          <span className="eval-stat__value">{(overall.accuracy * 100).toFixed(1)}%</span>
          <span className="eval-stat__hint">
            {overall.correct}/{overall.skills_compared} skills
          </span>
        </div>
        <div className="eval-stat">
          <span className="eval-stat__label">Proven precision</span>
          <span className="eval-stat__value">{(overall.mean_proven_precision * 100).toFixed(0)}%</span>
          <span className="eval-stat__hint">matches that were right</span>
        </div>
        <div className="eval-stat">
          <span className="eval-stat__label">Proven recall</span>
          <span className="eval-stat__value">{(overall.mean_proven_recall * 100).toFixed(0)}%</span>
          <span className="eval-stat__hint">matches it found</span>
        </div>
        <div className="eval-stat">
          <span className="eval-stat__label">PDF round-trip</span>
          <span className="eval-stat__value">
            {overall.pdf_roundtrip_pass}/{evaluation.pairs}
          </span>
          <span className="eval-stat__hint">same result from the PDF path</span>
        </div>
      </div>

      <div className="table-scroll">
        <table className="table table--stack">
          <thead>
            <tr>
              <th scope="col">Pair</th>
              <th scope="col" className="num">Accuracy</th>
              <th scope="col" className="num">Score</th>
              <th scope="col">Verdict</th>
              <th scope="col">PDF</th>
              <th scope="col">Misses</th>
            </tr>
          </thead>
          <tbody>
            {evaluation.results.map((row) => (
              <tr key={row.id}>
                <td data-label="Pair">
                  <span>
                    <strong>{row.id}</strong>
                    <div style={{ color: "var(--muted-2)", fontSize: 11 }}>{row.title}</div>
                  </span>
                </td>
                <td className="num" data-label="Accuracy">{(row.accuracy * 100).toFixed(1)}%</td>
                <td className="num" data-label="Score">{row.score.toFixed(1)}</td>
                <td data-label="Verdict">{row.verdict}</td>
                <td className={row.pdf_roundtrip.identical_buckets ? "pass" : "fail"} data-label="PDF">
                  {row.pdf_roundtrip.identical_buckets ? "same" : row.pdf_roundtrip.differences.join(", ")}
                </td>
                <td data-label="Misses">
                  {row.mismatches.length ? (
                    <span className="mismatch">
                      {row.mismatches
                        .map((miss) => `${miss.skill}: labelled ${miss.expected ?? "not a requirement"}, got ${miss.got ?? "nothing"}`)
                        .join(" · ")}
                    </span>
                  ) : (
                    <span style={{ color: "var(--muted-2)" }}>none</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="method">{evaluation.how}</p>
      <p className="method">
        Caveat: these {evaluation.pairs} pairs and {overall.skills_compared} skill labels were written alongside the
        skill dictionary. This measures the pipeline against my own labels, not against a public benchmark, and it is
        small. The misses shown above are real and left in.
      </p>
    </div>
  );
}
