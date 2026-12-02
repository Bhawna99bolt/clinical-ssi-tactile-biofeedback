
# Copyright (c) 2026 Bhawna Ahirwar
# Licensed under the MIT License. See LICENSE file in the project root.

"""
Clinical SSI Tactile Biofeedback
================================

Zero-dependency Python 3.8+ research Proof-of-Concept.

Implements:
    1. Disorder-aware biosignal sensor validation and latency guarding.
    2. Deterministic simulated vibrotactile biofeedback cues.
    3. Six-dot Braille caregiver alert encoding.
    4. Fatigue-aware incremental vocabulary routing.
    5. Inter-session sensor drift monitoring.
    6. Five reproducible clinical simulation scenarios.
    7. JSON CLI output and stdin JSON input.

IMPORTANT:
    This software simulates decision logic and tactile event generation.
    It does not communicate with physical haptic hardware, acquire
    biosignals, perform speech recognition, synthesize speech, or
    provide clinical diagnosis or treatment.

Research Disclaimer:
    For research and simulation prototyping only; not certified for
    clinical or diagnostic use.
"""

import argparse
import json
import math
import sys
import time


RESEARCH_DISCLAIMER = (
    "For research and simulation prototyping only; "
    "not certified for clinical or diagnostic use."
)

VERSION = "1.0.0"

VALID_SENSORS = {
    "aphasia": ["eeg", "ecog"],
    "apraxia": ["eeg", "ecog"],
    "dysarthria": ["eeg", "ecog", "semg"],
    "laryngectomy": [
        "eeg",
        "ecog",
        "semg",
        "ema",
        "pma",
        "ultrasound",
    ],
}

LATENCY_THRESHOLDS_MS = {
    "ideal_max": 50.0,
    "acceptable_max": 100.0,
    "disruptive_min": 200.0,
}

VOCABULARY_TIERS = [
    "tier_1_emergency_vowels",
    "tier_2_caregiver_dialogue",
    "tier_3_continuous_speech",
]

EMERGENCY_PHRASES = [
    "NEED WATER",
    "HELP",
]

# Six-dot Braille cell representation.
#
# Dot numbering:
#
#     1 4
#     2 5
#     3 6
#
# Each character is represented by a six-element Boolean list.
# This is a software representation of Braille cells, not a
# validated physical Braille actuator arrangement.

BRAILLE_CELLS = {
    "A": [1, 0, 0, 0, 0, 0],
    "B": [1, 1, 0, 0, 0, 0],
    "C": [1, 0, 0, 1, 0, 0],
    "D": [1, 0, 0, 1, 1, 0],
    "E": [1, 0, 0, 0, 1, 0],
    "F": [1, 1, 0, 1, 0, 0],
    "G": [1, 1, 0, 1, 1, 0],
    "H": [1, 1, 0, 0, 1, 0],
    "I": [0, 1, 0, 1, 0, 0],
    "J": [0, 1, 0, 1, 1, 0],
    "K": [1, 0, 1, 0, 0, 0],
    "L": [1, 1, 1, 0, 0, 0],
    "M": [1, 0, 1, 1, 0, 0],
    "N": [1, 0, 1, 1, 1, 0],
    "O": [1, 0, 1, 0, 1, 0],
    "P": [1, 1, 1, 1, 0, 0],
    "Q": [1, 1, 1, 1, 1, 0],
    "R": [1, 1, 1, 0, 1, 0],
    "S": [0, 1, 1, 1, 0, 0],
    "T": [0, 1, 1, 1, 1, 0],
    "U": [1, 0, 1, 0, 0, 1],
    "V": [1, 1, 1, 0, 0, 1],
    "W": [0, 1, 0, 1, 1, 1],
    "X": [1, 0, 1, 1, 0, 1],
    "Y": [1, 0, 1, 1, 1, 1],
    "Z": [1, 0, 1, 0, 1, 1],
    " ": [0, 0, 0, 0, 0, 0],
}


