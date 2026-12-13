import type { Analysis } from "../types";

/** What the parser actually read, with the rules that produced the score. */
export function ParseSummary({ result }: { result: Analysis }) {
  const documents = [
    { label: "Resume", quality: result.resume.parse_quality },
    { label: "Job description", quality: result.job.parse_quality },
  ];

  return (
    <div className="card">
      <div className="card__head">
        <div>
          <p className="card__title">What the parser read</p>
          <p className="card__meta">
            A low score here means the text did not arrive cleanly, so read the matches with care. The rules behind the
            number are printed below it.
          </p>
        </div>
      </div>

      <div className="parse-grid">
        {documents.map(({ label, quality }) => {
          const failed = quality.checks.filter((check) => !check.passed);
          return (
            <div className="parse-doc" key={label}>
              <div className="parse-doc__head">
                <span className="parse-doc__label">{label}</span>
                <span className="parse-doc__score" data-label={quality.label}>
                  {quality.score}
                  <span className="parse-doc__of">/100</span>
                </span>
              </div>
              <span className="parse-doc__meta">
                {quality.lines} lines · {quality.sections.length ? quality.sections.join(", ") : "no sections recognised"}
              </span>
              <span className="parse-doc__label2">{quality.label} confidence</span>
              {failed.length ? (
                <ul className="parse-doc__misses">
                  {failed.map((check) => (
                    <li key={check.name}>
                      <b>{check.name}</b>: {check.detail}
                    </li>
                  ))}
                </ul>
              ) : (
                <span className="parse-doc__ok">Every parsing check passed.</span>
              )}
            </div>
          );
        })}
      </div>

      <p className="method">{result.resume.parse_quality.method}</p>
    </div>
  );
}
