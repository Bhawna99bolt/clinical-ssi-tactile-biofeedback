
import math
import unittest

import clinical_ssi_tactile_biofeedback as ssi


class TestSensorValidation(unittest.TestCase):
    def test_all_supported_sensor_mappings(self):
        for disorder, sensors in ssi.VALID_SENSORS.items():
            for sensor in sensors:
                with self.subTest(disorder=disorder, sensor=sensor):
                    result = ssi.validate_clinical_session(
                        disorder, sensor, 42
                    )
                    self.assertTrue(result["sensor_compatible"])
                    self.assertEqual(
                        result["session_status"], "configuration_valid"
                    )

    def test_incompatible_sensor_is_rejected(self):
        result = ssi.validate_clinical_session("aphasia", "ema", 42)
        self.assertFalse(result["sensor_compatible"])
        self.assertEqual(
            result["session_status"], "clinical_sensor_mismatch"
        )

    def test_disorder_and_sensor_are_normalized(self):
        result = ssi.validate_clinical_session(" LARYNGECTOMY ", " PMA ", 42)
        self.assertEqual(result["disorder"], "laryngectomy")
        self.assertEqual(result["active_sensor"], "pma")

    def test_invalid_disorder(self):
        with self.assertRaises(ValueError):
            ssi.validate_clinical_session("unknown", "eeg", 42)

    def test_invalid_sensor(self):
        with self.assertRaises(ValueError):
            ssi.validate_clinical_session("aphasia", "unknown", 42)


class TestLatencyClassification(unittest.TestCase):
    def test_latency_boundaries(self):
        cases = [
            (0, "ideal_real_time"),
            (50, "ideal_real_time"),
            (50.001, "acceptable_real_time"),
            (100, "acceptable_real_time"),
            (100.001, "hesitation_warning"),
            (199.999, "hesitation_warning"),
            (200, "disruptive_delay_blocked"),
            (250, "disruptive_delay_blocked"),
        ]

        for latency, expected in cases:
            with self.subTest(latency=latency):
                result = ssi.classify_latency(latency)
                self.assertEqual(result["category"], expected)

    def test_disruptive_latency_blocks_audio(self):
        result = ssi.classify_latency(200)
        self.assertFalse(result["audio_feedback_allowed"])
        self.assertTrue(result["tactile_fallback_required"])
        self.assertTrue(result["disruptive_delay_blocked"])

    def test_normal_latency_allows_audio(self):
        result = ssi.classify_latency(50)
        self.assertTrue(result["audio_feedback_allowed"])
        self.assertFalse(result["tactile_fallback_required"])

    def test_invalid_latency_values(self):
        invalid_values = [-1, True, "50", None, float("nan"),
                          float("inf"), -float("inf")]

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ssi.classify_latency(value)


class TestTactileBiofeedback(unittest.TestCase):
    def test_all_supported_cues(self):
        cues = [
            "articulation_onset_pulse",
            "misalignment_double_tap",
            "fatigue_rest_cue",
        ]

        for cue in cues:
            with self.subTest(cue=cue):
                result = ssi.generate_tactile_biofeedback(cue_type=cue)
                self.assertEqual(result["selected_cue"], cue)
                self.assertFalse(
                    result["physical_actuation_performed"]
                )
                self.assertFalse(result["tactile_hardware_connected"])

    def test_default_cue(self):
        result = ssi.generate_tactile_biofeedback()
        self.assertEqual(
            result["selected_cue"], "articulation_onset_pulse"
        )

    def test_delayed_audio_requests_tactile_fallback(self):
        result = ssi.generate_tactile_biofeedback(audio_latency_ms=200)
        self.assertTrue(result["audio_feedback_blocked"])
        self.assertTrue(result["local_tactile_fallback_requested"])
        self.assertIsNotNone(result["caregiver_braille_alert"])

    def test_unavailable_audio_requests_fallback(self):
        result = ssi.generate_tactile_biofeedback(audio_available=False)
        self.assertTrue(result["audio_feedback_blocked"])
        self.assertTrue(result["local_tactile_fallback_requested"])
        self.assertIsNotNone(result["caregiver_braille_alert"])

    def test_fallback_uses_default_tactile_cue(self):
        result = ssi.generate_tactile_biofeedback(
            cue_type="fatigue_rest_cue",
            audio_latency_ms=200,
        )
        self.assertEqual(
            result["selected_cue"], "articulation_onset_pulse"
        )

    def test_braille_alert_encoding(self):
        result = ssi.encode_braille("HELP")
        self.assertEqual(result["encoding"], "six_dot_braille")
        self.assertEqual(result["message"], "HELP")
        self.assertEqual(result["cell_count"], 4)
        self.assertEqual(len(result["cells"]), 4)
        self.assertFalse(result["hardware_output"])

    def test_braille_rejects_unsupported_characters(self):
        with self.assertRaises(ValueError):
            ssi.encode_braille("HELP!")

    def test_invalid_cue_is_rejected(self):
        with self.assertRaises(ValueError):
            ssi.generate_tactile_biofeedback(cue_type="unknown")

    def test_invalid_audio_available_is_rejected(self):
        with self.assertRaises(ValueError):
            ssi.generate_tactile_biofeedback(audio_available=1)

    def test_invalid_caregiver_message_is_rejected(self):
        with self.assertRaises(ValueError):
            ssi.generate_tactile_biofeedback(
                audio_available=False,
                caregiver_message="HELP!",
            )


