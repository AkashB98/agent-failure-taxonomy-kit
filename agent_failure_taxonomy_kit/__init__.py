"""Agent failure taxonomy kit: first-failure attribution on planted-failure traces."""
from .core import (
    STAGES,
    ROOT_SIGNATURES,
    CASCADE_SIGNATURE,
    Step,
    Trace,
    generate_traces,
    naive_attribution,
    scrub_trace,
    first_failure_attribution,
    per_stage_failure_rates,
    attribution_summary,
    run_all,
    check_report,
)

__all__ = [
    "STAGES",
    "ROOT_SIGNATURES",
    "CASCADE_SIGNATURE",
    "Step",
    "Trace",
    "generate_traces",
    "naive_attribution",
    "scrub_trace",
    "first_failure_attribution",
    "per_stage_failure_rates",
    "attribution_summary",
    "run_all",
    "check_report",
]
__version__ = "0.1.0"
