import { useState } from "react";
import { ApiError, getLexicon } from "../api";
import type { Lexicon } from "../types";

/**
 * The dictionary the score actually rests on, in the product rather than only in
 * the README. A skill the dictionary does not know is invisible to every number
 * on this page, so the list is the honest limit of the tool and it belongs where
 * a user can see it.
 */
export function TaxonomyPanel() {
  const [lexicon, setLexicon] = useState<Lexicon | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState("");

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

          <p className="method">{lexicon.note}</p>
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