class TestDialogueRouting(unittest.TestCase):
    def test_fatigue_routing_boundaries(self):
        cases = [
            (0.0, "tier_3_continuous_speech"),
            (0.499, "tier_3_continuous_speech"),
            (0.50, "tier_2_caregiver_dialogue"),
            (0.799, "tier_2_caregiver_dialogue"),
            (0.80, "tier_1_emergency_vowels"),
            (1.0, "tier_1_emergency_vowels"),
        ]

        for fatigue, expected in cases:
            with self.subTest(fatigue=fatigue):
                result = ssi.route_incremental_dialogue(fatigue)
                self.assertEqual(
                    result["selected_vocabulary_tier"], expected
                )

    def test_high_fatigue_requests_rest(self):
        result = ssi.route_incremental_dialogue(0.80)
        self.assertTrue(result["rest_cue_required"])
        self.assertEqual(
            result["recommended_tactile_cue"], "fatigue_rest_cue"
        )

    def test_drift_triggers_recalibration(self):
        result = ssi.route_incremental_dialogue(
            fatigue_score=0.25,
            drift_score=0.30,
        )
        self.assertTrue(result["sensor_drift_detected"])
        self.assertTrue(result["recalibration_required"])
        self.assertEqual(
            result["selected_vocabulary_tier"],
            "tier_2_caregiver_dialogue",
        )
        self.assertEqual(
            result["recommended_tactile_cue"],
            "misalignment_double_tap",
        )

    def test_high_fatigue_takes_precedence_over_drift(self):
        result = ssi.route_incremental_dialogue(
            fatigue_score=0.85,
            drift_score=0.50,
        )
        self.assertEqual(
            result["selected_vocabulary_tier"],
            "tier_1_emergency_vowels",
        )
        self.assertTrue(result["rest_cue_required"])
        self.assertEqual(
            result["recommended_tactile_cue"],
            "misalignment_double_tap",
        )

    def test_emergency_phrase_is_accepted(self):
        result = ssi.route_incremental_dialogue(
            fatigue_score=0.85,
            requested_phrase="HELP",
        )
        self.assertEqual(result["selected_phrase"], "HELP")
        self.assertFalse(result["requested_phrase_rejected"])

    def test_non_emergency_phrase_rejected_in_tier_one(self):
        result = ssi.route_incremental_dialogue(
            fatigue_score=0.85,
            requested_phrase="CONTINUOUS SPEECH",
        )
        self.assertIsNone(result["selected_phrase"])
        self.assertTrue(result["requested_phrase_rejected"])

    def test_invalid_fatigue_and_drift_scores(self):
        invalid_values = [-0.1, 1.1, True, "0.5",
                          None, float("nan"), float("inf")]

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    ssi.route_incremental_dialogue(value)

                with self.assertRaises(ValueError):
                    ssi.route_incremental_dialogue(0.2, value)

    def test_requested_phrase_must_be_string(self):
        with self.assertRaises(ValueError):
            ssi.route_incremental_dialogue(
                0.2, requested_phrase=123
            )


class TestTelemetryIntegration(unittest.TestCase):
    def test_valid_configuration(self):
        result = ssi.build_telemetry(
            disorder="laryngectomy",
            sensor="pma",
            phrase="HELP",
            latency_ms=38,
        )
        self.assertEqual(result["overall_status"], "simulation_ready")
        self.assertTrue(
            result["clinical_session_validation"]["sensor_compatible"]
        )

    def test_disruptive_latency_integration(self):
        result = ssi.build_telemetry(
            disorder="laryngectomy",
            sensor="pma",
            phrase="HELP",
            latency_ms=235,
        )
        self.assertEqual(
            result["overall_status"], "audio_blocked_tactile_fallback"
        )
        self.assertTrue(
            result["tactile_biofeedback"]["audio_feedback_blocked"]
        )
        self.assertIsNotNone(
            result["tactile_biofeedback"]["caregiver_braille_alert"]
        )

    def test_incompatible_sensor_integration(self):
        result = ssi.build_telemetry(
            disorder="aphasia",
            sensor="ema",
            phrase="HELP",
            latency_ms=42,
        )
        self.assertEqual(
            result["overall_status"], "clinical_sensor_mismatch"
        )

    def test_all_five_demo_scenarios(self):
        result = ssi.run_demo()
        self.assertEqual(result["scenario_count"], 5)
        self.assertEqual(len(result["reports"]), 5)

        expected_statuses = [
            "simulation_ready",
            "fatigue_adaptation_active",
            "audio_blocked_tactile_fallback",
            "sensor_recalibration_required",
            "clinical_sensor_mismatch",
        ]

        actual_statuses = [
            report["overall_status"] for report in result["reports"]
        ]
        self.assertEqual(actual_statuses, expected_statuses)

    def test_demo_reports_are_simulation_only(self):
        result = ssi.run_demo()

        for report in result["reports"]:
            with self.subTest(case=report["demo_case"]):
                tactile = report["tactile_biofeedback"]
                self.assertFalse(tactile["physical_actuation_performed"])
                self.assertFalse(tactile["tactile_hardware_connected"])

    def test_disclaimer_is_present(self):
        result = ssi.run_demo()
        self.assertEqual(
            result["research_disclaimer"],
            ssi.RESEARCH_DISCLAIMER,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
