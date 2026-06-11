from transformers import BertTokenizer, BertForSequenceClassification
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from langdetect import detect
import torch
import re

_eng_model = None
_eng_tokenizer = None
_hin_model = None
_hin_tokenizer = None


def _clamp(value, min_value, max_value):
    return max(min_value, min(max_value, value))


def detect_language(text):
    try:
        return "hindi" if detect(text) == "hi" else "english"
    except Exception:
        return "english"


def _load_english_model():
    global _eng_model, _eng_tokenizer
    if _eng_model is None or _eng_tokenizer is None:
        _eng_model = BertForSequenceClassification.from_pretrained("english_model")
        _eng_tokenizer = BertTokenizer.from_pretrained("english_model")
    return _eng_model, _eng_tokenizer


def _load_hindi_model():
    global _hin_model, _hin_tokenizer
    if _hin_model is None or _hin_tokenizer is None:
        _hin_model = AutoModelForSequenceClassification.from_pretrained("hindi_model")
        _hin_tokenizer = AutoTokenizer.from_pretrained("hindi_model")
    return _hin_model, _hin_tokenizer

def predict(text):
    language = detect_language(text)

    if language == "hindi":
        model, tokenizer = _load_hindi_model()
        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    else:
        model, tokenizer = _load_english_model()
        inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)

    with torch.no_grad():
        outputs = model(**inputs)

    probs = torch.nn.functional.softmax(outputs.logits, dim=1)
    pred = torch.argmax(probs).item()
    confidence = probs[0][pred].item()
    false_score = probs[0][0].item()
    true_score = probs[0][1].item()

    if language == "hindi":
        label = "सही खबर" if pred == 1 else "फेक न्यूज़"
        normalized_label = "REAL" if pred == 1 else "FAKE"
    else:
        label = "Real News" if pred == 1 else "Fake News"
        normalized_label = "REAL" if pred == 1 else "FAKE"

    return {
        "language": language,
        "label": label,
        "normalized_label": normalized_label,
        "confidence": round(confidence * 100, 2),
        "false_score": round(false_score, 4),
        "true_score": round(true_score, 4)
    }


def calibrate_prediction_for_evidence(
    prediction,
    text,
    api_verdict=None,
    wiki_credibility=None,
):
    """
    Calibrate mBERT confidence using external evidence strength.

    Why: raw classifier softmax can be overconfident on short/ambiguous headlines.
    """
    if not prediction or prediction.get("error"):
        return prediction

    raw_conf = float(prediction.get("confidence", 0.0))
    p_true = float(prediction.get("true_score", 0.5))
    p_false = float(prediction.get("false_score", 0.5))

    # Normalize probabilities defensively.
    total = p_true + p_false
    if total > 0:
        p_true /= total
        p_false /= total
    else:
        p_true, p_false = 0.5, 0.5

    evidence_strength = {
        "TRUE_SIGNAL": 1.0,
        "WEAK_SIGNAL": 0.7,
        "NOT_FOUND": 0.45,
    }.get(api_verdict, 0.6)

    wiki_adjustment = {
        "CONSISTENT": 0.15,
        "PARTIAL": 0.05,
        "UNCERTAIN": -0.15,
        "INCONSISTENT": -0.2,
    }.get(wiki_credibility, -0.1)

    evidence_strength = _clamp(evidence_strength + wiki_adjustment, 0.25, 1.0)

    # Pull class probabilities toward 50-50 when evidence is weak.
    calibrated_true = 0.5 + (p_true - 0.5) * evidence_strength
    calibrated_false = 1.0 - calibrated_true

    model_confidence = max(calibrated_true, calibrated_false) * 100.0

    token_count = len(re.findall(r"\w+", text, flags=re.UNICODE))
    short_text_penalty = 8.0 if token_count <= 6 else 0.0

    uncertainty_penalty = {
        "TRUE_SIGNAL": 0.0,
        "WEAK_SIGNAL": 8.0,
        "NOT_FOUND": 18.0,
    }.get(api_verdict, 12.0)

    if wiki_credibility == "CONSISTENT":
        uncertainty_penalty -= 5.0
    elif wiki_credibility == "PARTIAL":
        uncertainty_penalty += 0.0
    elif wiki_credibility == "INCONSISTENT":
        uncertainty_penalty += 12.0
    else:
        uncertainty_penalty += 7.0

    adjusted_conf = _clamp(
        model_confidence - uncertainty_penalty - short_text_penalty,
        50.0,
        95.0,
    )

    if adjusted_conf >= 80:
        confidence_band = "High"
    elif adjusted_conf >= 60:
        confidence_band = "Medium"
    else:
        confidence_band = "Low"

    # When evidence is weak and confidence is low, expose uncertainty explicitly.
    effective_label = prediction.get("normalized_label", "UNCERTAIN")
    if api_verdict != "TRUE_SIGNAL" and adjusted_conf < 60:
        effective_label = "UNCERTAIN"

    calibrated = dict(prediction)
    calibrated.update({
        "raw_confidence": round(raw_conf, 2),
        "raw_false_score": round(p_false, 4),
        "raw_true_score": round(p_true, 4),
        "confidence": round(adjusted_conf, 2),
        "false_score": round(calibrated_false, 4),
        "true_score": round(calibrated_true, 4),
        "confidence_band": confidence_band,
        "effective_label": effective_label,
        "evidence_strength": round(evidence_strength, 3),
    })

    return calibrated