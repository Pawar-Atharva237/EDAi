import json

from analyzer import analyze_text


def main() -> None:


    user_input = input("Enter news text: ").strip()
    if not user_input:
        print("Please enter valid text.")
        return

    result = analyze_text(user_input)

    print("\nResult:\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()