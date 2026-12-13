import type { Evaluation } from "../types";

const REPO = "https://github.com/Soumyadeep143/SkillSnap";

export function Header({ evaluation }: { evaluation: Evaluation | null }) {
  return (
    <header className="topbar">
      <div className="topbar__inner">
        <a className="brand" href="#top">
          <span className="brand__mark" aria-hidden="true">
            <svg width="19" height="19" viewBox="0 0 32 32" fill="none">
              <path d="M8 17l5 5 11-11" stroke="#9df0c8" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
          <span>
            <span className="brand__title">SkillSnap</span>
            <span className="brand__sub">Resume ↔ job description, with receipts</span>
          </span>
        </a>
        <span className="spacer" />
        <div className="topbar__meta">
          {evaluation ? (
            <span className="chip chip--proof" title={evaluation.how}>
              <span className="chip__dot" aria-hidden="true" />
              {(evaluation.overall.accuracy * 100).toFixed(1)}% measured accuracy · {evaluation.pairs} pairs
            </span>
          ) : (
            <span className="chip chip--quiet">evaluation loading…</span>
          )}
          <a className="chip chip--quiet" href={REPO} target="_blank" rel="noreferrer noopener">
            Source
          </a>
        </div>
      </div>
    </header>
  );
}
