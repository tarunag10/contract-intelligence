"""Compatibility entry point forwarding to contract_intelligence.cli."""
from contract_intelligence.cli import build_parser, main

__all__ = ["build_parser", "main"]

if __name__ == "__main__":
    raise SystemExit(main())
