import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, analyze, getEvaluation, getSample } from "./api";
import type { Analysis, Evaluation } from "./types";
import { Header } from "./components/Header";
import { InputPanel } from "./components/InputPanel";
import { ScorePanel } from "./components/ScorePanel";
import { ParseSummary } from "./components/ParseSummary";
import { SectionCoverage } from "./components/SectionCoverage";
import { TaxonomyPanel } from "./components/TaxonomyPanel";
import { DeveloperApi } from "./components/DeveloperApi";
import { downloadReport } from "./report";
import { Buckets } from "./components/Buckets";
import { EvaluationPanel } from "./components/EvaluationPanel";
import { Footer } from "./components/Footer";
import { ErrorState, Status } from "./components/States";

export default function App() {
  const [resumeText, setResumeText] = useState("");
  const [jdText, setJdText] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [jdFile, setJdFile] = useState<File | null>(null);

  const [status, setStatus] = useState<"idle" | "loading" | "ready" | "error">("idle");
  const [result, setResult] = useState<Analysis | null>(null);
  const [error, setError] = useState<string | null>(null);
  // The free API instance sleeps when idle, so a first analysis can take most of a minute.
  // Say so instead of leaving a spinner with no explanation.
  const [slow, setSlow] = useState(false);

  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [evalError, setEvalError] = useState<string | null>(null);
  const [sampleBusy, setSampleBusy] = useState(false);

  const resultsRef = useRef<HTMLDivElement>(null);

  const loadEvaluation = useCallback(async () => {
    setEvalError(null);
    try {
      setEvaluation(await getEvaluation());
    } catch (caught) {
      setEvalError(caught instanceof ApiError ? caught.message : "The evaluation could not be loaded.");
    }
  }, []);

  useEffect(() => {
    void loadEvaluation();
  }, [loadEvaluation]);

  const loadSample = useCallback(async () => {
    setSampleBusy(true);
    try {
      const sample = await getSample();
      setResumeFile(null);
      setJdFile(null);
      setResumeText(sample.resume_text);
      setJdText(sample.jd_text);
      setResult(null);
      setStatus("idle");
      setError(null);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The sample pair could not be loaded.");
      setStatus("error");
    } finally {
      setSampleBusy(false);
    }
  }, []);

  const resumeReady = Boolean(resumeFile) || resumeText.trim().length >= 40;
  const jdReady = Boolean(jdFile) || jdText.trim().length >= 40;

  async function runAnalysis() {
    setStatus("loading");
    setError(null);
    setSlow(false);
    const slowTimer = window.setTimeout(() => setSlow(true), 4000);
    try {
      const payload = await analyze({ resumeFile, resumeText, jdFile, jdText });
      setResult(payload);
      setStatus("ready");
      window.setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The analysis could not be completed.");
      setStatus("error");
    } finally {
      window.clearTimeout(slowTimer);
      setSlow(false);
    }
  }

  return (
    <div id="top">
      <a className="sr-only" href="#main">
        Skip to content
      </a>
      <Header evaluation={evaluation} />

      <main className="shell" id="main">
        <section className="hero">
          <p className="hero__eyebrow">Resume × job description</p>
          <h1 className="hero__title">
            Does the resume <em>prove</em> what the job asks for?
          </h1>
          <p className="hero__lede">
            Paste a resume and a job description. SkillSnap finds every skill the job names, looks for the line of the
            resume that proves it, and quotes that line back. Anything it cannot point at is reported as not proven,
            including a skill that only appears in a bare skills list.
          </p>
        </section>

        <div className="inputs">
          <InputPanel
            title="Resume"
            hint="PDF, or paste the text"
            text={resumeText}
            onText={setResumeText}
            file={resumeFile}
            onFile={setResumeFile}
            placeholder={"EXPERIENCE\n- Built payment services in Python and Flask...\n\nSKILLS\nPython, Flask, PostgreSQL"}
            sampleButton={{ label: "Load a sample pair", onClick: () => void loadSample(), busy: sampleBusy }}
          />
          <InputPanel
            title="Job description"
            hint="PDF, or paste the text"
            text={jdText}
            onText={setJdText}
            file={jdFile}
            onFile={setJdFile}
            placeholder={"Requirements\n- Strong Python experience.\n- Kubernetes in production.\n\nNice to have\n- Kafka"}
          />
        </div>

        <p className="privacy-note">
          Neither document is stored. Both are read in memory for this analysis and discarded when it ends, so there is
          no copy to delete and none to leak. That is why SkillSnap has no account.
        </p>

        <div className="actions">
          <button type="button" className="button button--primary" onClick={() => void runAnalysis()} disabled={!resumeReady || !jdReady || status === "loading"}>
            {status === "loading" ? "Reading both documents…" : "Analyse match"}
          </button>
          <button
            type="button"
            className="button button--ghost"
            onClick={() => {
              setResumeText("");
              setJdText("");
              setResumeFile(null);
              setJdFile(null);
              setResult(null);
              setStatus("idle");
              setError(null);
              setSlow(false);
            }}
          >
            Clear
          </button>
          <Status busy={status === "loading"} error={status === "error"}>
            {status === "loading"
              ? slow
                ? "Still working. The API runs on a free instance that sleeps after 15 minutes without traffic and takes about a minute to wake, so the first analysis after a quiet spell is the slow one. Nothing has failed; the tab can stay in the background."
                : "Extracting lines, matching skills, scoring."
              : !resumeReady || !jdReady
                ? "Both documents need at least 40 characters, or a file."
                : null}
          </Status>
        </div>

        {status === "error" && error ? (
          <div style={{ marginTop: 16 }}>
            <ErrorState title="Analysis failed" message={error} onRetry={() => void runAnalysis()} />
          </div>
        ) : null}

        {result ? (
          <div ref={resultsRef}>
            <section className="section" aria-labelledby="score-heading">
              <div className="section__head">
                <div>
                  <p className="section__eyebrow">01 — Score</p>
                  <h2 className="section__title" id="score-heading">
                    How this resume measures against this job
                  </h2>
                </div>
                <p className="section__hint">
                  {result.job.requirements} skills were recognised in the job description. The arithmetic below is the
                  whole score; there is no hidden component.
                </p>
              </div>
              <ScorePanel result={result} />
              <ParseSummary result={result} />
              <div className="actions">
                <button type="button" className="button" onClick={() => downloadReport(result)}>
                  Download report (.md)
                </button>
                <span className="status">
                  A Markdown file built from what is on this page: the arithmetic, every quoted line, and what the score
                  is not. Nothing is uploaded again.
                </span>
              </div>
            </section>

            <section className="section" aria-labelledby="buckets-heading">
              <div className="section__head">
                <div>
                  <p className="section__eyebrow">02 — Evidence</p>
                  <h2 className="section__title" id="buckets-heading">
                    Proven, not proven, and the lines behind each match
                  </h2>
                </div>
                <p className="section__hint">
                  Resume sections found: {result.resume.sections.length ? result.resume.sections.join(", ") : "none detected"}.
                </p>
              </div>
              <SectionCoverage result={result} />
              <Buckets result={result} />
            </section>

            {result.warnings.length ? (
              <section className="section" aria-label="Warnings">
                <div className="card">
                  <p className="card__title">Worth knowing about this pair</p>
                  {result.warnings.map((warning) => (
                    <div className="warn" key={warning}>
                      <span className="warn__icon" aria-hidden="true">
                        !
                      </span>
                      <span>{warning}</span>
                    </div>
                  ))}
                </div>
              </section>
            ) : null}

            {result.resume_skills_not_requested.length ? (
              <section className="section" aria-labelledby="extra-heading">
                <div className="section__head">
                  <div>
                    <p className="section__eyebrow">03 — Context</p>
                    <h2 className="section__title" id="extra-heading">
                      On the resume, not asked for
                    </h2>
                  </div>
                  <p className="section__hint">Outside the score. Useful to see what the job description ignored.</p>
                </div>
                <div className="card">
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                    {result.resume_skills_not_requested.map((item) => (
                      <span className="chip" key={item.skill} title={item.line}>
                        {item.skill}
                      </span>
                    ))}
                  </div>
                </div>
              </section>
            ) : null}
          </div>
        ) : null}

        <section className="section" aria-labelledby="eval-heading">
          <div className="section__head">
            <div>
              <p className="section__eyebrow">04 — Measurement</p>
              <h2 className="section__title" id="eval-heading">
                How well this works, measured
              </h2>
            </div>
            <p className="section__hint">
              Every number here is written by running the pipeline over the labelled pairs in the repository, then served
              from that file. Nothing is typed by hand.
            </p>
          </div>
          <EvaluationPanel evaluation={evaluation} error={evalError} onRetry={() => void loadEvaluation()} />
          <TaxonomyPanel resumeText={resumeText} />
        </section>

        <DeveloperApi />

        <Footer />
      </main>
    </div>
  );
}
