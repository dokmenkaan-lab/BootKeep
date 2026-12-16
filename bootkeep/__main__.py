"""Allow running via `python -m bootkeep`."""

from bootkeep.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
