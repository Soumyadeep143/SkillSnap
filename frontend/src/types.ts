export interface Evidence {
  line_index: number;
  line: string;
  kind: "proven" | "listed";
  matched_text: string;
  section: string | null;
}

export interface MatchItem {
  skill: string;
  category: string;
  priority: "required" | "preferred";
  weight: number;
  credit: number;
  status: "proven" | "listed_only" | "missing";
  jd_line: string;
  jd_line_index: number;
  jd_matched_text: string;
  priority_source: string;
  evidence: Evidence[];
}

export interface ParseCheck {
  name: string;
  passed: boolean;
  penalty: number;
  detail: string;
}

export interface ParseQuality {
  score: number;
  label: "high" | "partial" | "low";
  lines: number;
  sections: string[];
  checks: ParseCheck[];
  method: string;
}

export interface Analysis {
  resume: { name: string | null; chars: number; lines: number; sections: string[]; parse_quality: ParseQuality };
  job: {
    name: string | null;
    chars: number;
    lines: number;
    requirements: number;
    required: number;
    preferred: number;
    parse_quality: ParseQuality;
  };
  score: {
    value: number;
    numerator: number;
    denominator: number;
    verdict: string;
    weights: Record<string, number>;
    credit: Record<string, number>;
    bands: [number, string][];
    method: string;
    counts: { proven: number; not_proven: number; missing: number; listed_only: number };
  };
  proven: MatchItem[];
  not_proven: MatchItem[];
  by_category: { category: string; proven: number; total: number; earned: number; weight: number; ratio: number }[];
  resume_skills_not_requested: { skill: string; category: string; line: string; line_index: number }[];
  warnings: string[];
  meta: {
    version: string;
    lexicon: { skills: number; aliases: number; note: string };
    analysed_at: string;
    retention: string;
  };
}

export interface EvaluationPair {
  id: string;
  title: string;
  skills_compared: number;
  correct: number;
  accuracy: number;
  proven_precision: number;
  proven_recall: number;
  proven_f1: number;
  score: number;
  verdict: string;
  mismatches: { skill: string; expected: string | null; got: string | null }[];
  pdf_roundtrip: { identical_buckets: boolean; differences: string[] };
}

export interface Evaluation {
  generated_at: string;
  version: string;
  git_commit: string;
  fixture_file: string;
  pairs: number;
  duration_ms: number;
  overall: {
    skills_compared: number;
    correct: number;
    accuracy: number;
    mean_pair_accuracy: number;
    mean_proven_precision: number;
    mean_proven_recall: number;
    mean_proven_f1: number;
    pdf_roundtrip_pass: number;
    pairs_with_mismatch: number;
  };
  results: EvaluationPair[];
  how: string;
}

export interface Sample {
  id: string;
  title: string;
  resume_text: string;
  jd_text: string;
  note: string;
}

export interface LexiconEntry {
  skill: string;
  category: string;
  aliases: string[];
}

export interface Lexicon {
  skills: number;
  aliases: number;
  categories: Record<string, number>;
  implies: Record<string, string[]>;
  note: string;
  entries: LexiconEntry[];
}
