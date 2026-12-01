import type { GenerateRequest } from "../types";

const STOPWORDS = new Set(
  "the a an and or of for to in on with is are this that your you it its be as by at from can".split(
    " "
  )
);

export type TokenStatus = "grounded-number" | "grounded-word" | "novel-number" | "novel-word" | "stopword";

export interface HighlightToken {
  text: string;
  status: TokenStatus;
}

function buildInputLexicon(form: GenerateRequest): {
  words: Set<string>;
  numbers: Set<string>;
  squashed: string;
} {
  const inputText = [
    form.title,
    form.brand,
    form.product_type,
    form.part_number,
    form.model_number,
    form.material,
    form.color,
    form.specs_text,
    ...form.features,
  ]
    .join(" ")
    .toLowerCase();

  const words = new Set(
    (inputText.match(/[a-z0-9]+/g) ?? []).filter((w) => !STOPWORDS.has(w))
  );
  const numbers = new Set(inputText.match(/\d+(?:\.\d+)?/g) ?? []);
  const squashed = inputText.replace(/[^a-z0-9]/g, "");
  return { words, numbers, squashed };
}

export function analyzeGeneratedTokens(
  text: string,
  form: GenerateRequest
): HighlightToken[] {
  const { words, numbers, squashed } = buildInputLexicon(form);
  const parts = text.split(/(\s+)/);

  return parts.map((part) => {
    if (!part.trim()) {
      return { text: part, status: "stopword" };
    }
    const lower = part.toLowerCase();
    const numMatches = lower.match(/\d+(?:\.\d+)?/g);
    if (numMatches && numMatches.length > 0) {
      const partSquashed = lower.replace(/[^a-z0-9]/g, "");
      const allNumsGrounded = numMatches.every((n) => numbers.has(n));
      const codeGrounded = partSquashed.length >= 3 && squashed.includes(partSquashed);
      return {
        text: part,
        status: allNumsGrounded || codeGrounded ? "grounded-number" : "novel-number",
      };
    }

    const alphaWords = lower.match(/[a-z0-9]+/g) ?? [];
    const contentWords = alphaWords.filter((w) => !STOPWORDS.has(w));
    if (contentWords.length === 0) {
      return { text: part, status: "stopword" };
    }
    const isGrounded = contentWords.some((w) => words.has(w));
    return {
      text: part,
      status: isGrounded ? "grounded-word" : "novel-word",
    };
  });
}
