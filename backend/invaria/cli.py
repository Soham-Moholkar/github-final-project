import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

from .models import ScanRequest
from .pipeline import execute_scan
from .runtime import runtime_guard
from .storage import Scan, Session, engine, init_db, serialize


def main():
    parser = argparse.ArgumentParser(description="Invaria local static security analysis")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("repository")
    scan.add_argument("--fixture", action="store_true")
    scan.add_argument("--model", action="store_true")
    scan.add_argument("--output", type=Path)
    evaluation = sub.add_parser("evaluate")
    evaluation.add_argument("--split", choices=["all", "regression", "heldout"], default="all")
    evaluation.add_argument("--output", type=Path)
    sanitization = sub.add_parser("sanitize")
    sanitization.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "sanitize":
        from .maintenance import sanitize_database
        print(json.dumps(sanitize_database(args.backup), indent=2))
        return
    if args.command == "evaluate":
        from .evaluation import evaluate
        result = evaluate(args.split)
        output = json.dumps(result, indent=2)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        print(output)
        sys.exit(0 if result["passed"] else 1)
    with runtime_guard(engine):
        init_db(recover=False)
        request = ScanRequest(
            source="fixture" if args.fixture else "github", repository=args.repository, use_model=args.model
        )
        id = str(uuid4())
        with Session.begin() as db:
            db.add(
                Scan(
                    id=id, repository=request.repository, source=request.source, payload={"use_model": args.model}
                )
            )
        execute_scan(id, request)
        with Session() as db:
            result = serialize(db.get(Scan, id), db)
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
        print(f"Report saved to {args.output}. Status: {result['status']}")
    else:
        print(output)
    sys.exit(0 if result["status"] == "completed" else 1)


if __name__ == "__main__":
    main()
