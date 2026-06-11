import type {
  AnalysisResult,
  Authenticity,
  ConfidenceLabel,
  RawAnalyzeResponse,
} from "./types";

const normalizeAuth = (v?: string): Authenticity => {
  if (!v) return "UNCERTAIN";
  const u = v.toUpperCase();
  if (u.includes("REAL") || u.includes("TRUE")) return "REAL";
  if (u.includes("FAKE") || u.includes("FALSE")) return "FAKE";
  return "UNCERTAIN";
};

const normalizeConfidence = (v?: string): ConfidenceLabel => {
  if (!v) return "Medium";
  const u = v.toLowerCase();
  if (u.startsWith("h")) return "High";
  if (u.startsWith("l")) return "Low";
  return "Medium";
};

const clamp = (n: number) => Math.max(0, Math.min(100, n));

export function adaptResponse(
  raw: RawAnalyzeResponse,
  query: string
): AnalysisResult {
  const reasoning = raw.ollama_reasoning ?? {};
  const finalVerdict = raw.final_verdict ?? {};
  const mbert = raw.mbert ?? null;

  const authenticity = normalizeAuth(
    (finalVerdict.verdict as string) ||
      (reasoning.authenticity_result as string) ||
      (reasoning.authenticity as string)
  );
  const confidence = normalizeConfidence(
    (finalVerdict.confidence as string) ||
      (reasoning.confidence_result as string) ||
      (reasoning.confidence as string)
  );

  // Truth/false score derivation
  let truthScore: number | undefined =
    mbert?.true_score ?? reasoning.true_score;
  let fakeScore: number | undefined =
    mbert?.false_score ?? reasoning.false_score;

  // If only mbert calibrated_confidence available
  if (truthScore === undefined && mbert?.calibrated_confidence !== undefined) {
    const conf =
      mbert.calibrated_confidence > 1
        ? mbert.calibrated_confidence
        : mbert.calibrated_confidence * 100;
    const label = (mbert.effective_label || mbert.label || "").toUpperCase();
    if (label.includes("REAL") || label.includes("TRUE")) {
      truthScore = conf;
      fakeScore = 100 - conf;
    } else if (label.includes("FAKE") || label.includes("FALSE")) {
      fakeScore = conf;
      truthScore = 100 - conf;
    }
  }

  // Fallback from authenticity + api evidence
  if (truthScore === undefined || fakeScore === undefined) {
    const evidence =
      raw.api_evidence_score !== undefined
        ? raw.api_evidence_score > 1
          ? raw.api_evidence_score
          : raw.api_evidence_score * 100
        : 50;
    if (authenticity === "REAL") {
      truthScore = truthScore ?? evidence;
      fakeScore = fakeScore ?? 100 - (truthScore ?? 50);
    } else if (authenticity === "FAKE") {
      fakeScore = fakeScore ?? evidence;
      truthScore = truthScore ?? 100 - (fakeScore ?? 50);
    } else {
      truthScore = truthScore ?? 50;
      fakeScore = fakeScore ?? 50;
    }
  }

  truthScore = clamp(truthScore!);
  fakeScore = clamp(fakeScore!);

  // Contradiction: api says TRUE but final is FAKE (or vice-versa) or low confidence with strong signal
  const contradiction =
    (raw.api_verdict === "TRUE_SIGNAL" && authenticity === "FAKE") ||
    (raw.api_verdict === "WEAK_SIGNAL" && authenticity === "REAL") ||
    (raw.api_verdict === "TRUE_SIGNAL" && confidence === "Low");

  return {
    id: crypto.randomUUID(),
    query,
    createdAt: Date.now(),
    language: raw.language ?? "en",
    apiVerdict: raw.api_verdict ?? "NOT_FOUND",
    apiEvidenceScore:
      raw.api_evidence_score !== undefined
        ? raw.api_evidence_score > 1
          ? raw.api_evidence_score
          : raw.api_evidence_score * 100
        : 0,
    authenticity,
    confidence,
    finalReason:
      finalVerdict.reason ||
      reasoning.explanation ||
      "Final verdict is based on Google News RSS, Wikipedia, mBERT, and reasoning signals.",
    signalsUsed: finalVerdict.signals_used ?? [
      "Google News RSS",
      "Wikipedia",
      "mBERT",
      "LLM reasoning",
    ],
    truthScore,
    fakeScore,
    contradiction,
    wiki: raw.wiki ?? null,
    mbert,
    reasoning,
    articles: raw.articles ?? [],
    raw,
  };
}
