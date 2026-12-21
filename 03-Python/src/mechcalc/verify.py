"""Run: python -m mechcalc.verify input.json [--tolerance-percent N] [--output report.json]."""
import argparse
import json
from pathlib import Path
import sys

from mechcalc.verification import verify_design
from mechcalc.verification_config import DEFAULT_RELATIVE_TOLERANCE_PERCENT


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--tolerance-percent", type=float, default=DEFAULT_RELATIVE_TOLERANCE_PERCENT)
    args = parser.parse_args(argv)
    try:
        if args.output and args.input.resolve() == args.output.resolve():
            raise ValueError("report cannot overwrite input")
        document = json.loads(args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=_no_duplicate_keys)
        report = verify_design(document, tolerance_percent=args.tolerance_percent)
        if args.output:
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                   encoding="utf-8")
        rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(rendered)
        return 0 if report["overall"] == "整体通过" else 1
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        print(f"Invalid verification request: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
