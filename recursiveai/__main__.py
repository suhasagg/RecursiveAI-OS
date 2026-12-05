import argparse
import json
import os
from .catalog import VARIANTS
from .registry import Registry
from .dashboard import serve

def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description="Governed local research evidence workbench")
    p.add_argument("--db", default="research.db")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("init", "list", "verify"):
        sub.add_parser(name)
    run = sub.add_parser("run")
    run.add_argument("--variant", choices=VARIANTS, required=True)
    review = sub.add_parser("review")
    review.add_argument("id")
    review.add_argument("--decision", choices=("approve", "reject"), required=True)
    rollback = sub.add_parser("rollback")
    for parser in (review, rollback):
        parser.add_argument("--reviewer", required=True)
        parser.add_argument("--reason", required=True)
    dash = sub.add_parser("dashboard")
    dash.add_argument("--port", type=int, default=8765)
    args = p.parse_args()
    try:
        r = Registry(args.db)
        if args.command == "init":
            result = {"initialized": args.db}
        elif args.command == "run":
            result = r.run(args.variant)
        elif args.command == "review":
            result = r.review(args.id, args.decision, args.reviewer, args.reason)
        elif args.command == "rollback":
            result = r.rollback(args.reviewer, args.reason)
        elif args.command == "list":
            result = r.snapshot()
        elif args.command == "verify":
            valid = r.verify()
            print(json.dumps({"valid": valid}))
            return 0 if valid else 1
        else:
            if not 1 <= args.port <= 65535:
                raise ValueError("invalid port")
            serve(r, args.port)
            return 0
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError) as exc:
        p.exit(2, f"error: {exc}\n")
    except KeyboardInterrupt:
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
