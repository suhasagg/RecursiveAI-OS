"""CLI for research extensions; live calls are explicitly opt-in."""
import argparse
import json
import os
from .catalog import VARIANTS
from .provider import OpenAIText, ProviderError
from .registry import Registry
from .research import sweep, graph_answer, model_harness_matrix, HARNESSES

def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Bounded research extensions")
    parser.add_argument("--db", default="research.db")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("sweep")
    run.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS))
    graph = sub.add_parser("graph")
    graph.add_argument("query")
    graph.add_argument("--limit", type=int, default=24)
    graph.add_argument("--hops", type=int, default=2)
    graph.add_argument("--model")
    graph.add_argument("--allow-network", action="store_true")
    matrix = sub.add_parser("matrix")
    matrix.add_argument("--models", nargs="+", required=True)
    matrix.add_argument("--harnesses", nargs="+", choices=tuple(HARNESSES), default=list(HARNESSES))
    matrix.add_argument("--allow-network", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "sweep":
            result = sweep(Registry(args.db), args.variants)
        elif args.command == "graph":
            if args.allow_network and not args.model:
                raise ValueError("--model is required with --allow-network")
            provider = OpenAIText(args.model, allow_network=args.allow_network) if args.model else None
            result = graph_answer(Registry(args.db), args.query, provider,
                                  limit=args.limit, hops=args.hops)
        else:
            if not 1 <= len(args.models) <= 2:
                raise ValueError("maximum two models per comparison")
            providers = [OpenAIText(m, allow_network=args.allow_network) for m in args.models]
            result = model_harness_matrix(providers, args.harnesses)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, ProviderError) as exc:
        parser.exit(2, f"error: {exc}\n")
    except KeyboardInterrupt:
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
