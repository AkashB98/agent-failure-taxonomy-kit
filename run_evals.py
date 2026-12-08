#!/usr/bin/env python3
"""Run evals and write byte-stable eval_report.json (sorted keys, no timestamps)."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from agent_failure_taxonomy_kit.core import run_all


def main():
    report = run_all()
    out = pathlib.Path(__file__).parent / "eval_report.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {out}")
    att = report["attribution"]
    print(f"traces={att['total_traces']} failed={att['failed_traces']} clean={att['clean_traces']}")
    print(f"naive_misattributed_failed={att['naive_misattributed_failed_traces']} "
          f"rate_failed={att['naive_misattribution_rate_failed']} naive_accuracy={att['naive_accuracy']}")
    print(f"measured_accuracy={att['measured_accuracy']} measured_misattributed={att['measured_misattributed_traces']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
