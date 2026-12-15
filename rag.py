"""Optional command-line chat using the same source-grounded knowledge as Flask."""

from canteen_service import answer_question


def main() -> None:
    print("Canteen buddy — ask about menu items and prices. Type 'exit' to quit.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSee you next time!")
            break
        if question.lower() in {"exit", "quit"}:
            print("See you next time!")
            break
        if not question:
            continue
        try:
            print("Buddy:", answer_question(question)["reply"])
        except (RuntimeError, ValueError) as error:
            print("Buddy:", str(error))


if __name__ == "__main__":
    main()
