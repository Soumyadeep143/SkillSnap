import { API_BASE } from "../api";

/**
 * The developer contract, in the product. Recruitment workflows are usually
 * built by someone else, and they need the shape of the answer before they write
 * code against it. The endpoints listed here are generated from the same
 * document the API serves, so this section cannot describe a route that does not
 * exist.
 */
const ENDPOINTS: { method: string; path: string; purpose: string }[] = [
  { method: "POST", path: "/api/analyze", purpose: "Two documents in, score and evidence out" },
  { method: "GET", path: "/api/openapi.json", purpose: "This contract, machine readable" },
  { method: "GET", path: "/api/health", purpose: "Limits, version, dictionary size" },
  { method: "GET", path: "/api/lexicon", purpose: "Every skill and alias the score can use" },
  { method: "GET", path: "/api/evaluation", purpose: "The measured evaluation, as generated" },
  { method: "GET", path: "/api/sample", purpose: "One bundled resume and posting to try it with" },
];

function baseUrl(): string {
  if (API_BASE) return API_BASE;
  return typeof window === "undefined" ? "" : window.location.origin;
}

export function DeveloperApi() {
  const base = baseUrl();
  const specUrl = `${base}/api/openapi.json`;
  const example = [
    `curl -s ${base}/api/analyze \\`,
    "  -H 'Content-Type: application/json' \\",
    '  -d \'{"resume_text": "...", "jd_text": "..."}\'',
  ].join("\n");

  return (
    <section className="section" aria-labelledby="dev-heading">
      <div className="section__head">
        <div>
          <p className="section__eyebrow">05 — For developers</p>
          <h2 className="section__title" id="dev-heading">
            Use it from a script
          </h2>
        </div>
        <p className="section__hint">
          A JSON API, no key, no account. The contract is served by this deployment, not copied into a wiki.
        </p>
      </div>

      <div className="panel">
        <table className="api-table">
          <caption className="sr-only">API endpoints</caption>
          <thead>
            <tr>
              <th scope="col">Method</th>
              <th scope="col">Path</th>
              <th scope="col">Purpose</th>
            </tr>
          </thead>
          <tbody>
            {ENDPOINTS.map((endpoint) => (
              <tr key={endpoint.path}>
                <td data-label="Method">
                  <code>{endpoint.method}</code>
                </td>
                <td data-label="Path">
                  <code>{endpoint.path}</code>
                </td>
                <td data-label="Purpose">{endpoint.purpose}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <p className="api-note">
          <a href={specUrl} rel="noreferrer">
            OpenAPI contract
          </a>{" "}
          — the fields, the error codes and the limits. Call <code>/api/health</code> first: the hosted API sleeps when
          idle, so the first call may wait for a cold start, and it reports the live per-address limits.
        </p>

        <pre className="api-example">
          <code>{example}</code>
        </pre>

        <p className="api-note api-note--limit">
          Nothing is stored: both documents are held in memory for one request. The score is dictionary-based and
          deterministic, it is not an assessment of a person and not a hiring decision. Do not use it to rank or reject
          candidates; use it to see what a resume does and does not show against one posting.
        </p>
      </div>
    </section>
  );
}
