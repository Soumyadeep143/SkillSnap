import { useRef, useState } from "react";

export function InputPanel({
  title,
  hint,
  text,
  onText,
  file,
  onFile,
  placeholder,
  sampleButton,
}: {
  title: string;
  hint: string;
  text: string;
  onText: (value: string) => void;
  file: File | null;
  onFile: (file: File | null) => void;
  placeholder: string;
  sampleButton?: { label: string; onClick: () => void; busy: boolean };
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function takeFile(candidate: File | null) {
    if (!candidate) return;
    const ok = /\.(pdf|docx|txt|md|text)$/i.test(candidate.name);
    if (!ok) {
      onFile(null);
      return;
    }
    onFile(candidate);
    onText("");
  }

  return (
    <section className="panel" aria-labelledby={`panel-${title.replace(/\s+/g, "-")}`}>
      <div className="panel__head">
        <div>
          <p className="panel__title" id={`panel-${title.replace(/\s+/g, "-")}`}>
            {title}
          </p>
          <p className="panel__hint">{hint}</p>
        </div>
        {sampleButton ? (
          <button type="button" className="button button--small button--ghost" onClick={sampleButton.onClick} disabled={sampleButton.busy}>
            {sampleButton.busy ? "Loading…" : sampleButton.label}
          </button>
        ) : null}
      </div>

      <div
        className={`dropzone${dragging ? " dropzone--active" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          takeFile(event.dataTransfer.files?.[0] ?? null);
        }}
      >
        <span>{file ? "File attached" : "Drop a PDF or DOCX here, or"}</span>
        <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
          {file ? (
            <span className="dropzone__file">
              <strong>{file.name}</strong>
              <button type="button" className="button button--small button--ghost" onClick={() => onFile(null)}>
                Remove
              </button>
            </span>
          ) : (
            <button type="button" className="button button--small" onClick={() => inputRef.current?.click()}>
              choose a file
            </button>
          )}
        </span>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
          className="sr-only"
          aria-label={`${title} file`}
          onChange={(event) => takeFile(event.target.files?.[0] ?? null)}
        />
      </div>

      <label className="sr-only" htmlFor={`text-${title.replace(/\s+/g, "-")}`}>
        {title} text
      </label>
      <textarea
        id={`text-${title.replace(/\s+/g, "-")}`}
        className="textarea"
        value={text}
        placeholder={placeholder}
        onChange={(event) => {
          onText(event.target.value);
          if (file) onFile(null);
        }}
        spellCheck={false}
      />
      <div className="meta-line">
        <span>{text.trim() ? `${text.trim().length.toLocaleString()} characters pasted` : file ? "text will be read from the file" : "empty"}</span>
        <span>PDF or pasted text</span>
      </div>
    </section>
  );
}
