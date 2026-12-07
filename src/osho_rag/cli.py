import argparse

from .generate import answer
from .ingest import ingest
from .retrieve import retrieve


def main() -> None:
    parser = argparse.ArgumentParser(prog="osho-rag")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="Index files in data/raw")
    ask = sub.add_parser("ask", help="Ask a question")
    ask.add_argument("question")
    args = parser.parse_args()

    if args.cmd == "ingest":
        print(f"Done: {ingest()} chunks indexed.")
    else:
        passages = retrieve(args.question)
        if not passages:
            print("Index is empty. Add files to data/raw and run `osho-rag ingest`.")
            return
        answer(args.question, passages)
        print("\nSources:", ", ".join(sorted({p["source"] for p in passages})))


if __name__ == "__main__":
    main()
