"""Command-line entry point for the foundation demo or desktop UI."""

import argparse

from scripts.foundation_demo import main as foundation_main


def main() -> int:
    parser = argparse.ArgumentParser(description="FlowGuard Windows task companion")
    parser.add_argument("--ui", action="store_true", help="launch the PyQt6 dashboard")
    parser.add_argument(
        "--demo", action="store_true", help="launch the interactive offline demo"
    )
    parser.add_argument("--data-dir", help="directory for local text session records")
    parser.add_argument(
        "--foundation", action="store_true", help="run the foundation acceptance check"
    )
    args = parser.parse_args()
    if not args.foundation:
        from app.ui import launch

        return launch(demo=args.demo, data_dir=args.data_dir)
    return foundation_main()


if __name__ == "__main__":
    raise SystemExit(main())
