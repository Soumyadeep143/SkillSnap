import type { Analysis } from "../types";

/**
 * Which parts of the resume actually carried the evidence.
 *
 * Derived on the page from the response: every proven match already names the
 * section its quoted line sits in. A section with nothing proven is not a
 * failure, but it is worth seeing, because it is where the resume is talking
 * about something this job did not ask for.
 */
export function SectionCoverage({ result }: { result: Analysis }) {
  const bySection = new Map<string, number>();
  for (const item of result.proven) {
    const section = item.evidence[0]?.section ?? "no section heading";
    bySection.set(section, (bySection.get(section) ?? 0) + 1);
  }

  const known = result.resume.sections.filter((section) => section !== "preferred");
  const sections = Array.from(new Set([...known, ...bySection.keys()]));
  if (!sections.length) return null;

  const rows = sections
    .map((section) => ({ section, proven: bySection.get(section) ?? 0 }))
    .sort((a, b) => b.proven - a.proven || a.section.localeCompare(b.section));

  return (
    <div className="coverage">
      <p className="coverage__title">
        Where the evidence came from <span className="coverage__hint">counted from the quoted lines above</span>
      </p>
      <ul className="coverage__list">
        {rows.map((row) => (
          <li className="coverage__row" key={row.section}>
            <span className="coverage__section">{row.section}</span>
            <span className="coverage__bar" aria-hidden="true">
              <span
                className="coverage__fill"
                style={{ width: `${Math.round((row.proven / Math.max(1, result.proven.length)) * 100)}%` }}
              />
            </span>
            <span className="coverage__count">
              {row.proven === 1 ? "1 skill" : `${row.proven} skills`}
              {row.proven === 0 ? " · nothing proven here" : ""}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
