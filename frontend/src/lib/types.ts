export type ApiVerdict = "TRUE_SIGNAL" | "WEAK_SIGNAL" | "NOT_FOUND";
export type Authenticity = "REAL" | "FAKE" | "UNCERTAIN";
export type ConfidenceLabel = "High" | "Medium" | "Low";

export interface Article {
  title: string;
  source?: string;
  overlap_score?: number;
  url?: string;
}

export interface WikiInfo {
  credibility?: string | number;
  summary?: string;
  title?: string;
}

export interface MbertInfo {
  label?: string;
  effective_label?: string;
  calibrated_confidence?: number;
  confidence?: number;
  true_score?: number;
  false_score?: number;
}

export interface OllamaReasoning {
  authenticity?: Authenticity | string;
  authenticity_result?: Authenticity | string;
  confidence?: ConfidenceLabel | string;
  confidence_result?: ConfidenceLabel | string;
  explanation?: string;
  tone?: string;
  sensationalism?: string;
  bias?: string;
  true_score?: number;
  false_score?: number;
}

export interface FinalVerdict {
  verdict?: Authenticity | string;
  confidence?: ConfidenceLabel | string;
  reason?: string;
  signals_used?: string[];
}

export interface RawAnalyzeResponse {
  language?: string;
  final_verdict?: FinalVerdict;
  api_verdict?: ApiVerdict;
  api_evidence_score?: number;
  wiki?: WikiInfo | null;
  mbert?: MbertInfo | null;
  ollama_reasoning?: OllamaReasoning;
  articles?: Article[];
}

export interface AnalysisResult {
  id: string;
  query: string;
  createdAt: number;
  language: string;
  apiVerdict: ApiVerdict;
  apiEvidenceScore: number;
  authenticity: Authenticity;
  confidence: ConfidenceLabel;
  finalReason: string;
  signalsUsed: string[];
  truthScore: number;
  fakeScore: number;
  contradiction: boolean;
  wiki: WikiInfo | null;
  mbert: MbertInfo | null;
  reasoning: OllamaReasoning;
  articles: Article[];
  raw: RawAnalyzeResponse;
}
