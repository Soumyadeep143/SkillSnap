export function Footer() {
  return (
    <footer className="footer">
      <div className="footer__row">
        <span>
          Matching is dictionary based: a skill is found only if the text names it, and every match shows the characters
          that produced it. No language model is involved in the score.
        </span>
        <a href="https://github.com/Soumyadeep143/SkillSnap" target="_blank" rel="noreferrer noopener">
          Repository
        </a>
      </div>
      <div className="footer__row">
        <span>
          Known limits: single-letter language names (R) and very short ones (Go) are not matched, because matching them
          fires on ordinary prose. Skills outside the dictionary are invisible to the score. A resume that lists a skill
          without context is treated as unproven, by design.
        </span>
        <span>API: /api/health · /api/evaluation</span>
      </div>
    </footer>
  );
}
