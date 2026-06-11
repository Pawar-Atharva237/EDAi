import json

from gnews_api import fetch_gnews
from wiki import run_wikipedia_check
from prediction_system import detect_language, predict, calibrate_prediction_for_evidence
from ollama_reasoning import analyze_news


def _get_top_article_titles(articles, top_k=3):
    return [a.get("title", "") for a in articles[:top_k] if a.get("title")]


def main():
    print("====================================")
    print("   Fake News Detection System")
    print("====================================\n")

    user_input = input("Enter news text: ").strip()
    if not user_input:
        print("Please enter valid text.")
        return

    language = detect_language(user_input)
    print(f"\nDetected language: {language}")

    print("\n[1/4] Checking GNews evidence...")
    api_result = fetch_gnews(user_input, language=language)

    top_titles = _get_top_article_titles(api_result["articles"], top_k=3)
    if top_titles:
        print("Top related headlines:")
        for i, title in enumerate(top_titles, 1):
            print(f"{i}. {title}")
    else:
        print("No related headlines found in API.")

    wiki_result = None
    mbert_result = None

    if api_result["verdict"] == "TRUE_SIGNAL":
        print("\nAPI has strong evidence. Skipping mBERT stage.")
    else:
        print("\n[2/4] Running Wikipedia verification...")
        wiki_result = run_wikipedia_check(user_input, language=language)
        print(f"Wikipedia credibility: {wiki_result.get('credibility')}")

        print("\n[3/4] Running language-specific mBERT model...")
        try:
            raw_mbert_result = predict(user_input)
            mbert_result = calibrate_prediction_for_evidence(
                prediction=raw_mbert_result,
                text=user_input,
                api_verdict=api_result.get("verdict"),
                wiki_credibility=(wiki_result or {}).get("credibility"),
            )

            display_label = mbert_result.get("effective_label", mbert_result["normalized_label"])
            print(
                f"mBERT prediction: {display_label} "
                f"({mbert_result['confidence']}% | {mbert_result.get('confidence_band', 'N/A')})"
            )
        except Exception as exc:
            mbert_result = {
                "error": (
                    "mBERT prediction failed. Train models first with train_models.py. "
                    f"Details: {exc}"
                )
            }
            print(mbert_result["error"])

    print("\n[4/4] Running final reasoning with Ollama...")
    final_reasoning = analyze_news(
        text=user_input,
        api_articles=top_titles,
        api_verdict=api_result["verdict"],
        api_evidence_score=api_result.get("evidence_score", 0.0),
        wiki_summary=wiki_result,
        mbert_prediction=mbert_result,
        language=language,
    )

    output = {
        "language": language,
        "api_verdict": api_result["verdict"],
        "api_evidence_score": api_result["evidence_score"],
        "wiki": wiki_result,
        "mbert": mbert_result,
        "ollama_reasoning": final_reasoning,
    }

    print("\n====================================")
    print(" FINAL RESULT ")
    print("====================================\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
