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

export interface GroundingMetrics {
  n_words: number;
  word_ground: number;
  num_ground: number;
  copy_ratio: number;
  grounding_passed: boolean;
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
