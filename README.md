# agent-failure-taxonomy-kit

**Measure first-failure attribution in multi-step agent traces — instead of blaming whichever stage screamed last.**

> This kit works on synthetic traces with failures planted at known stages, so attribution can be scored against ground truth. It makes no claim about any real agent. Its signatures are deterministic planted rules, so the numbers show how the *attribution method* behaves — nothing more.

## Why this exists

- Failure-centric agent evaluation is moving fast: a December 7, 2026 arXiv line of work argues agent evals should be organised around *where* failures start, not just whether the final answer was wrong.
- Agent observability tooling (e.g. Trigger.dev's agent observability launch) is making full multi-step traces the normal debugging surface.

When an agent fails mid-run, the damage cascades: every later step works from the broken state and produces its own symptoms. A debugger who reads the trace backwards — or blames the last, loudest symptom — will "fix" a healthy downstream stage and leave the real cause in place. This kit quantifies exactly that mistake.

## What it proves

About the builder: designing an attribution measurement with planted ground truth — a scrubber that separates root failures from cascade symptoms, a naive baseline measured honestly against it, and a confusion breakdown showing *where* the naive method sends you instead. That is forward-deployed / applied-AI debugging work: find the first failure, not the last symptom.

## How it works

- **Stages (4, in execution order):** `planning`, `tool-use`, `retrieval`, `state-tracking`. Verification is folded into state-tracking — it is not a separate stage.
- **Synthetic traces (60, seed 42):** one step per stage. 48 traces carry a planted first failure (12 per stage, rotating); 12 are clean. The failing step carries that stage's deterministic root signature (e.g. planning → `plan_omits_required_subgoal`).
- **Cascade symptoms:** steps downstream of the failure can show a generic cascade signature (`downstream_symptom_of_upstream_failure`) — the immediate next stage always does, later stages with seeded probability. Symptoms never appear upstream of the planted failure.
- **Naive attribution:** blame the stage of the *last* symptomatic step.
- **Measured attribution (the scrubber):** mask every cascade-symptom step, then blame the *first* remaining failure. Attribution is measured against the planted stage — the scorer walks the (scrubbed) trace, it does not read the generator's config.
- **Deterministic signatures only.** No statistical or anomaly scoring anywhere — that is a different tool's job.

## Headline numbers (from the actual eval run)

From `eval_report.json` (`python3 run_evals.py`, 60 traces, seed 42):

> **Naive last-symptom attribution misattributes 75.0% of failed traces (36/48).**

| Method | Accuracy (all 60 traces) | Misattributed failed traces |
|---|---|---|
| naive (last symptom) | 0.400 | 36 / 48 (75.0%) |
| measured (scrub → first failure) | 1.000 | 0 / 48 |

Where the naive method sends you instead (rows = planted stage, columns = naive blame):

| Planted | → planning | → tool-use | → retrieval | → state-tracking |
|---|---|---|---|---|
| planning | 0 | 0 | 1 | 11 |
| tool-use | 0 | 0 | 1 | 11 |
| retrieval | 0 | 0 | 0 | 12 |
| state-tracking | 0 | 0 | 0 | 12 |

The pattern is the point: the naive method is only right when the failure happens to be at the final stage. Every earlier failure gets blamed on a downstream stage — overwhelmingly on state-tracking, the last step in the trace — so a team trusting it would keep "fixing" state-tracking while planning, tool-use, and retrieval failures recur.

Per-stage failure rates (supporting detail): 12 planted failures per stage — 25.0% of failed traces and 20.0% of all traces each, by construction of the generator.

## Run it

```bash
python3 demo.py                  # short summary, exit 0
python3 run_evals.py             # writes byte-stable eval_report.json
python3 -m agent_failure_taxonomy_kit run    # full report as JSON
python3 -m agent_failure_taxonomy_kit demo
python3 -m agent_failure_taxonomy_kit check  # invariant self-check, exit 0/1
python3 -m unittest discover -s tests -v     # 20 tests
```

Stdlib only. No network, no API keys, no personal data. Deterministic: `eval_report.json` is byte-stable across runs (sorted keys, no timestamps, rounded values).

## Honest limits

- Planted signatures are cleanly separable by design: the scrubber knows the cascade signature exactly, so measured attribution is perfect *here*. In a real trace, cascade symptoms are not labelled — separating them from root failures is the hard, unsolved part, and this kit does not solve it.
- One step per stage and a single planted failure per trace. Real traces have many steps per stage and can fail in more than one place; first-failure attribution gets harder, not easier.
- Cascade spread is a simple stated rule (next stage always, later stages at seeded 0.75), not an empirical model of how real failures propagate.
- 60 synthetic traces demonstrate the measurement design; they estimate nothing about any real system.

## POC framing

This is a proof-of-concept measurement harness. To use the design on real traces: replace the generator with your logged agent traces, replace planted ground truth with human-labelled first failures on a sample, keep the naive-vs-measured comparison and the confusion breakdown, and report the misattribution rate before trusting any per-stage failure dashboard. The contribution is the protocol, not the simulated scores.

## License

MIT — see `LICENSE`.
