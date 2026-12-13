import type { Analysis, MatchItem } from "../types";

function PriorityTag({ priority }: { priority: MatchItem["priority"] }) {
  return <span className={`tag tag--${priority}`}>{priority}</span>;
}

function ProvenCard({ item }: { item: MatchItem }) {
  const best = item.evidence[0];
  return (
    <article className="match match--proven">
      <div className="match__head">
        <span className="match__skill">{item.skill}</span>
        <span className="match__tags">
          <span className="tag">{item.category}</span>
          <PriorityTag priority={item.priority} />
        </span>
      </div>
      {best ? (
        <>
          <div className="quote">{best.line}</div>
          <span className="quote__where">
            resume line {best.line_index + 1}
            {best.section ? ` · ${best.section}` : ""} · matched “{best.matched_text}”
          </span>
        </>
      ) : null}
      <span className="jd-line">
        Job asks: <b>{item.jd_line}</b>
      </span>
    </article>
  );
}

/** What proving this requirement would add, from the stated formula:
 *  100 × weight × (1 − credit) ÷ the denominator already printed on the page.
 *  Arithmetic, not advice. */
function pointsFor(item: MatchItem, denominator: number): number {
  if (denominator <= 0) return 0;
  return (100 * item.weight * (1 - item.credit)) / denominator;
}

function GapCard({ item, denominator }: { item: MatchItem; denominator: number }) {
  const weak = item.evidence[0];
  return (
    <article className="match match--gap">
      <div className="match__head">
        <span className="match__skill">{item.skill}</span>
        <span className="match__tags">
          <span className="tag">{item.status === "listed_only" ? "listed only" : "no line"}</span>
          <PriorityTag priority={item.priority} />
        </span>
      </div>
      <span className="jd-line">
        Job asks: <b>{item.jd_line}</b>
      </span>
      <span className="gap-value">
        Proving this adds {pointsFor(item, denominator).toFixed(1)} points
        {item.priority === "preferred" ? " (preferred, so it weighs less)" : ""}
      </span>
      {weak ? (
        <>
          <div className="quote quote--weak">{weak.line}</div>
          <span className="quote__where">
            Only appearance: resume line {weak.line_index + 1}, a bare skills list. A list asserts the skill; it does
            not show it.
          </span>
        </>
      ) : (
        <span className="quote__where">The resume never names this skill.</span>
      )}
    </article>
  );
}

export function Buckets({ result }: { result: Analysis }) {
  const ledger = result.proven.filter((item) => item.evidence[0]);

  return (
    <div className="buckets">
      <section className="bucket" aria-labelledby="proven-heading">
        <div className="bucket__head">
          <span className="bucket__title" id="proven-heading">
            <span className="bucket__dot bucket__dot--proven" aria-hidden="true" />
            Wanted and proven
          </span>
          <span className="bucket__count">{result.proven.length}</span>
        </div>
        {result.proven.length ? (
          result.proven.map((item) => <ProvenCard key={item.skill} item={item} />)
        ) : (
          <p className="method">Nothing in the job description found a line of proof in the resume.</p>
        )}
      </section>

      <section className="bucket" aria-labelledby="gap-heading">
        <div className="bucket__head">
          <span className="bucket__title" id="gap-heading">
            <span className="bucket__dot bucket__dot--gap" aria-hidden="true" />
            Wanted, not proven
          </span>
          <span className="bucket__count">{result.not_proven.length}</span>
        </div>
        {result.not_proven.length ? (
          <>
            <p className="gap-total">
              Closing every gap below is worth up to{" "}
              <b>{Math.min(100 - result.score.value, result.not_proven.reduce((total, item) => total + pointsFor(item, result.score.denominator), 0)).toFixed(1)} points</b>{" "}
              on this scale. Arithmetic from the formula above, not a prediction that the job would be offered.
            </p>
            {result.not_proven.map((item) => (
              <GapCard key={item.skill} item={item} denominator={result.score.denominator} />
            ))}
          </>
        ) : (
          <p className="method">Every skill the job named is proven by a resume line.</p>
        )}
      </section>

      <section className="bucket" aria-labelledby="ledger-heading">
        <div className="bucket__head">
          <span className="bucket__title" id="ledger-heading">
            <span className="bucket__dot bucket__dot--ledger" aria-hidden="true" />
            Evidence ledger
          </span>
          <span className="bucket__count">{ledger.length}</span>
        </div>
        {ledger.length ? (
          <div className="ledger">
            {ledger.map((item) => (
              <div className="ledger__row" key={item.skill}>
                <span className="ledger__skill">
                  {item.skill}
                  <span className="ledger__num">line {item.evidence[0].line_index + 1}</span>
                </span>
                <span className="ledger__line">“{item.evidence[0].line}”</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="method">No quoted lines to show for this pair.</p>
        )}
      </section>
    </div>
  );
}
