import { useMemo, useState } from "react";
import { ApiError, getLexicon } from "../api";
import type { Lexicon } from "../types";

/**
 * The dictionary the score actually rests on, in the product rather than only in
 * the README. A skill the dictionary does not know is invisible to every number
 * on this page, so the list is the honest limit of the tool and it belongs where
 * a user can see it.
 */
function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** A whole-word, case-insensitive search of the resume for a term the user names.
 *  Deliberately not folded into the score: the score is the dictionary's matching,
 *  and this is a separate answer to a separate question. */
function findTerm(lines: string[], term: string): { line: string; lineIndex: number } | null {
  const pattern = new RegExp(`(?<![\\w+#])${escapeRegExp(term)}(?![\\w+#])`, "i");
  for (let index = 0; index < lines.length; index += 1) {
    if (pattern.test(lines[index])) return { line: lines[index], lineIndex: index };
  }
  return null;
}

export function TaxonomyPanel({ resumeText }: { resumeText: string }) {
  const [lexicon, setLexicon] = useState<Lexicon | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState("");
  const [terms, setTerms] = useState("");

  const resumeLines = useMemo(() => resumeText.split("\n"), [resumeText]);
  const termResults = useMemo(
    () =>
      terms
        .split(",")
        .map((term) => term.trim())
        .filter(Boolean)
        .slice(0, 12)
        .map((term) => ({ term, found: findTerm(resumeLines, term) })),
    [terms, resumeLines],
  );

  async function load() {
    setBusy(true);
    setError(null);
    try {
      setLexicon(await getLexicon());
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The dictionary could not be loaded.");
    } finally {
      setBusy(false);
    }
  }

  const query = filter.trim().toLowerCase();
  const entries = (lexicon?.entries ?? []).filter(
    (entry) =>
      !query ||
      entry.skill.toLowerCase().includes(query) ||
      entry.category.toLowerCase().includes(query) ||
      entry.aliases.some((alias) => alias.toLowerCase().includes(query)),
  );

  return (
    <div className="card">
      <div className="card__head">
        <div>
          <p className="card__title">What it can recognise</p>
          <p className="card__meta">
            The dictionary the score rests on. A skill that is not here cannot be found, so it does not count for or
            against the resume. That is the limit of matching by name, and it is worth knowing before trusting a number.
          </p>
        </div>
        {lexicon ? null : (
          <button type="button" className="button button--small" onClick={() => void load()} disabled={busy}>
            {busy ? "Loading…" : "Show the dictionary"}
          </button>
        )}
      </div>

      {error ? (
        <p className="status status--error" role="alert">
          {error}
        </p>
      ) : null}

      {lexicon ? (
        <>
          <div className="eval-grid">
            <div className="eval-stat">
              <span className="eval-stat__label">Skills</span>
              <span className="eval-stat__value">{lexicon.skills}</span>
              <span className="eval-stat__hint">named entries</span>
            </div>
            <div className="eval-stat">
              <span className="eval-stat__label">Aliases</span>
              <span className="eval-stat__value">{lexicon.aliases}</span>
              <span className="eval-stat__hint">spellings that map to them</span>
            </div>
            <div className="eval-stat">
              <span className="eval-stat__label">Categories</span>
              <span className="eval-stat__value">{Object.keys(lexicon.categories).length}</span>
              <span className="eval-stat__hint">groups on the score card</span>
            </div>
            <div className="eval-stat">
              <span className="eval-stat__label">Implied</span>
              <span className="eval-stat__value">{Object.keys(lexicon.implies).length}</span>
              <span className="eval-stat__hint">e.g. PostgreSQL counts for SQL</span>
            </div>
          </div>

          <div className="taxonomy-extra">
            <p className="card__title">A skill the dictionary may not list</p>
            <p className="card__meta">
              Anything already in the dictionary above is already counted. Use this for the terms it does not know, to
              see whether the resume names them. This search is not part of the score: the score is the dictionary's
              matching, and this is a separate answer shown beside it, never folded into it.
            </p>
            <label className="sr-only" htmlFor="taxonomy-terms">
              Skills to look for in the resume, comma separated
            </label>
            <input
              id="taxonomy-terms"
              className="input"
              type="text"
              placeholder="Comma separated, e.g. Salesforce, dbt Cloud, Looker"
              value={terms}
              onChange={(event) => setTerms(event.target.value)}
            />
            {!resumeText.trim() ? (
              <p className="method">Paste or load a resume above, then the terms are searched in it.</p>
            ) : termResults.length === 0 ? (
              <p className="method">No terms yet. Nothing is searched until you name one.</p>
            ) : (
              <ul className="taxonomy-extra__list">
                {termResults.map(({ term, found }) => (
                  <li key={term} className="taxonomy-extra__row">
                    <span className="taxonomy-extra__term">{term}</span>
                    {found ? (
                      <span className="quote">
                        line {found.lineIndex + 1}: {found.line}
                      </span>
                    ) : (
                      <span className="method">The resume never names it. That is outside the score either way.</span>
                    )}
                  </li>
                ))}
              </ul>
            )}
            <p className="method">Not part of the score. Nothing here is sent anywhere: the search runs in this page.</p>
          </div>
          <label className="sr-only" htmlFor="taxonomy-filter">
            Filter the dictionary
          </label>
          <input
            id="taxonomy-filter"
            className="input"
            type="search"
            placeholder="Filter by skill, category or alias — try kubernetes, sql, terraform"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
          <p className="method" role="status" aria-live="polite">
            {entries.length} of {lexicon.skills} shown
            {query ? ` for “${filter.trim()}”` : ""}.
          </p>

          <div className="table-scroll">
            <table className="table table--stack">
              <thead>
                <tr>
                  <th scope="col">Skill</th>
                  <th scope="col">Category</th>
                  <th scope="col">Also matches</th>
                </tr>
              </thead>
              <tbody>
                {entries.map((entry) => (
                  <tr key={entry.skill}>
                    <td data-label="Skill">
                      <strong>{entry.skill}</strong>
                    </td>
                    <td data-label="Category">{entry.category}</td>
                    <td data-label="Also matches" className="aliases">
                      {entry.aliases.join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {entries.length === 0 ? (
            <p className="method">
              Nothing in the dictionary matches “{filter.trim()}”. If that is a skill the job asks for, this tool cannot
              see it, and the score will treat it as absent.
            </p>
          ) : null}
        </>
      ) : null}
    </div>
  );
}
