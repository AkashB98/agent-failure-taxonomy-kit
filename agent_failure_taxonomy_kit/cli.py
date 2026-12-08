"""CLI: python -m agent_failure_taxonomy_kit run|demo|check"""
from __future__ import annotations

import argparse
import json
import sys

from .core import check_report, run_all


def main(argv=None):
    parser = argparse.ArgumentParser(prog="agent-failure-taxonomy-kit", description="Measure first-failure attribution vs naive last-symptom attribution on planted-failure agent traces.")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("run", help="Run the full evaluation and print the report as JSON")
    sub.add_parser("demo", help="Print a short human-readable demo summary")
    sub.add_parser("check", help="Verify report invariants; exit 0 only if all pass")
    args = parser.parse_args(argv)
    if args.cmd == "check":
        ok, problems = check_report()
        if ok:
            print("check: OK — measured attribution recovers every planted first failure; naive misattribution present; report deterministic.")
            return 0
        for p in problems:
            print(f"check: FAIL — {p}")
        return 1
    report = run_all()
    if args.cmd == "demo":
        att = report["attribution"]
        pct = att["naive_misattribution_rate_failed"] * 100
        print("Agent failure taxonomy kit — demo (synthetic planted-failure traces)")
        print(f"  traces={att['total_traces']} failed={att['failed_traces']} clean={att['clean_traces']}")
        print(f"  HEADLINE: naive last-symptom attribution misattributes {pct:.1f}% of failed traces "
              f"({att['naive_misattributed_failed_traces']}/{att['failed_traces']})")
        print(f"  measured first-failure attribution accuracy={att['measured_accuracy']:.3f} "
              f"vs naive accuracy={att['naive_accuracy']:.3f}")
        print("  Per-stage failure rates (share of failed traces):")
        for stage, r in report["per_stage_failure_rates"].items():
            print(f"    {stage}: {r['planted_failures']} planted, share_of_failures={r['share_of_failures']:.3f}")
        return 0
    # default / run
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
