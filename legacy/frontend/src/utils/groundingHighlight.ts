import type { GenerateRequest } from "../types";

const STOPWORDS = new Set(
  "the a an and or of for to in on with is are this that your you it its be as by at from can".split(
    " "
  )
);

export type TokenStatus =
  | "grounded-number"
  | "grounded-word"
  | "novel-number"
  | "novel-word"
  | "stopword";

export interface HighlightToken {
  text: string;
  status: TokenStatus;
  source?: string;
}

interface SourceEntry {
  label: string;
  words: Set<string>;
  numbers: Set<string>;
  squashed: string;
}

function buildSourceEntries(form: GenerateRequest): SourceEntry[] {
  const fields: Array<{ label: string; value: string }> = [
    { label: "Title", value: form.title },
    { label: "Brand", value: form.brand },
    { label: "Category", value: form.product_type },
    { label: "Part Number", value: form.part_number },
    { label: "Model Number", value: form.model_number },
    { label: "Material", value: form.material },
    { label: "Color/Finish", value: form.color },
    { label: "Specifications", value: form.specs_text },
    ...form.features.map((feat, idx) => ({
      label: `Feature #${idx + 1}`,
      value: feat,
    })),
  ];

  return fields
    .filter((f) => f.value.trim().length > 0)
    .map((f) => {
      const lower = f.value.toLowerCase();
      return {
        label: f.label,
        words: new Set(
          (lower.match(/[a-z0-9]+/g) ?? []).filter((w) => !STOPWORDS.has(w))
        ),
        numbers: new Set(lower.match(/\d+(?:\.\d+)?/g) ?? []),
        squashed: lower.replace(/[^a-z0-9]/g, ""),
      };
    });
}

export function analyzeGeneratedTokens(
  text: string,
  form: GenerateRequest
): HighlightToken[] {
  const sources = buildSourceEntries(form);
  const allNumbers = new Set(sources.flatMap((s) => [...s.numbers]));
  const parts = text.split(/(\s+)/);

  return parts.map((part) => {
    if (!part.trim()) {
      return { text: part, status: "stopword" };
    }
    const lower = part.toLowerCase();
    const numMatches = lower.match(/\d+(?:\.\d+)?/g);
    if (numMatches && numMatches.length > 0) {
      const partSquashed = lower.replace(/[^a-z0-9]/g, "");
      const matchedSources = sources
        .filter(
          (s) =>
            numMatches.every((n) => s.numbers.has(n)) ||
            (partSquashed.length >= 3 && s.squashed.includes(partSquashed))
        )
        .map((s) => s.label);

      const allNumsGrounded = numMatches.every((n) => allNumbers.has(n));
      return {
        text: part,
        status:
          matchedSources.length > 0 || allNumsGrounded
            ? "grounded-number"
            : "novel-number",
        source:
          matchedSources.length > 0
            ? matchedSources.slice(0, 2).join(", ")
            : allNumsGrounded
            ? "Combined input fields"
            : "Not found in input specs",
      };
    }

    const alphaWords = lower.match(/[a-z0-9]+/g) ?? [];
    const contentWords = alphaWords.filter((w) => !STOPWORDS.has(w));
    if (contentWords.length === 0) {
      return { text: part, status: "stopword" };
    }
    const matchedSources = sources
      .filter((s) => contentWords.some((w) => s.words.has(w)))
      .map((s) => s.label);

    return {
      text: part,
      status: matchedSources.length > 0 ? "grounded-word" : "novel-word",
      source:
        matchedSources.length > 0
          ? matchedSources.slice(0, 2).join(", ")
          : "Novel phrasing",
    };
  });
}

export interface DiffChunk {
  text: string;
  kind: "same" | "added" | "removed";
}

export function computeWordDiff(baseline: string, candidate: string): DiffChunk[] {
  const a = baseline.trim().split(/\s+/).filter(Boolean);
  const b = candidate.trim().split(/\s+/).filter(Boolean);
  const m = a.length;
  const n = b.length;
  const dp: number[][] = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));

  for (let i = m - 1; i >= 0; i--) {
    for (let j = n - 1; j >= 0; j--) {
      dp[i][j] =
        a[i] === b[j] ? 1 + dp[i + 1][j + 1] : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }

  const out: DiffChunk[] = [];
  let i = 0;
  let j = 0;
  while (i < m && j < n) {
    if (a[i] === b[j]) {
      out.push({ text: a[i], kind: "same" });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      out.push({ text: a[i], kind: "removed" });
      i++;
    } else {
      out.push({ text: b[j], kind: "added" });
      j++;
    }
  }
  while (i < m) out.push({ text: a[i++], kind: "removed" });
  while (j < n) out.push({ text: b[j++], kind: "added" });
  return out;
}
