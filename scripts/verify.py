"""One entry point for offline checks and reviewable evidence."""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--desktop",
        action="store_true",
        help="also test a real local screenshot in memory; no upload",
    )
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    checks = [
        (
            "static",
            [
                "-m",
                "ruff",
                "check",
                "app",
                "scripts",
                "tests",
                "main.py",
                "--select",
                "E9,F",
            ],
        ),
        ("regression", ["-m", "unittest", "discover", "-s", "tests", "-v"]),
        (
            "baseline",
            [
                "scripts/evaluate.py",
                "--mode",
                "baseline",
                "--output",
                str(output / "baseline.json"),
            ],
        ),
        ("visual", ["scripts/render_demo.py", "--output", str(output / "screenshots")]),
    ]
    if args.desktop:
        checks.append(("desktop-foundation", ["scripts/foundation_demo.py"]))
    environment = {
        **os.environ,
        "PYTHONIOENCODING": "utf-8",
        "QT_QPA_PLATFORM": "offscreen",
    }
    results = []
    for name, arguments in checks:
        result = subprocess.run(
            [sys.executable, *arguments],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        (output / f"{name}.log").write_text(
            result.stdout + result.stderr, encoding="utf-8"
        )
        results.append(
            {
                "check": name,
                "command": ["python", *arguments],
                "exit_code": result.returncode,
            }
        )
        print(f"{name}: {'PASS' if result.returncode == 0 else 'FAIL'}", flush=True)
    report = {
        "created_at": datetime.now().astimezone().isoformat(),
        "python": sys.version.split()[0],
        "checks": results,
        "live_model_evaluated": False,
        "notice": "Offline tests and synthetic scenarios do not establish model accuracy or human effectiveness.",
    }
    (output / "verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return int(any(result["exit_code"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
