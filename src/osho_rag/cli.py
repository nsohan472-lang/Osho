import argparse

from .fetch import fetch
from .generate import answer
from .ingest import ingest
from .retrieve import retrieve


def main() -> None:
    parser = argparse.ArgumentParser(prog="osho-rag")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch", help="Download licensed sources from sources/manifest.json")
    sub.add_parser("ingest", help="Index files in data/raw")
    ask = sub.add_parser("ask", help="Ask a question")
    ask.add_argument("question")
    serve = sub.add_parser("serve", help="Run the website")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.cmd == "fetch":
        fetch()
    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("osho_rag.web:app", host=args.host, port=args.port)
    elif args.cmd == "ingest":
        print(f"Done: {ingest()} chunks indexed.")
    else:
        passages = retrieve(args.question)
        if not passages:
            print("Index is empty. Add files to data/raw and run `osho-rag ingest`.")
            return
        answer(args.question, passages)
        print("\nSources:")
        for i, p in enumerate(passages, 1):
            work = f"{p['cited_work']}, via " if p.get("cited_work") else ""
            print(f"  [{i}] {work}{p.get('title') or p['source']} — {p.get('url', '')} ({p.get('license', '?')})")
        for attr in sorted({p.get("attribution") for p in passages if p.get("attribution")}):
            print(f"  Attribution: {attr}")


if __name__ == "__main__":
    main()
