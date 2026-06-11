from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from gnews_api import fetch_gnews
from ollama_reasoning import analyze_news
from prediction_system import calibrate_prediction_for_evidence, detect_language, predict
from wiki import run_wikipedia_check


app = FastAPI(title="EDAI Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: str


def _normalize_authenticity(value):
    text = str(value or "").strip().upper()
    if text in {"REAL", "TRUE", "TRUE_NEWS"}:
        return "REAL"
    if text in {"FAKE", "FALSE", "FAKE_NEWS"}:
        return "FAKE"
    return "UNCERTAIN"


def _normalize_confidence(value):
    text = str(value or "").strip().lower()
    if text.startswith("h"):
        return "High"
    if text.startswith("l"):
        return "Low"
    return "Medium"


def _build_final_verdict(
    api_verdict,
    api_evidence_score,
    wiki_result=None,
    mbert_result=None,
    ollama_result=None,
):
    score = float(api_evidence_score or 0.0)
    wiki_credibility = str((wiki_result or {}).get("credibility", "")).upper()
    mbert_label = _normalize_authenticity(
        (mbert_result or {}).get("effective_label")
        or (mbert_result or {}).get("normalized_label")
        or (mbert_result or {}).get("label")
    )
    mbert_confidence = float((mbert_result or {}).get("confidence", 0.0) or 0.0)
    ollama_label = _normalize_authenticity(
        (ollama_result or {}).get("authenticity_result")
        or (ollama_result or {}).get("authenticity")
    )
    ollama_confidence = _normalize_confidence(
        (ollama_result or {}).get("confidence_result")
        or (ollama_result or {}).get("confidence")
    )

    reason_parts = []

    if api_verdict == "TRUE_SIGNAL" and score >= 0.62:
        final_verdict = "REAL"
        confidence = "High"
        reason_parts.append(
            "Strong matching evidence was found through Google News RSS."
        )
    elif wiki_credibility == "INCONSISTENT":
        final_verdict = "FAKE"
        confidence = "Medium"
        reason_parts.append("Wikipedia/context evidence conflicts with the claim.")
    elif mbert_label == "FAKE" and mbert_confidence >= 75:
        final_verdict = "FAKE"
        confidence = "Medium" if api_verdict == "NOT_FOUND" else "High"
        reason_parts.append("mBERT strongly classified the text as fake.")
    elif ollama_label != "UNCERTAIN" and not (ollama_result or {}).get("error"):
        final_verdict = ollama_label
        confidence = ollama_confidence
        reason_parts.append("LLM reasoning reconciled the available evidence.")
    elif mbert_label != "UNCERTAIN":
        final_verdict = mbert_label
        confidence = "Medium" if mbert_confidence >= 65 else "Low"
        reason_parts.append("mBERT provided the strongest available signal.")
    else:
        final_verdict = "UNCERTAIN"
        confidence = "Low"
        reason_parts.append("Evidence was insufficient for a reliable real/fake label.")

    if api_verdict:
        reason_parts.append(f"RSS/API verdict: {api_verdict}.")
    if wiki_credibility:
        reason_parts.append(f"Wikipedia credibility: {wiki_credibility}.")
    if mbert_label != "UNCERTAIN":
        reason_parts.append(
            f"mBERT label: {mbert_label} ({mbert_confidence:.0f}% confidence)."
        )

    return {
        "verdict": final_verdict,
        "confidence": confidence,
        "reason": " ".join(reason_parts),
        "signals_used": [
            "Google News RSS",
            "Wikipedia",
            "mBERT",
            "LLM reasoning",
        ],
    }


@app.post("/analyze", responses={400: {"description": "text is required"}})
def analyze(request: AnalyzeRequest):
    text = (request.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    language = detect_language(text)

    api_result = fetch_gnews(text, language=language)
    api_articles = api_result.get("articles", []) or []
    api_verdict = api_result.get("verdict")
    api_evidence_score = api_result.get("evidence_score", 0.0)

    wiki_result = None
    mbert_result = None

    if api_verdict != "TRUE_SIGNAL":
        wiki_result = run_wikipedia_check(text, language=language)
        try:
            raw_mbert_result = predict(text)
            mbert_result = calibrate_prediction_for_evidence(
                prediction=raw_mbert_result,
                text=text,
                api_verdict=api_verdict,
                wiki_credibility=(wiki_result or {}).get("credibility"),
            )
        except Exception as exc:
            mbert_result = {"error": f"mBERT prediction failed: {exc}"}

    ollama_result = analyze_news(
        text=text,
        api_articles=[a.get("title", "") for a in api_articles if a.get("title")],
        api_verdict=api_verdict,
        api_evidence_score=api_evidence_score,
        wiki_summary=wiki_result,
        mbert_prediction=mbert_result,
        language=language,
    )
    final_verdict = _build_final_verdict(
        api_verdict=api_verdict,
        api_evidence_score=api_evidence_score,
        wiki_result=wiki_result,
        mbert_result=mbert_result,
        ollama_result=ollama_result,
    )

    return {
        "language": language,
        "final_verdict": final_verdict,
        "api_verdict": api_verdict,
        "api_evidence_score": api_evidence_score,
        "wiki": wiki_result,
        "mbert": mbert_result,
        "ollama_reasoning": ollama_result,
        "articles": api_articles,
    }
