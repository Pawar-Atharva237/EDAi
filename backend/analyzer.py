import json
import re
from typing import Any, Dict

import ollama

try:
    from langdetect import detect  # type: ignore[import-not-found]
except Exception:
    detect = None


MODEL = "llama3.2"


def detect_language(text: str) -> str:
    """Detect language as 'hindi' or 'english'."""
    cleaned = (text or "").strip()
    if not cleaned:
        return "english"

    if detect is not None:
        try:
            return "hindi" if detect(cleaned) == "hi" else "english"
        except Exception:
            pass

    # Fallback heuristic: detect Devanagari Unicode block.
    if re.search(r"[\u0900-\u097F]", cleaned):
        return "hindi"
    return "english"


def _extract_json(content: str) -> Dict[str, Any]:
    if not content:
        return {}

    match = re.search(r"\{.*\}", content, re.DOTALL)
    if not match:
        return {}

    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return {}


def _normalize_result(raw: Dict[str, Any], language: str) -> Dict[str, Any]:
    verdict_raw = str(raw.get("verdict", "")).strip().lower()
    if verdict_raw in {"true", "real", "1", "yes"}:
        verdict = "true"
    elif verdict_raw in {"false", "fake", "0", "no"}:
        verdict = "false"
    else:
        verdict = "uncertain"

    score = raw.get("truth_score", 0.5)
    try:
        score = float(score)
    except (TypeError, ValueError):
        score = 0.5

    score = max(0.0, min(1.0, score))

    explanation = str(raw.get("explanation", "")).strip()
    if not explanation:
        explanation = "Model did not provide an explanation."

    return {
        "language": language,
        "verdict": verdict,
        "truth_score": round(score, 4),
        "explanation": explanation,
    }


def analyze_text(text: str, model: str = MODEL) -> Dict[str, Any]:
    """
    Analyze input text using Ollama.

    Returns JSON-like dict with:
    - language: english/hindi
    - verdict: true/false/uncertain
    - truth_score: float in [0, 1]
    - explanation: short reason
    """
    if not (text or "").strip():
        return {
            "language": "english",
            "verdict": "uncertain",
            "truth_score": 0.5,
            "explanation": "Input text is empty.",
        }

    language = detect_language(text)
    safe_text = text.strip()[:2000]

    if language == "hindi":
        prompt = f"""
आप समाचार-सत्यापन सहायक हैं।

इनपुट टेक्स्ट को वर्गीकृत करें:
- true (तथ्यात्मक रूप से सही और व्यापक रूप से ज्ञात)
- false (स्पष्ट रूप से गलत या भ्रामक)
- uncertain (पर्याप्त प्रमाण नहीं या जानकारी अज्ञात)

अगर आप आश्वस्त नहीं हैं, तो अनुमान लगाने के बजाय "uncertain" लौटाएं।
साथ में 0 से 1 के बीच truth_score दें:
- 0 = पूरी तरह false
- 1 = पूरी तरह true

केवल जानकारी की कमी होने पर टेक्स्ट को false न मानें। उस स्थिति में "uncertain" उपयोग करें।

टेक्स्ट:
\"\"\"{safe_text}\"\"\"

केवल वैध JSON लौटाएं, बिना किसी अतिरिक्त टेक्स्ट के:
{{
    "verdict": "true or false or uncertain",
  "truth_score": 0.0,
  "explanation": "short reason"
}}
"""
    else:
        prompt = f"""
You are a fact-checking assistant.

Classify the text as:
- true (factually correct and well-known)
- false (clearly incorrect or misleading)
- uncertain (insufficient evidence or unknown)

If you are not confident, return "uncertain" instead of guessing.

Also provide a truth_score between 0 and 1:
- 0 means fully false
- 1 means fully true

Do NOT assume the text is false just because you lack information.
Use "uncertain" in that case.

Text:
\"\"\"{safe_text}\"\"\"

Return ONLY valid JSON (no extra text):
{{
    "verdict": "true or false or uncertain",
  "truth_score": 0.0,
  "explanation": "short reason"
}}
"""

    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.2},
        )
        content = response.get("message", {}).get("content", "")
        parsed = _extract_json(content)
        if not parsed:
            return {
                "language": language,
                "verdict": "uncertain",
                "truth_score": 0.5,
                "explanation": "Could not parse model response as JSON.",
                "raw_response": content,
            }
        return _normalize_result(parsed, language)
    except Exception as exc:
        return {
            "language": language,
            "verdict": "uncertain",
            "truth_score": 0.5,
            "explanation": f"Ollama request failed: {exc}",
        }