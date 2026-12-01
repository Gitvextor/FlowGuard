"""Reproducible scenario evaluation. Baseline is not INA or FlowGuard AI."""

import argparse
import io
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from app.core.models import ActivityState, ContextSnapshot

LABELS = [state.value for state in ActivityState]


def metrics(expected, predicted):
    if len(expected) != len(predicted) or not expected:
        raise ValueError(
            "Expected and predicted labels must have equal non-zero lengths."
        )
    if any(v not in LABELS for v in expected):
        raise ValueError("Unknown reference label.")
    if any(v not in LABELS + [None] for v in predicted):
        raise ValueError("Unknown prediction label.")
    matrix = {
        truth: {guess: 0 for guess in LABELS + ["UNAVAILABLE"]} for truth in LABELS
    }
    for truth, guess in zip(expected, predicted):
        matrix[truth][guess or "UNAVAILABLE"] += 1
    per_class = {}
    for label in LABELS:
        tp = matrix[label][label]
        support = sum(matrix[label].values())
        predicted_count = sum(matrix[truth][label] for truth in LABELS)
        precision = tp / predicted_count if predicted_count else 0
        recall = tp / support if support else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        per_class[label] = dict(
            precision=precision, recall=recall, f1=f1, support=support
        )
    return dict(
        total=len(expected),
        accuracy=sum(a == b for a, b in zip(expected, predicted)) / len(expected),
        macro_f1=sum(v["f1"] for v in per_class.values()) / len(LABELS),
        necessary_detour_recall=per_class["NECESSARY_DETOUR"]["recall"],
        unavailable=sum(v is None for v in predicted),
        per_class=per_class,
        confusion_matrix=matrix,
    )


def synthetic_image(case):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1280, 720), "#f7f8f3")
    draw = ImageDraw.Draw(image)
    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    font = next(
        (ImageFont.truetype(str(p), 24) for p in candidates if p.exists()),
        ImageFont.load_default(),
    )
    draw.rectangle((0, 0, 1280, 66), fill="#23745b")
    draw.text((24, 20), case["app_name"], font=font, fill="white")
    lines = [
        "SYNTHETIC SCENARIO / 非真实用户屏幕",
        case["window_title"],
        case["screen_text"],
    ]
    for index, line in enumerate(lines):
        draw.text((40, 120 + index * 90), line, font=font, fill="#233d31")
    output = io.BytesIO()
    image.save(output, format="JPEG")
    return output.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["baseline", "live"], default="baseline")
    parser.add_argument(
        "--cases", type=Path, default=ROOT / "evaluation/scenarios.json"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--allow-upload",
        action="store_true",
        help="send synthetic scenario images to the configured provider",
    )
    args = parser.parse_args(argv)
    dataset = json.loads(args.cases.read_text(encoding="utf-8"))
    cases = dataset["cases"]
    ids = [c["id"] for c in cases]
    if not cases or len(ids) != len(set(ids)):
        parser.error("Dataset must contain cases with unique IDs.")
    required = (
        "id",
        "task",
        "app_name",
        "primary_app",
        "window_title",
        "screen_text",
        "expected",
    )
    for case in cases:
        if any(
            not isinstance(case.get(key), str) or not case[key].strip()
            for key in required
        ):
            parser.error("Every scenario requires non-empty text fields.")
        if case["expected"] not in LABELS:
            parser.error("Invalid reference label. No request was sent.")
    classifier = None
    model = "primary-app-baseline"
    if args.mode == "live":
        from app.ai import LLMClient, LLMActivityClassifier
        from app.config.api_config import APISettings

        settings = APISettings.from_env()
        if not settings.is_configured or not args.allow_upload:
            parser.error(
                "Live mode requires a configured API key and --allow-upload. No request was sent."
            )
        classifier = LLMActivityClassifier(LLMClient(settings))
        model = f"{settings.provider.value}/{settings.model}"
    rows = []
    for case in cases:
        start = time.perf_counter()
        error = None
        confidence = None
        if classifier is None:
            prediction = (
                "MAIN_TASK"
                if case["app_name"].casefold() == case["primary_app"].casefold()
                else "DISTRACTION"
            )
        else:
            context = ContextSnapshot(
                datetime.now().astimezone(),
                case["task"],
                case["app_name"],
                case["window_title"],
                synthetic_image(case),
            )
            try:
                result = classifier.classify(context)
                prediction, confidence = result.state.value, result.confidence
            except Exception as exc:
                prediction, error = None, str(exc)
        rows.append(
            dict(
                id=case["id"],
                expected=case["expected"],
                predicted=prediction,
                confidence=confidence,
                elapsed_ms=round((time.perf_counter() - start) * 1000, 2),
                error=error,
            )
        )
    report = dict(
        dataset_version=dataset["dataset_version"],
        provenance=dataset["provenance"],
        mode=args.mode,
        model=model,
        created_at=datetime.now().astimezone().isoformat(),
        caveat="Synthetic development scenarios; not a human study or a real-world effectiveness claim.",
        metrics=metrics([r["expected"] for r in rows], [r["predicted"] for r in rows]),
        results=rows,
        failures=[r for r in rows if r["expected"] != r["predicted"]],
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {"mode": args.mode, **report["metrics"]}, ensure_ascii=False, indent=2
        )
    )
    return 1 if report["metrics"]["unavailable"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
