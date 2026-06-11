import ollama
import json
import re

MODEL = "llama3.2"
NOT_AVAILABLE_TEXT = "Not available"


def _norm_authenticity(value):
    text = str(value or "").strip().upper()
    if text in {"REAL", "TRUE", "TRUE_NEWS"}:
        return "REAL"
    if text in {"FAKE", "FALSE", "FAKE_NEWS"}:
        return "FAKE"
    return "UNCERTAIN"


def _norm_confidence(value):
    text = str(value or "").strip().upper()
    if text in {"HIGH", "MEDIUM", "LOW"}:
        return text.title()
    return "Low"


def _confidence_rank(label):
    return {"Low": 1, "Medium": 2, "High": 3}.get(label, 1)


def _rank_to_confidence(rank):
    return {1: "Low", 2: "Medium", 3: "High"}.get(rank, "Low")


def _confidence_cap_from_evidence(api_verdict, api_evidence_score):
    score = float(api_evidence_score or 0.0)
    verdict = str(api_verdict or "").upper()

    if verdict == "TRUE_SIGNAL":
        if score >= 0.62:
            return "High"
        if score >= 0.4:
            return "Medium"
        return "Low"

    if verdict == "WEAK_SIGNAL":
        if score >= 0.5:
            return "Medium"
        return "Low"

    return "Low"


def _has_conflicting_evidence(wiki_summary, mbert_prediction):
    wiki_cred = str((wiki_summary or {}).get("credibility", "")).upper()
    if wiki_cred == "INCONSISTENT":
        return True

    mbert_label = str((mbert_prediction or {}).get("effective_label") or (mbert_prediction or {}).get("normalized_label") or "").upper()
    mbert_conf = float((mbert_prediction or {}).get("confidence", 0.0) or 0.0)
    if mbert_label == "FAKE" and mbert_conf >= 75:
        return True

    return False


def _reconcile_with_evidence(
    result,
    api_verdict,
    api_evidence_score=0.0,
    wiki_summary=None,
    mbert_prediction=None,
):
    authenticity = _norm_authenticity(result.get("authenticity"))
    confidence = _norm_confidence(result.get("confidence"))
    explanation = str(result.get("explanation", "")).strip()
    verdict = str(api_verdict or "").upper()

    if verdict == "TRUE_SIGNAL":
        if authenticity != "REAL" and not _has_conflicting_evidence(wiki_summary, mbert_prediction):
            authenticity = "REAL"
            confidence = "Medium"
            if explanation:
                explanation += " "
            explanation += "Adjusted: strong multi-source API evidence supports authenticity."
        elif authenticity == "UNCERTAIN":
            confidence = "Medium"

    if verdict == "NOT_FOUND" and not wiki_summary and not mbert_prediction:
        authenticity = "UNCERTAIN"
        confidence = "Low"
        if explanation:
            explanation += " "
        explanation += "No external evidence found from API/Wikipedia/mBERT."

    # Never allow confidence to exceed what evidence score supports.
    confidence_cap = _confidence_cap_from_evidence(api_verdict, api_evidence_score)
    confidence = _rank_to_confidence(min(_confidence_rank(confidence), _confidence_rank(confidence_cap)))

    result["authenticity"] = authenticity
    result["confidence"] = confidence
    result["authenticity_result"] = authenticity
    result["confidence_result"] = confidence
    result["evidence_confidence_cap"] = confidence_cap
    result["explanation"] = explanation or "Evidence-based reconciliation applied."
    return result

