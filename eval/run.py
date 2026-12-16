"""Compatibility alias so both `python -m eval.run_eval` and `python -m eval.run` work."""

from eval.run_eval import main

if __name__ == "__main__":
    raise SystemExit(main())
