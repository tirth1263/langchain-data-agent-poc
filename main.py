"""CLI entry point for quick terminal testing."""

from __future__ import annotations

import argparse
from typing import Iterable

import pandas as pd
from dotenv import load_dotenv

from agent import answer_question
from dataset import load_sample_database


def main(argv: Iterable[str] | None = None) -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Ask the local data agent a question.")
    parser.add_argument("question", nargs="*", help="Question to ask. Omit for interactive mode.")
    args = parser.parse_args(list(argv) if argv is not None else None)

    conn = load_sample_database()
    question = " ".join(args.question).strip()

    if question:
        _ask_once(conn, question)
        return

    print("LangChain Data Agent PoC")
    print("Type a sales/support analytics question, or 'exit' to quit.")
    while True:
        try:
            question = input("\nQuestion> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if question.lower() in {"exit", "quit", "q"}:
            break
        if question:
            _ask_once(conn, question)


def _ask_once(conn, question: str) -> None:
    result = answer_question(question, conn=conn)
    frame = pd.DataFrame(result.get("rows", []), columns=result.get("columns", []))

    print(f"\nDomain: {result.get('domain')}")
    print("\nSQL:")
    print(result.get("sql", ""))
    print("\nSummary:")
    print(result.get("summary", ""))
    print("\nSuggested chart:")
    print(result.get("chart", {}))
    print("\nRows:")
    print(frame.to_string(index=False) if not frame.empty else "No rows returned.")


if __name__ == "__main__":
    main()