def safe_json_extract(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return {"error": "Invalid JSON", "raw": text}


def analyze_news(
    text,
    api_articles=None,
    api_verdict=None,
    api_evidence_score=0.0,
    wiki_summary=None,
    mbert_prediction=None,
    language="english"
):
    """
    text → user input
    api_articles → list of headlines from API
    api_verdict → TRUE_SIGNAL / WEAK_SIGNAL / NOT_FOUND
    wiki_summary → compact output from wikipedia stage
    mbert_prediction → output from prediction_system.predict
    language → 'english' or 'hindi'
    """

    # 🔐 Basic sanitization (prevents prompt issues)
    safe_text = text[:500].replace("{", "").replace("}", "")

    # Prepare headlines
    headlines = ""
    if api_articles:
        headlines = "\n".join([f"- {a}" for a in api_articles])

    wiki_text = json.dumps(wiki_summary, ensure_ascii=False, indent=2) if wiki_summary else NOT_AVAILABLE_TEXT
    mbert_text = json.dumps(mbert_prediction, ensure_ascii=False, indent=2) if mbert_prediction else NOT_AVAILABLE_TEXT
    api_verdict_text = api_verdict if api_verdict else NOT_AVAILABLE_TEXT

    # 🇮🇳 Hindi Prompt
    if language == "hindi":
        prompt = f"""
आप एक फेक न्यूज़ विश्लेषक हैं।

समाचार का विश्लेषण करें:
1. लेखन शैली
2. बाहरी प्रमाण (GNews हेडलाइन्स)
3. विकिपीडिया जांच
4. mBERT भविष्यवाणी

समाचार:
\"\"\"{safe_text}\"\"\"

संबंधित हेडलाइन्स:
{headlines if headlines else "कोई नहीं"}

GNews Verdict:
{api_verdict_text}

Wikipedia Result:
{wiki_text}

mBERT Result:
{mbert_text}

नियम:
- बिना प्रमाण के अनुमान न लगाएं
- यदि पर्याप्त प्रमाण नहीं है → UNCERTAIN लिखें
- यदि API में strong match है तो उसे high-priority evidence मानें
- यदि API में data नहीं है तो Wikipedia + mBERT के आधार पर निर्णय लें

केवल JSON में उत्तर दें:
{{
    "tone": "",
    "sensationalism": "",
    "bias": "",
    "authenticity": "REAL या FAKE या UNCERTAIN",
    "confidence": "High/Medium/Low",
    "explanation": ""
}}
"""

    # 🌍 English Prompt
    else:
        prompt = f"""
You are a fact-checking assistant.

Analyze the news using:
1. Writing style
2. External evidence (GNews headlines)
3. Wikipedia check
4. mBERT prediction

NEWS:
\"\"\"{safe_text}\"\"\"

RELATED HEADLINES:
{headlines if headlines else "None"}

GNEWS VERDICT:
{api_verdict_text}

GNEWS EVIDENCE SCORE:
{api_evidence_score}

WIKIPEDIA RESULT:
{wiki_text}

MBERT RESULT:
{mbert_text}

Rules:
- Do NOT guess blindly
- If no evidence → say UNCERTAIN
- If API has strong evidence, treat it as high-priority
- If GNEWS VERDICT is TRUE_SIGNAL, do not output UNCERTAIN unless there is explicit conflicting evidence in Wikipedia or mBERT
- Confidence must reflect evidence score: low score cannot be High confidence
- If API has no result, rely on Wikipedia + mBERT

Ensure the output is valid JSON.

Return ONLY JSON:
{{
    "tone": "",
    "sensationalism": "",
    "bias": "",
    "authenticity": "REAL or FAKE or UNCERTAIN",
    "confidence": "High/Medium/Low",
    "explanation": ""
}}
"""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = response['message']['content']
        parsed = safe_json_extract(raw)
        if "error" in parsed:
            parsed = {
                "tone": "",
                "sensationalism": "",
                "bias": "",
                "authenticity": "UNCERTAIN",
                "confidence": "Low",
                "explanation": "Invalid model JSON response.",
            }
        return _reconcile_with_evidence(
            parsed,
            api_verdict=api_verdict,
            api_evidence_score=api_evidence_score,
            wiki_summary=wiki_summary,
            mbert_prediction=mbert_prediction,
        )

    except Exception as e:
        return {"error": str(e)}


def ask_ollama(user_text, top_articles=None, wiki_context=None, language="english"):
    """Backward-compatible wrapper used by older callers."""
    return analyze_news(
        text=user_text,
        api_articles=top_articles,
        wiki_summary=wiki_context,
        language=language
    )