def _is_number(value):
    """Return True for finite numeric values, excluding Boolean values."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _validate_disorder(disorder):
    """Validate and normalize a speech disorder identifier."""
    if not isinstance(disorder, str):
        raise ValueError("disorder must be a string.")

    normalized = disorder.strip().lower()

    if normalized not in VALID_SENSORS:
        raise ValueError(
            "Unsupported disorder '{}'. Supported disorders: {}.".format(
                disorder,
                ", ".join(sorted(VALID_SENSORS)),
            )
        )

    return normalized


def _validate_sensor(sensor):
    """Validate and normalize a sensor identifier."""
    if not isinstance(sensor, str):
        raise ValueError("sensor must be a string.")

    normalized = sensor.strip().lower()

    all_sensors = {
        sensor_name
        for sensors in VALID_SENSORS.values()
        for sensor_name in sensors
    }

    if normalized not in all_sensors:
        raise ValueError(
            "Unsupported sensor '{}'. Supported sensors: {}.".format(
                sensor,
                ", ".join(sorted(all_sensors)),
            )
        )

    return normalized


def _validate_latency(latency_ms):
    """Validate a non-negative finite pipeline latency."""
    if not _is_number(latency_ms):
        raise ValueError(
            "latency_ms must be a finite numeric value."
        )

    if latency_ms < 0:
        raise ValueError("latency_ms cannot be negative.")

    return float(latency_ms)


def _validate_score(name, score):
    """Validate normalized fatigue or drift scores."""
    if not _is_number(score):
        raise ValueError(
            "{} must be a finite numeric value.".format(name)
        )

    score = float(score)

    if not 0.0 <= score <= 1.0:
        raise ValueError(
            "{} must be between 0.0 and 1.0.".format(name)
        )

    return score


def classify_latency(latency_ms):
    """
    Classify end-to-end feedback latency.

    Categories:
        <= 50.0 ms: ideal_real_time
        > 50.0 and <= 100.0 ms: acceptable_real_time
        > 100.0 and < 200.0 ms: hesitation_warning
        >= 200.0 ms: disruptive_delay_blocked

    The continuous comparisons avoid unclassified floating-point
    gaps between the decimal boundaries in the research requirements.
    """
    latency_ms = _validate_latency(latency_ms)

    if latency_ms <= 50.0:
        return {
            "category": "ideal_real_time",
            "ideal_real_time": True,
            "acceptable_real_time": True,
            "hesitation_warning": False,
            "disruptive_delay_blocked": False,
            "audio_feedback_allowed": True,
            "tactile_fallback_required": False,
        }

    if latency_ms <= 100.0:
        return {
            "category": "acceptable_real_time",
            "ideal_real_time": False,
            "acceptable_real_time": True,
            "hesitation_warning": False,
            "disruptive_delay_blocked": False,
            "audio_feedback_allowed": True,
            "tactile_fallback_required": False,
        }

    if latency_ms < 200.0:
        return {
            "category": "hesitation_warning",
            "ideal_real_time": False,
            "acceptable_real_time": False,
            "hesitation_warning": True,
            "disruptive_delay_blocked": False,
            "audio_feedback_allowed": True,
            "tactile_fallback_required": False,
        }

    return {
        "category": "disruptive_delay_blocked",
        "ideal_real_time": False,
        "acceptable_real_time": False,
        "hesitation_warning": False,
        "disruptive_delay_blocked": True,
        "audio_feedback_allowed": False,
        "tactile_fallback_required": True,
    }


def validate_clinical_session(disorder, sensor, latency_ms):
    """
    Disorder-aware sensor and end-to-end latency guard.

    Validates the disorder-to-sensor combination and evaluates
    the end-to-end pipeline latency.

    An incompatible sensor is a clinical configuration error.
    A disruptive audio delay blocks the audio feedback path and
    requests local tactile fallback.

    This function does not establish clinical suitability or
    validate a real patient's diagnosis.
    """
    disorder = _validate_disorder(disorder)
    sensor = _validate_sensor(sensor)
    latency_ms = _validate_latency(latency_ms)

    valid_sensors = VALID_SENSORS[disorder]
    sensor_compatible = sensor in valid_sensors

    latency = classify_latency(latency_ms)

    if not sensor_compatible:
        session_status = "clinical_sensor_mismatch"
    elif latency["disruptive_delay_blocked"]:
        session_status = "audio_feedback_blocked"
    elif latency["hesitation_warning"]:
        session_status = "latency_warning"
    else:
        session_status = "configuration_valid"

    return {
        "module": "disorder_aware_sensor_latency_guard",
        "disorder": disorder,
        "active_sensor": sensor,
        "valid_sensors": list(valid_sensors),
        "sensor_compatible": sensor_compatible,
        "sensor_validation": (
            "compatible" if sensor_compatible else "incompatible"
        ),
        "pipeline_latency_ms": latency_ms,
        "latency_classification": latency["category"],
        "latency_flags": latency,
        "session_status": session_status,
        "clinical_configuration_valid": sensor_compatible,
        "audio_feedback_allowed": (
            sensor_compatible
            and latency["audio_feedback_allowed"]
        ),
        "tactile_fallback_required": (
            latency["tactile_fallback_required"]
        ),
        "research_disclaimer": RESEARCH_DISCLAIMER,
    }


def encode_braille(message):
    """
    Encode an uppercase alphabetic message into six-dot Braille cells.

    Unsupported characters are rejected rather than silently
    converted into an incorrect tactile representation.
    """
    if not isinstance(message, str):
        raise ValueError("Braille message must be a string.")

    normalized = message.upper()

    cells = []

    for character in normalized:
        if character not in BRAILLE_CELLS:
            raise ValueError(
                "Unsupported Braille character: {!r}".format(character)
            )

        cells.append({
            "character": character,
            "dots": list(BRAILLE_CELLS[character]),
        })

    return {
        "encoding": "six_dot_braille",
        "message": normalized,
        "cell_count": len(cells),
        "cells": cells,
        "hardware_output": False,
    }


def _make_tactile_event(cue_type, pulse_pattern_ms, description):
    """Build a deterministic simulated tactile event."""
    estimated_processing_ms = 1.0

    return {
        "cue": cue_type,
        "pulse_pattern_ms": list(pulse_pattern_ms),
        "description": description,
        "simulated_processing_budget_ms": estimated_processing_ms,
        "target_confirmation_latency_ms": 49.0,
        "under_50ms_target": True,
        "hardware_output": False,
    }


def generate_tactile_biofeedback(
    cue_type=None,
    audio_latency_ms=0.0,
    audio_available=True,
    caregiver_message="HELP",
):
    """
    Generate deterministic simulated tactile feedback.

    Supported cues:
        articulation_onset_pulse
        misalignment_double_tap
        fatigue_rest_cue

    If audio is unavailable or delayed by >= 200 ms:
        - Audio feedback is marked blocked.
        - A local tactile fallback is requested.
        - A six-dot Braille caregiver alert is generated.

    Pulse timings are proposed simulation parameters. They do not
    represent measured actuator response or guarantee physical
    feedback delivery within 50 ms.
    """
    audio_latency_ms = _validate_latency(audio_latency_ms)

    if not isinstance(audio_available, bool):
        raise ValueError("audio_available must be Boolean.")

    if not isinstance(caregiver_message, str):
        raise ValueError("caregiver_message must be a string.")

    valid_cues = {
        "articulation_onset_pulse",
        "misalignment_double_tap",
        "fatigue_rest_cue",
    }

    if cue_type is not None and cue_type not in valid_cues:
        raise ValueError(
            "Unsupported cue_type. Supported cues: {}.".format(
                ", ".join(sorted(valid_cues))
            )
        )

    delayed = audio_latency_ms >= 200.0
    audio_blocked = delayed or not audio_available

    if audio_blocked:
        cue = "articulation_onset_pulse"
    else:
        cue = cue_type or "articulation_onset_pulse"

    patterns = {
        "articulation_onset_pulse": [30],
        "misalignment_double_tap": [20, 40, 20],
        "fatigue_rest_cue": [80, 120, 80],
    }

    descriptions = {
        "articulation_onset_pulse": (
            "Short simulated tactile confirmation of articulation onset."
        ),
        "misalignment_double_tap": (
            "Two simulated tactile taps indicating sensor recalibration."
        ),
        "fatigue_rest_cue": (
            "Longer simulated tactile cue requesting a rest."
        ),
    }

    tactile_event = _make_tactile_event(
        cue,
        patterns[cue],
        descriptions[cue],
    )

    braille_alert = None

    if audio_blocked:
        braille_alert = encode_braille(caregiver_message)

    return {
        "module": "user_in_the_loop_tactile_biofeedback",
        "selected_cue": cue,
        "tactile_event": tactile_event,
        "audio_available": audio_available,
        "audio_latency_ms": audio_latency_ms,
        "audio_feedback_blocked": audio_blocked,
        "local_tactile_fallback_requested": audio_blocked,
        "caregiver_braille_alert": braille_alert,
        "tactile_hardware_connected": False,
        "physical_actuation_performed": False,
        "research_disclaimer": RESEARCH_DISCLAIMER,
    }


def route_incremental_dialogue(
    fatigue_score,
    drift_score=0.0,
    requested_phrase=None,
):
    """
    Route incremental dialogue using fatigue and sensor drift.

    Fatigue policy:
        < 0.50: tier_3_continuous_speech
        0.50 to < 0.80: tier_2_caregiver_dialogue
        >= 0.80: tier_1_emergency_vowels

    Drift policy:
        < 0.30: normal routing
        >= 0.30: recalibration requested and vocabulary capped
                at tier_2_caregiver_dialogue.

    High fatigue takes precedence over the drift cap.

    The tier names describe simulated communication complexity.
    They are not validated clinical speech categories.
    """
    fatigue_score = _validate_score(
        "fatigue_score",
        fatigue_score,
    )

    drift_score = _validate_score(
        "drift_score",
        drift_score,
    )

    if requested_phrase is not None:
        if not isinstance(requested_phrase, str):
            raise ValueError("requested_phrase must be a string.")

        requested_phrase = requested_phrase.strip()

    if fatigue_score >= 0.80:
        selected_tier = "tier_1_emergency_vowels"
        rest_required = True

    elif fatigue_score >= 0.50:
        selected_tier = "tier_2_caregiver_dialogue"
        rest_required = False

    else:
        selected_tier = "tier_3_continuous_speech"
        rest_required = False

    drift_detected = drift_score >= 0.30

    if drift_detected and selected_tier == "tier_3_continuous_speech":
        selected_tier = "tier_2_caregiver_dialogue"

    if selected_tier == "tier_1_emergency_vowels":
        available_phrases = list(EMERGENCY_PHRASES)

    elif selected_tier == "tier_2_caregiver_dialogue":
        available_phrases = [
            "YES",
            "NO",
            "NEED WATER",
            "HELP",
            "I NEED REST",
        ]

    else:
        available_phrases = [
            "continuous_speech_enabled",
            "caregiver_dialogue_enabled",
            "emergency_phrases_enabled",
        ]

    if (
        requested_phrase is not None
        and selected_tier == "tier_1_emergency_vowels"
    ):
        normalized_phrase = requested_phrase.upper()

        if normalized_phrase not in EMERGENCY_PHRASES:
            selected_phrase = None
            phrase_rejected = True
        else:
            selected_phrase = normalized_phrase
            phrase_rejected = False

    elif requested_phrase is not None:
        selected_phrase = requested_phrase
        phrase_rejected = False

    else:
        selected_phrase = (
            EMERGENCY_PHRASES[0]
            if selected_tier == "tier_1_emergency_vowels"
            else None
        )
        phrase_rejected = False

    tactile_cue = (
        "fatigue_rest_cue" if rest_required else None
    )

    if drift_detected:
        tactile_cue = "misalignment_double_tap"

    return {
        "module": "incremental_dialogue_fatigue_router",
        "fatigue_score": fatigue_score,
        "drift_score": drift_score,
        "fatigue_level": (
            "high" if fatigue_score >= 0.80
            else "moderate" if fatigue_score >= 0.50
            else "low"
        ),
        "selected_vocabulary_tier": selected_tier,
        "available_phrases": available_phrases,
        "selected_phrase": selected_phrase,
        "requested_phrase_rejected": phrase_rejected,
        "rest_cue_required": rest_required,
        "sensor_drift_detected": drift_detected,
        "recalibration_required": drift_detected,
        "recommended_tactile_cue": tactile_cue,
        "vocabulary_tiers": list(VOCABULARY_TIERS),
        "research_disclaimer": RESEARCH_DISCLAIMER,
    }


def build_telemetry(
    disorder,
    sensor,
    phrase,
    latency_ms,
    fatigue_score=0.0,
    drift_score=0.0,
    audio_available=True,
):
    """
    Execute the three core modules and assemble JSON telemetry.

    Invalid clinical configurations remain visible in telemetry.
    The incompatible sensor does not silently become compatible.
    """
    session = validate_clinical_session(
        disorder,
        sensor,
        latency_ms,
    )

    router = route_incremental_dialogue(
        fatigue_score,
        drift_score,
        requested_phrase=phrase,
    )

    if not session["clinical_configuration_valid"]:
        cue_type = "misalignment_double_tap"

    elif router["sensor_drift_detected"]:
        cue_type = "misalignment_double_tap"

    elif router["rest_cue_required"]:
        cue_type = "fatigue_rest_cue"

    else:
        cue_type = "articulation_onset_pulse"

    tactile = generate_tactile_biofeedback(
        cue_type=cue_type,
        audio_latency_ms=latency_ms,
        audio_available=audio_available,
    )

    if not session["clinical_configuration_valid"]:
        overall_status = "clinical_sensor_mismatch"

    elif session["latency_classification"] == (
        "disruptive_delay_blocked"
    ):
        overall_status = "audio_blocked_tactile_fallback"

    elif router["rest_cue_required"]:
        overall_status = "fatigue_adaptation_active"

    elif router["sensor_drift_detected"]:
        overall_status = "sensor_recalibration_required"

    elif session["latency_classification"] == "hesitation_warning":
        overall_status = "latency_hesitation_warning"

    else:
        overall_status = "simulation_ready"

    return {
        "project": "clinical-ssi-tactile-biofeedback",
        "version": VERSION,
        "timestamp_unix": round(time.time(), 6),
        "overall_status": overall_status,
        "patient_configuration": {
            "disorder": session["disorder"],
            "sensor": session["active_sensor"],
            "phrase": phrase,
        },
        "clinical_session_validation": session,
        "incremental_dialogue_routing": router,
        "tactile_biofeedback": tactile,
        "research_disclaimer": RESEARCH_DISCLAIMER,
    }


def run_demo():
    """Execute five reproducible clinical simulation scenarios."""
    scenarios = [
        {
            "case": 1,
            "name": "Post-laryngectomy ideal real-time feedback",
            "disorder": "laryngectomy",
            "sensor": "pma",
            "phrase": "HELP",
            "latency_ms": 38.0,
            "fatigue": 0.25,
            "drift": 0.0,
            "audio_available": True,
        },
        {
            "case": 2,
            "name": "Dysarthria high-fatigue emergency routing",
            "disorder": "dysarthria",
            "sensor": "semg",
            "phrase": "NEED WATER",
            "latency_ms": 45.0,
            "fatigue": 0.82,
            "drift": 0.0,
            "audio_available": True,
        },
        {
            "case": 3,
            "name": "Disruptive ASR and TTS delay",
            "disorder": "laryngectomy",
            "sensor": "pma",
            "phrase": "HELP",
            "latency_ms": 235.0,
            "fatigue": 0.25,
            "drift": 0.0,
            "audio_available": True,
        },
        {
            "case": 4,
            "name": "Sensor misalignment and inter-session drift",
            "disorder": "dysarthria",
            "sensor": "semg",
            "phrase": "HELP",
            "latency_ms": 42.0,
            "fatigue": 0.25,
            "drift": 0.45,
            "audio_available": True,
        },
        {
            "case": 5,
            "name": "Incompatible aphasia sensor assignment",
            "disorder": "aphasia",
            "sensor": "ema",
            "phrase": "HELP",
            "latency_ms": 42.0,
            "fatigue": 0.25,
            "drift": 0.0,
            "audio_available": True,
        },
    ]

    reports = []

    for scenario in scenarios:
        start_ns = time.perf_counter_ns()

        report = build_telemetry(
            disorder=scenario["disorder"],
            sensor=scenario["sensor"],
            phrase=scenario["phrase"],
            latency_ms=scenario["latency_ms"],
            fatigue_score=scenario["fatigue"],
            drift_score=scenario["drift"],
            audio_available=scenario["audio_available"],
        )

        elapsed_ns = time.perf_counter_ns() - start_ns

        report["demo_case"] = scenario["case"]
        report["scenario"] = scenario["name"]
        report["compiler_ms"] = round(
            elapsed_ns / 1_000_000.0,
            6,
        )

        reports.append(report)

    return {
        "project": "clinical-ssi-tactile-biofeedback",
        "version": VERSION,
        "mode": "five_case_clinical_simulation",
        "scenario_count": len(reports),
        "reports": reports,
        "research_disclaimer": RESEARCH_DISCLAIMER,
    }


def parse_stdin():
    """
    Read JSON from stdin when piped.

    Expected input:
        {
            "disorder": "laryngectomy",
            "sensor": "pma",
            "phrase": "HELP",
            "latency_ms": 42,
            "fatigue": 0.25,
            "drift": 0.0,
            "audio_available": true
        }
    """
    raw = sys.stdin.read().strip()

    if not raw:
        raise ValueError("stdin did not contain JSON input.")

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Invalid stdin JSON: {}".format(exc)
        ) from exc

    if not isinstance(payload, dict):
        raise ValueError("stdin JSON must contain an object.")

    return payload


def build_parser():
    """Construct the command-line interface."""
    parser = argparse.ArgumentParser(
        description=(
            "Clinical SSI tactile biofeedback research simulator."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run all five clinical simulation scenarios.",
    )

    parser.add_argument(
        "--disorder",
        choices=sorted(VALID_SENSORS),
        default=None,
        help="Speech disorder configuration.",
    )

    parser.add_argument(
        "--sensor",
        default=None,
        help="Active biosignal sensor.",
    )

    parser.add_argument(
        "--phrase",
        default="HELP",
        help="Requested dialogue phrase.",
    )

    parser.add_argument(
        "--latency-ms",
        type=float,
        default=42.0,
        help="End-to-end pipeline latency in milliseconds.",
    )

    parser.add_argument(
        "--fatigue",
        type=float,
        default=0.25,
        help="Normalized fatigue score from 0.0 to 1.0.",
    )

    parser.add_argument(
        "--drift",
        type=float,
        default=0.0,
        help="Normalized inter-session sensor drift score.",
    )

    parser.add_argument(
        "--audio-unavailable",
        action="store_true",
        help="Simulate unavailable audio synthesis.",
    )

    return parser


def main(argv=None):
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.demo:
            output = run_demo()

        elif not sys.stdin.isatty():
            payload = parse_stdin()

            output = build_telemetry(
                disorder=payload.get("disorder", args.disorder),
                sensor=payload.get("sensor", args.sensor),
                phrase=payload.get("phrase", args.phrase),
                latency_ms=payload.get(
                    "latency_ms",
                    args.latency_ms,
                ),
                fatigue_score=payload.get(
                    "fatigue",
                    args.fatigue,
                ),
                drift_score=payload.get(
                    "drift",
                    args.drift,
                ),
                audio_available=payload.get(
                    "audio_available",
                    not args.audio_unavailable,
                ),
            )

        else:
            if args.disorder is None or args.sensor is None:
                parser.error(
                    "--disorder and --sensor are required "
                    "outside demo or stdin mode."
                )

            output = build_telemetry(
                disorder=args.disorder,
                sensor=args.sensor,
                phrase=args.phrase,
                latency_ms=args.latency_ms,
                fatigue_score=args.fatigue,
                drift_score=args.drift,
                audio_available=not args.audio_unavailable,
            )

        print(
            json.dumps(
                output,
                indent=2,
                sort_keys=True,
                allow_nan=False,
            )
        )

        return 0

    except (ValueError, TypeError) as exc:
        error_output = {
            "status": "input_validation_error",
            "error": str(exc),
            "research_disclaimer": RESEARCH_DISCLAIMER,
        }

        print(
            json.dumps(
                error_output,
                indent=2,
                sort_keys=True,
            ),
            file=sys.stderr,
        )

        return 2


if __name__ == "__main__":
    sys.exit(main())
