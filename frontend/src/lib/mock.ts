import type { RawAnalyzeResponse } from "./types";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

const samples: RawAnalyzeResponse[] = [
  {
    language: "en",
    final_verdict: {
      verdict: "REAL",
      confidence: "High",
      reason:
        "Strong matching evidence was found through Google News RSS. Wikipedia and mBERT also support the claim.",
      signals_used: ["Google News RSS", "Wikipedia", "mBERT", "LLM reasoning"],
    },
    api_verdict: "TRUE_SIGNAL",
    api_evidence_score: 0.87,
    wiki: {
      title: "Reference article",
      credibility: "High",
      summary:
        "Multiple reputable sources corroborate the central facts of the claim with consistent dates, figures, and named entities.",
    },
    mbert: {
      effective_label: "REAL",
      calibrated_confidence: 0.84,
      true_score: 84,
      false_score: 16,
    },
    ollama_reasoning: {
      authenticity_result: "REAL",
      confidence_result: "High",
      tone: "Neutral",
      sensationalism: "Low",
      bias: "Minimal",
      explanation:
        "The claim aligns with statements made by primary institutions and is supported by independent reporting. Language is measured and verifiable.",
    },
    articles: [
      { title: "Major outlets confirm developments in detail", source: "Reuters", overlap_score: 0.92, url: "https://reuters.com" },
      { title: "Independent verification published this morning", source: "AP News", overlap_score: 0.81, url: "https://apnews.com" },
      { title: "Background analysis from policy desk", source: "BBC", overlap_score: 0.74, url: "https://bbc.com" },
    ],
  },
  {
    language: "en",
    final_verdict: {
      verdict: "FAKE",
      confidence: "High",
      reason:
        "mBERT and reasoning signals flag the claim as fake while RSS evidence is weak.",
      signals_used: ["Google News RSS", "Wikipedia", "mBERT", "LLM reasoning"],
    },
    api_verdict: "WEAK_SIGNAL",
    api_evidence_score: 0.22,
    wiki: null,
    mbert: {
      effective_label: "FAKE",
      calibrated_confidence: 0.78,
      true_score: 22,
      false_score: 78,
    },
    ollama_reasoning: {
      authenticity_result: "FAKE",
      confidence_result: "High",
      tone: "Inflammatory",
      sensationalism: "High",
      bias: "Heavy",
      explanation:
        "The claim contains fabricated quotes, misattributed statistics, and could not be cross-referenced with any credible primary source.",
    },
    articles: [
      { title: "Fact check debunks viral claim", source: "Snopes", overlap_score: 0.66, url: "https://snopes.com" },
      { title: "Origin traced to satirical blog", source: "PolitiFact", overlap_score: 0.58, url: "https://politifact.com" },
    ],
  },
  {
    language: "en",
    final_verdict: {
      verdict: "UNCERTAIN",
      confidence: "Low",
      reason:
        "Google News RSS found limited evidence, and supporting sources are not strong enough for a real/fake label.",
      signals_used: ["Google News RSS", "Wikipedia", "mBERT", "LLM reasoning"],
    },
    api_verdict: "NOT_FOUND",
    api_evidence_score: 0.45,
    wiki: { credibility: "Medium", summary: "Limited contextual information available; partial overlap with related events." },
    mbert: { effective_label: "REAL", calibrated_confidence: 0.55, true_score: 55, false_score: 45 },
    ollama_reasoning: {
      authenticity_result: "UNCERTAIN",
      confidence_result: "Low",
      tone: "Mixed",
      sensationalism: "Medium",
      bias: "Slight",
      explanation:
        "Mixed evidence — the central event is plausible but specific details cannot be independently confirmed at this time.",
    },
    articles: [
      { title: "Developing story — details still unclear", source: "Local Wire", overlap_score: 0.41, url: "https://example.com" },
    ],
  },
];

export async function mockAnalyze(text: string): Promise<RawAnalyzeResponse> {
  await wait(1400 + Math.random() * 800);
  // Cheap deterministic pick
  const hash = [...text].reduce((a, c) => a + c.charCodeAt(0), 0);
  const pick = samples[hash % samples.length];
  return JSON.parse(JSON.stringify(pick));
}
