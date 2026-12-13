import type { Analysis } from "./types";

/**
 * A match report the user can keep. Built in the browser from the response the
 * page is already showing, so it adds no request, no storage and no new claim:
 * every line in it is a line that is on the screen.
 */
export function buildReport(result: Analysis): string {
  const { score, job, resume } = result;
  const lines: string[] = [];

  lines.push("# SkillSnap match report", "");
  lines.push(`Generated ${new Date().toISOString().replace("T", " ").slice(0, 19)} UTC by SkillSnap.`, "");
  lines.push(`**Score: ${score.value.toFixed(1)} / 100 — ${score.verdict} match**`, "");
  lines.push("## The arithmetic", "", "```");
  lines.push(`100 × (${score.numerator.toFixed(1)} earned) ÷ (${score.denominator.toFixed(1)} available) = ${score.value.toFixed(1)}`);
  lines.push(`weights: required ${score.weights.required} · preferred ${score.weights.preferred}`);
  lines.push(`credit: proven ${score.credit.proven} · listed-only ${score.credit.listed} · missing ${score.credit.missing}`);
  lines.push("```", "", score.method, "");

  lines.push("## What the parser read", "");
  for (const [label, quality] of [
    ["Resume", resume.parse_quality],
    ["Job description", job.parse_quality],
  ] as const) {
    lines.push(`- **${label}**: ${quality.lines} lines, ${quality.score}/100 (${quality.label}). ${
      quality.sections.length ? `Sections: ${quality.sections.join(", ")}.` : "No sections recognised."
    }`);
    for (const check of quality.checks.filter((item) => !item.passed)) {
      lines.push(`  - failed check, ${check.name}: ${check.detail}`);
    }
  }
  lines.push("");

  lines.push(`## Wanted and proven (${result.proven.length})`, "");
  for (const item of result.proven) {
    lines.push(`### ${item.skill} — ${item.priority}, ${item.category}`);
    const evidence = item.evidence[0];
    if (evidence) {
      lines.push("", `> ${evidence.line}`, "");
      lines.push(`Resume line ${evidence.line_index + 1}${evidence.section ? `, ${evidence.section}` : ""}. Matched “${evidence.matched_text}”.`);
    }
    lines.push("", `Job asks: ${item.jd_line}`, "");
  }

  lines.push(`## Wanted, not proven (${result.not_proven.length})`, "");
  for (const item of result.not_proven) {
    lines.push(`### ${item.skill} — ${item.priority}, ${item.category}`);
    lines.push("", `Job asks: ${item.jd_line}`);
    const evidence = item.evidence[0];
    if (evidence) {
      lines.push("", `Only appearance, line ${evidence.line_index + 1}: “${evidence.line}”. A skills list asserts the skill; it does not show it.`);
    } else {
      lines.push("", "The resume never names this skill.");
    }
    lines.push("");
  }

  if (result.by_category.length) {
    lines.push("## By category", "");
    for (const row of result.by_category) {
      lines.push(`- ${row.category}: ${row.proven}/${row.total} proven (${Math.round(row.ratio * 100)}% of that category's weight)`);
    }
    lines.push("");
  }

  if (result.warnings.length) {
    lines.push("## Warnings", "");
    for (const warning of result.warnings) lines.push(`- ${warning}`);
    lines.push("");
  }

  if (result.resume_skills_not_requested.length) {
    lines.push("## On the resume, not asked for", "");
    lines.push(result.resume_skills_not_requested.map((item) => item.skill).join(", "), "");
  }

  lines.push("---", "");
  lines.push(
    "This score measures one thing: how many of the skills this job description names are demonstrated by a line of this resume. " +
      "It is not an assessment of the person, their experience or their fit, and it is not a hiring decision. " +
      "Matching is dictionary based, so a skill the dictionary does not know is invisible to it.",
    "",
  );
  lines.push("Neither document was stored: SkillSnap reads them in memory for the request and discards them.");
  return lines.join("\n");
}

export function downloadReport(result: Analysis): string {
  const text = buildReport(result);
  const blob = new Blob([text], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  const stamp = new Date().toISOString().slice(0, 10);
  anchor.href = url;
  anchor.download = `skillsnap-match-report-${stamp}.md`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 2000);
  return anchor.download;
}
