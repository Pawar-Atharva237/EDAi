import axios from "axios";
import type { AnalysisResult, RawAnalyzeResponse } from "./types";
import { adaptResponse } from "./adapter";
import { mockAnalyze } from "./mock";

const API_BASE =
  (import.meta as any).env?.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function analyzeClaim(
  text: string,
  mock = false
): Promise<AnalysisResult> {
  if (mock) {
    const raw = await mockAnalyze(text);
    return adaptResponse(raw, text);
  }
  const { data } = await axios.post<RawAnalyzeResponse>(
    `${API_BASE}/analyze`,
    { text },
    { timeout: 30000 }
  );
  return adaptResponse(data, text);
}
