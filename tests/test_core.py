import unittest
from agent_failure_taxonomy_kit.core import (
    STAGES, ROOT_SIGNATURES, CASCADE_SIGNATURE, generate_traces,
    naive_attribution, scrub_trace, first_failure_attribution,
    per_stage_failure_rates, attribution_summary, run_all, check_report,
)


class TestStages(unittest.TestCase):
    def test_stage_set_exact(self):
        self.assertEqual(STAGES, ["planning", "tool-use", "retrieval", "state-tracking"])

    def test_no_verification_stage(self):
        self.assertNotIn("verification", STAGES)
        self.assertNotIn("verification", ROOT_SIGNATURES)

    def test_root_signature_per_stage(self):
        self.assertEqual(set(ROOT_SIGNATURES), set(STAGES))
        self.assertEqual(len(set(ROOT_SIGNATURES.values())), 4)


class TestGeneration(unittest.TestCase):
    def test_deterministic_traces(self):
        self.assertEqual(generate_traces(), generate_traces())

    def test_counts(self):
        traces = generate_traces()
        self.assertEqual(len(traces), 60)
        failed = [t for t in traces if t.planted_failure_stage is not None]
        self.assertEqual(len(failed), 48)
        self.assertEqual(len(traces) - len(failed), 12)

    def test_trace_shape(self):
        for t in generate_traces():
            self.assertEqual([s.stage for s in t.steps], STAGES)
            roots = [s for s in t.steps if s.status == "root_failure"]
            if t.planted_failure_stage is None:
                self.assertEqual(roots, [])
                self.assertTrue(all(s.status == "ok" for s in t.steps))
            else:
                self.assertEqual(len(roots), 1)
                self.assertEqual(roots[0].stage, t.planted_failure_stage)
                self.assertEqual(roots[0].signature, ROOT_SIGNATURES[t.planted_failure_stage])

    def test_cascade_only_downstream(self):
        for t in generate_traces():
            if t.planted_failure_stage is None:
                continue
            k = STAGES.index(t.planted_failure_stage)
            for idx, s in enumerate(t.steps):
                if s.status == "cascade_symptom":
                    self.assertGreater(idx, k)
                    self.assertEqual(s.signature, CASCADE_SIGNATURE)
            # immediate next stage always symptomatic when one exists
            if k + 1 < len(STAGES):
                self.assertEqual(t.steps[k + 1].status, "cascade_symptom")

    def test_all_stages_get_failures(self):
        rates = per_stage_failure_rates(generate_traces())
        for stage in STAGES:
            self.assertEqual(rates[stage]["planted_failures"], 12)


class TestScrubber(unittest.TestCase):
    def test_scrub_masks_only_cascade(self):
        traces = generate_traces()
        for t in traces:
            scrubbed = scrub_trace(t)
            for orig, new in zip(t.steps, scrubbed):
                if orig.status == "cascade_symptom":
                    self.assertEqual(new.status, "ok")
                    self.assertIsNone(new.signature)
                else:
                    self.assertEqual(new, orig)

    def test_scrubbed_trace_first_failure_is_planted(self):
        for t in generate_traces():
            self.assertEqual(first_failure_attribution(t), t.planted_failure_stage)


class TestAttribution(unittest.TestCase):
    def setUp(self):
        self.traces = generate_traces()
        self.summary = attribution_summary(self.traces)

    def test_measured_accuracy_perfect(self):
        self.assertEqual(self.summary["measured_accuracy"], 1.0)
        self.assertEqual(self.summary["measured_misattributed_traces"], 0)

    def test_naive_misattributes(self):
        self.assertGreater(self.summary["naive_misattributed_failed_traces"], 0)
        self.assertGreater(self.summary["naive_misattribution_rate_failed"], 0.0)
        self.assertLess(self.summary["naive_accuracy"], 1.0)

    def test_naive_correct_when_failure_is_last_stage(self):
        for t in self.traces:
            if t.planted_failure_stage == "state-tracking":
                self.assertEqual(naive_attribution(t), "state-tracking")

    def test_naive_blames_downstream_for_early_failures(self):
        for t in self.traces:
            if t.planted_failure_stage in ("planning", "tool-use", "retrieval"):
                self.assertNotEqual(naive_attribution(t), t.planted_failure_stage)

    def test_clean_traces_attributed_none(self):
        for t in self.traces:
            if t.planted_failure_stage is None:
                self.assertIsNone(naive_attribution(t))
                self.assertIsNone(first_failure_attribution(t))

    def test_confusion_rows_sum_to_stage_failures(self):
        conf = self.summary["naive_confusion_by_planted_stage"]
        for stage in STAGES:
            self.assertEqual(sum(conf[stage].values()), 12)


class TestRatesAndReport(unittest.TestCase):
    def test_rates_sum(self):
        rates = per_stage_failure_rates(generate_traces())
        self.assertEqual(sum(r["planted_failures"] for r in rates.values()), 48)
        self.assertAlmostEqual(sum(r["share_of_failures"] for r in rates.values()), 1.0, places=5)

    def test_report_deterministic(self):
        self.assertEqual(run_all(), run_all())

    def test_report_structure(self):
        r = run_all()
        self.assertEqual(r["num_traces"], 60)
        self.assertEqual(r["stages"], STAGES)
        self.assertIn("attribution", r)
        self.assertIn("per_stage_failure_rates", r)

    def test_check_report_passes(self):
        ok, problems = check_report()
        self.assertTrue(ok, problems)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
