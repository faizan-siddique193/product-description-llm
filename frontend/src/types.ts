export type AppMode = "studio" | "audit" | "batch";

export interface GenerateRequest {
  title: string;
  features: string[];
  brand: string;
  product_type: string;
  part_number: string;
  model_number: string;
  material: string;
  color: string;
  specs_text: string;
  temperature: number;
  max_tokens: number;
}

export interface PolicyViolation {
  category: string;
  severity: "blocker" | "warning";
  phrase: string;
  start: number;
  end: number;
  reason: string;
}

export interface GroundingMetrics {
  n_words: number;
  word_ground: number;
  num_ground: number;
  copy_ratio: number;
  grounding_passed: boolean;
  compliance_passed: boolean;
  violations: PolicyViolation[];
  material_issues: string[];
  claim_issues: string[];
  attribute_coverage: Record<string, boolean>;
  coverage_ratio: number;
  repair_applied: boolean;
  repaired_issues: string[];
  verdict: "VERIFIED_SAFE" | "NEEDS_REVIEW";
  latency_ms: number;
}

export interface PresetProduct {
  id: string;
  label: string;
  payload: GenerateRequest;
}

export interface HealthResponse {
  status: string;
  backend: string;
  model_repo: string;
  model_loaded: boolean;
}

export interface HistoryItem {
  id: string;
  title: string;
  temperature: number;
  description: string;
  promptUsed: string;
  metrics: GroundingMetrics;
  formSnapshot: GenerateRequest;
}

export interface BatchRowResult {
  row_index: number;
  title: string;
  brand: string;
  part_number: string;
  source_action: "audited_existing" | "generated" | "repaired_existing";
  description: string;
  metrics: GroundingMetrics;
}
