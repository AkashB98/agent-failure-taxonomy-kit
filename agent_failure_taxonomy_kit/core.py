"""Core logic: planted-failure agent traces and first-failure attribution.

This kit SIMULATES a measurement design on synthetic traces. Failures are
planted at a known stage of a multi-step agent trace; later stages then show
cascade symptoms caused by the upstream failure. Two attribution methods are
compared:

- naive: blame the stage of the LAST symptomatic step (what a quick log
  skim does — the loudest, latest symptom wins).
- measured: scrub the trace first — mask every step whose signature is a
  cascade symptom — then blame the stage of the FIRST remaining failure.
  That is first-failure attribution.

Signatures are deterministic stage signatures only. There is no statistical
or anomaly scoring anywhere in this kit.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

# The pipeline stages, in execution order. Verification is deliberately NOT
# a stage: it is folded into state-tracking.
STAGES = [
    "planning",
    "tool-use",
    "retrieval",
    "state-tracking",
]

# Deterministic root-cause signature planted at the failing step of a stage.
ROOT_SIGNATURES = {
    "planning": "plan_omits_required_subgoal",
    "tool-use": "tool_called_with_wrong_arguments",
    "retrieval": "retrieved_context_missing_key_fact",
    "state-tracking": "tracked_state_contradicts_earlier_step",
}

# Signature shown by later steps that are only suffering the downstream
# effect of an upstream failure. The scrubber masks exactly these.
CASCADE_SIGNATURE = "downstream_symptom_of_upstream_failure"


@dataclass(frozen=True)
class Step:
    stage: str
    status: str  # "ok" | "root_failure" | "cascade_symptom"
    signature: str | None  # None when ok


@dataclass(frozen=True)
class Trace:
    trace_id: str
    steps: tuple  # tuple of Step, one per stage, in STAGES order
    planted_failure_stage: str | None  # None for clean traces


def generate_traces(n=60, seed=42):
    """Deterministic synthetic traces with planted first failures.

    Pattern: every 5th trace is clean; the rest get a first failure at a
    stage rotating through STAGES. A seeded RNG decides which downstream
    stages show cascade symptoms, with one guarantee: the stage immediately
    after the failure (when one exists) always shows a symptom, so the
    naive last-symptom method is genuinely tested. Identical on every run.
    """
    rng = random.Random(seed)
    traces = []
    fail_counter = 0
    for i in range(n):
        if i % 5 == 4:
            planted = None
        else:
            planted = STAGES[fail_counter % len(STAGES)]
            fail_counter += 1
        steps = []
        for idx, stage in enumerate(STAGES):
            if planted is None or idx < STAGES.index(planted):
                steps.append(Step(stage, "ok", None))
            elif stage == planted:
                steps.append(Step(stage, "root_failure", ROOT_SIGNATURES[stage]))
            else:
                # Downstream of the planted failure: cascade symptom.
                # Immediate next stage always symptomatic; later stages
                # symptomatic with seeded probability 0.75.
                if idx == STAGES.index(planted) + 1 or rng.random() < 0.75:
                    steps.append(Step(stage, "cascade_symptom", CASCADE_SIGNATURE))
                else:
                    steps.append(Step(stage, "ok", None))
        traces.append(Trace(f"trace-{i+1:02d}", tuple(steps), planted))
    return traces


def naive_attribution(trace):
    """Blame the stage of the LAST symptomatic step (root or cascade)."""
    blamed = None
    for step in trace.steps:
        if step.status != "ok":
            blamed = step.stage
    return blamed


def scrub_trace(trace):
    """Mask later-stage cascade symptoms.

    Returns a new tuple of steps with every cascade-symptom step replaced
    by a clean step. Root failures and clean steps are untouched, so the
    first remaining failure is the planted first failure.
    """
    return tuple(
        Step(step.stage, "ok", None) if step.status == "cascade_symptom" else step
        for step in trace.steps
    )


def first_failure_attribution(trace):
    """Scrub cascade symptoms, then blame the FIRST remaining failure."""
    for step in scrub_trace(trace):
        if step.status == "root_failure":
            return step.stage
    return None


def per_stage_failure_rates(traces):
    """Planted failures per stage: share of all traces and of failures."""
    total = len(traces)
    failed = [t for t in traces if t.planted_failure_stage is not None]
    rates = {}
    for stage in STAGES:
        count = sum(1 for t in failed if t.planted_failure_stage == stage)
        rates[stage] = {
            "planted_failures": count,
            "share_of_all_traces": round(count / total, 6) if total else 0.0,
            "share_of_failures": round(count / len(failed), 6) if failed else 0.0,
        }
    return rates


def attribution_summary(traces):
    """Compare naive vs measured attribution against the planted truth."""
    total = len(traces)
    failed = [t for t in traces if t.planted_failure_stage is not None]
    naive_wrong_failed = 0
    naive_wrong_all = 0
    measured_wrong = 0
    naive_confusion = {s: {s2: 0 for s2 in STAGES} for s in STAGES}
    for t in traces:
        naive = naive_attribution(t)
        measured = first_failure_attribution(t)
        if naive != t.planted_failure_stage:
            naive_wrong_all += 1
            if t.planted_failure_stage is not None:
                naive_wrong_failed += 1
        if measured != t.planted_failure_stage:
            measured_wrong += 1
        if t.planted_failure_stage is not None and naive is not None:
            naive_confusion[t.planted_failure_stage][naive] += 1
    return {
        "total_traces": total,
        "failed_traces": len(failed),
        "clean_traces": total - len(failed),
        "naive_misattributed_failed_traces": naive_wrong_failed,
        "naive_misattribution_rate_failed": round(naive_wrong_failed / len(failed), 6) if failed else 0.0,
        "naive_misattribution_rate_all": round(naive_wrong_all / total, 6) if total else 0.0,
        "naive_accuracy": round((total - naive_wrong_all) / total, 6) if total else 0.0,
        "measured_misattributed_traces": measured_wrong,
        "measured_accuracy": round((total - measured_wrong) / total, 6) if total else 0.0,
        "naive_confusion_by_planted_stage": naive_confusion,
    }


def run_all(n=60, seed=42):
    traces = generate_traces(n=n, seed=seed)
    return {
        "seed": seed,
        "num_traces": len(traces),
        "stages": list(STAGES),
        "root_signatures": dict(ROOT_SIGNATURES),
        "cascade_signature": CASCADE_SIGNATURE,
        "attribution": attribution_summary(traces),
        "per_stage_failure_rates": per_stage_failure_rates(traces),
        "note": "Synthetic planted-failure traces; attribution is measured against the planted first failure, never read off the generator config at scoring time.",
    }


def check_report(report=None):
    """Self-check invariants. Returns (ok, list_of_problems)."""
    if report is None:
        report = run_all()
    problems = []
    att = report["attribution"]
    if report["stages"] != STAGES:
        problems.append("stage list drifted from STAGES")
    if "verification" in report["stages"]:
        problems.append("verification must not be a stage")
    if att["measured_accuracy"] != 1.0:
        problems.append("measured first-failure attribution must recover every planted stage")
    if att["naive_misattributed_failed_traces"] <= 0:
        problems.append("naive method should misattribute at least one failed trace")
    rates = report["per_stage_failure_rates"]
    if sum(r["planted_failures"] for r in rates.values()) != att["failed_traces"]:
        problems.append("per-stage planted failures do not sum to failed traces")
    if run_all() != report:
        problems.append("report is not deterministic")
    return (not problems, problems)
