
# Clinical SSI Tactile Biofeedback

**Research Proof-of-Concept | Python 3.8+ | Zero External Dependencies**

A disorder-aware sensor validation, latency-guarding, incremental dialogue adaptation, and simulated vibrotactile biofeedback framework for Silent Speech Interfaces (SSI).

**Repository:** `clinical-ssi-tactile-biofeedback`

**Author:** Bhawna Ahirwar

**Copyright:** © 2026 Bhawna Ahirwar

---

## 1. Project Overview

Silent Speech Interfaces (SSI) aim to restore communication for individuals who cannot produce intelligible speech through conventional vocal mechanisms.

This project presents a lightweight Python research companion to:

* Gonzalez-Lopez et al., *Silent Speech Interfaces for Speech Restoration: A Review*, IEEE Access, Volume 8, 2020.

The implementation explores three interconnected research challenges:

1. **Clinical compatibility:** Matching the selected biosignal modality to the specified speech disorder.
2. **Real-time interaction:** Preventing disruptive delayed audio feedback and prioritizing local simulated tactile confirmation.
3. **Adaptive communication:** Adjusting vocabulary complexity according to fatigue and inter-session sensor drift.

The project uses deterministic software simulations and produces machine-readable JSON telemetry.

It does not require an external package, database, network connection, or physical hardware.

## 2. Core Architecture

```text
              PATIENT CONFIGURATION
                       |
                       v
             DISORDER-AWARE SENSOR
                  VALIDATION
                       |
                       v
              END-TO-END LATENCY
                    GUARD
                       |
              +--------+--------+
              |                 |
              v                 v
         AUDIO PATH       TACTILE FALLBACK
              |                 |
              |           ARTICULATION PULSE
              |           MISALIGNMENT TAP
              |           FATIGUE REST CUE
              |                 |
              |           CAREGIVER BRAILLE
              |                 |
              +--------+--------+
                       |
                       v
             FATIGUE AND DRIFT
                  ADAPTATION
                       |
                       v
              INCREMENTAL VOCABULARY
                  ROUTING
                       |
                       v
                JSON TELEMETRY
```

## 3. Clinical Sensor Compatibility

The implementation enforces the following disorder-to-sensor mapping supplied for this project.

| Speech disorder | Accepted sensors |
|---|---|
| Aphasia | EEG, ECoG |
| Apraxia | EEG, ECoG |
| Dysarthria | EEG, ECoG, sEMG |
| Laryngectomy | EEG, ECoG, sEMG, EMA, PMA, Ultrasound |

### Sensor validation behavior

The `validate_clinical_session()` function:

* Normalizes disorder and sensor identifiers.
* Checks whether the selected sensor belongs to the configured compatibility list.
* Identifies incompatible configurations.
* Evaluates pipeline latency.
* Determines whether audio feedback should be blocked.
* Requests tactile fallback when the disruptive-delay threshold is reached.

An incompatible sensor produces:

`clinical_sensor_mismatch`

An invalid configuration is never silently accepted.

**Important:** These mappings are implemented as project configuration requirements. Their use in software does not establish individual patient suitability or clinical validation.

## 4. Real-Time Feedback Latency Guard

The implementation uses the following continuous latency classification.

| End-to-end latency | Classification | System behavior |
|---|---|---|
| ≤ 50.0 ms | `ideal_real_time` | Ideal feedback target |
| > 50.0 to 100.0 ms | `acceptable_real_time` | Audio feedback permitted |
| > 100.0 to < 200.0 ms | `hesitation_warning` | Conversational delay warning |
| ≥ 200.0 ms | `disruptive_delay_blocked` | Audio feedback blocked; tactile fallback requested |

### Critical fallback behavior

At 200 ms or greater:

1. The delayed audio feedback path is blocked.
2. The local tactile fallback is requested.
3. An articulation-onset confirmation event is generated.
4. A six-dot Braille caregiver alert is encoded.
5. Structured JSON telemetry records the fallback.

The system does not wait for delayed TTS output before requesting the simulated tactile event.

The 50 ms target is a design requirement, not a measured guarantee of physical haptic response.

## 5. Three Core Modules

### Module 1: Disorder-Aware Sensor & Latency Guard

Function:

`validate_clinical_session()`

Responsibilities:

* Disorder-to-sensor compatibility validation.
* Pipeline latency classification.
* Identification of disruptive audio delay.
* Explicit session configuration status.
* Tactile fallback requirement reporting.

Example:

```python
from clinical_ssi_tactile_biofeedback import (
    validate_clinical_session
)

result = validate_clinical_session(
    disorder="laryngectomy",
    sensor="pma",
    latency_ms=38.0
)

print(result["session_status"])
print(result["latency_classification"])
```

Expected classifications:

```text
configuration_valid
ideal_real_time
```

### Module 2: User-in-the-Loop Vibrotactile Biofeedback

Function:

`generate_tactile_biofeedback()`

Supported tactile cues:

| Cue | Simulated pulse pattern |
|---|---|
| `articulation_onset_pulse` | 30 ms |
| `misalignment_double_tap` | 20 ms, 40 ms interval, 20 ms |
| `fatigue_rest_cue` | 80 ms, 120 ms interval, 80 ms |

These are proposed deterministic pulse-pattern parameters, not experimentally validated stimulation protocols.

The implementation additionally supports:

**Six-dot Braille caregiver alerts**

When audio synthesis is unavailable or the pipeline latency reaches 200 ms, the software generates a Braille cell representation of the configured caregiver message.

Example:

```python
from clinical_ssi_tactile_biofeedback import (
    generate_tactile_biofeedback
)

result = generate_tactile_biofeedback(
    audio_latency_ms=235.0,
    audio_available=True,
    caregiver_message="HELP"
)

print(result["selected_cue"])
print(result["audio_feedback_blocked"])
print(result["caregiver_braille_alert"])
```

The caregiver alert is represented as individual six-dot cells using standard Braille dot numbering.

No physical Braille display or tactile actuator is controlled.

### Module 3: Incremental Vocabulary & Fatigue Adaptation

Function:

`route_incremental_dialogue()`

Fatigue routing:

| Fatigue score | Selected vocabulary tier |
|---|---|
| 0.00–0.49 | `tier_3_continuous_speech` |
| 0.50–0.79 | `tier_2_caregiver_dialogue` |
| 0.80–1.00 | `tier_1_emergency_vowels` |

High fatigue activates:

* Reduced communication complexity.
* Emergency phrase availability.
* A rest cue.

Emergency phrases:

```text
NEED WATER
HELP
```

### Inter-session sensor drift

The normalized drift score ranges from 0.0 to 1.0.

| Drift score | Behavior |
|---|---|
| < 0.30 | Normal drift monitoring |
| ≥ 0.30 | Recalibration requested |

When drift reaches 0.30, continuous-speech routing is capped at caregiver dialogue, unless high fatigue already requires emergency routing.

The misalignment double-tap is selected as the recalibration cue.

This is a deterministic adaptation policy for research simulation, not an established clinical fatigue or drift threshold.

## 6. Installation

No installation dependencies are required.

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/clinical-ssi-tactile-biofeedback.git

cd clinical-ssi-tactile-biofeedback
```

Verify Python:

```bash
python --version
```

Required version:

```text
Python 3.8 or higher
```

No `pip install` command is necessary.

## 7. Command-Line Interface

### A. Run all five clinical simulation scenarios

```bash
python clinical_ssi_tactile_biofeedback.py --demo
```

The demo produces five structured JSON reports.

| Case | Scenario | Expected result |
|---|---|---|
| 1 | Laryngectomy + PMA + 38 ms | Ideal real-time and onset pulse |
| 2 | Dysarthria + sEMG + 0.82 fatigue | Emergency vocabulary and rest cue |
| 3 | 235 ms ASR/TTS delay | Audio blocked, tactile fallback and Braille alert |
| 4 | Drift score 0.45 | Recalibration double-tap |
| 5 | Aphasia + EMA | Clinical sensor mismatch |

Each report includes `compiler_ms`, representing measured Python execution time for generating that simulation report.

It is not a measurement of compilation time, end-to-end hardware latency, or tactile actuator response.

### B. Run a custom clinical simulation

```bash
python clinical_ssi_tactile_biofeedback.py \
    --disorder laryngectomy \
    --sensor pma \
    --phrase "HELP" \
    --latency-ms 42 \
    --fatigue 0.25
```

### C. Simulate high fatigue

```bash
python clinical_ssi_tactile_biofeedback.py \
    --disorder dysarthria \
    --sensor semg \
    --phrase "NEED WATER" \
    --latency-ms 45 \
    --fatigue 0.82
```

Expected vocabulary tier:

```text
tier_1_emergency_vowels
```

### D. Simulate disruptive audio latency

```bash
python clinical_ssi_tactile_biofeedback.py \
    --disorder laryngectomy \
    --sensor pma \
    --phrase "HELP" \
    --latency-ms 235 \
    --fatigue 0.25
```

Expected behavior:

```text
disruptive_delay_blocked
audio_feedback_blocked = true
local_tactile_fallback_requested = true
```

### E. Simulate sensor drift

```bash
python clinical_ssi_tactile_biofeedback.py \
    --disorder dysarthria \
    --sensor semg \
    --phrase "HELP" \
    --latency-ms 42 \
    --fatigue 0.25 \
    --drift 0.45
```

Expected tactile cue:

```text
misalignment_double_tap
```

### F. Simulate unavailable audio

```bash
python clinical_ssi_tactile_biofeedback.py \
    --disorder laryngectomy \
    --sensor pma \
    --phrase "HELP" \
    --latency-ms 42 \
    --audio-unavailable
```

Expected behavior:

* Audio marked unavailable.
* Local tactile fallback requested.
* Caregiver Braille alert generated.

## 8. Stdin JSON Support

The program supports piped JSON input.

Example:

```bash
echo '{"disorder":"laryngectomy","sensor":"pma","phrase":"HELP","latency_ms":42,"fatigue":0.25,"drift":0.0}' | python clinical_ssi_tactile_biofeedback.py
```

Example JSON payload:

```json
{
  "disorder": "laryngectomy",
  "sensor": "pma",
  "phrase": "HELP",
  "latency_ms": 42,
  "fatigue": 0.25,
  "drift": 0.0,
  "audio_available": true
}
```

Supported fields:

| Field | Type | Description |
|---|---|---|
| `disorder` | String | Configured speech disorder |
| `sensor` | String | Active biosignal modality |
| `phrase` | String | Requested communication phrase |
| `latency_ms` | Number | Pipeline latency |
| `fatigue` | Number | Normalized fatigue |
| `drift` | Number | Normalized sensor drift |
| `audio_available` | Boolean | Audio synthesis availability |

## 9. Sample JSON Output

Example: Case 3, disruptive 235 ms latency.

```json
{
  "project": "clinical-ssi-tactile-biofeedback",
  "version": "1.0.0",
  "overall_status": "audio_blocked_tactile_fallback",
  "patient_configuration": {
    "disorder": "laryngectomy",
    "sensor": "pma",
    "phrase": "HELP"
  },
  "clinical_session_validation": {
    "sensor_compatible": true,
    "sensor_validation": "compatible",
    "pipeline_latency_ms": 235.0,
    "latency_classification": "disruptive_delay_blocked",
    "audio_feedback_allowed": false,
    "tactile_fallback_required": true,
    "session_status": "audio_feedback_blocked"
  },
  "tactile_biofeedback": {
    "selected_cue": "articulation_onset_pulse",
    "audio_feedback_blocked": true,
    "local_tactile_fallback_requested": true,
    "caregiver_braille_alert": {
      "encoding": "six_dot_braille",
      "message": "HELP",
      "cell_count": 4,
      "hardware_output": false
    },
    "tactile_hardware_connected": false,
    "physical_actuation_performed": false
  },
  "research_disclaimer": "For research and simulation prototyping only; not certified for clinical or diagnostic use."
}
```

The actual program also outputs timestamps, latency flags, routing information, Braille cell contents, and simulation execution timing.

`compiler_ms` values are runtime-dependent and will differ between executions.

## 10. Python API

The project exposes the following main functions:

| Function | Purpose |
|---|---|
| `validate_clinical_session()` | Sensor compatibility and latency validation |
| `classify_latency()` | Pipeline latency classification |
| `generate_tactile_biofeedback()` | Deterministic tactile cue simulation |
| `encode_braille()` | Six-dot Braille message encoding |
| `route_incremental_dialogue()` | Fatigue and drift adaptation |
| `build_telemetry()` | Complete simulation telemetry |
| `run_demo()` | Five reproducible simulation scenarios |

Example importing the complete telemetry builder:

```python
from clinical_ssi_tactile_biofeedback import build_telemetry

report = build_telemetry(
    disorder="laryngectomy",
    sensor="pma",
    phrase="HELP",
    latency_ms=42.0,
    fatigue_score=0.25,
    drift_score=0.0,
    audio_available=True
)

print(report["overall_status"])
```

## 11. Paper Section Mapping

The following table maps the requested research concepts to the implementation.

| Research reference supplied for this project | Implementation |
|---|---|
| Table 1, Page 3 | Disorder-to-sensor compatibility configuration |
| Section III-C, Page 8 | Real-time feedback latency guard |
| Section V, Page 16 | Simulated tactile confirmation |
| Section V-C, Page 18 | User-in-the-loop tactile feedback and adaptive communication |
| Section V-F, Page 19 | Fatigue-aware incremental vocabulary routing |

### Research contribution

This project explores a combined software architecture for:

* Disorder-aware sensor configuration.
* Low-latency feedback decision-making.
* Audio-independent tactile fallback.
* Caregiver-oriented Braille alert encoding.
* Fatigue-aware communication simplification.
* Inter-session drift monitoring.

These are implementation mappings to the research topics, not claims that the original paper specifies this exact software architecture, all numerical adaptation policies, or a validated clinical protocol.

## 12. Clinical Safety and Limitations

**Research Disclaimer**

"For research and simulation prototyping only; not certified for clinical or diagnostic use."

This project is not:

* A medical device.
* A diagnostic instrument.
* A speech-restoration treatment.
* A validated SSI decoder.
* A clinical fatigue measurement system.
* A physical vibrotactile controller.
* A validated Braille communication device.

### Hardware limitations

The current implementation does not:

1. Acquire EEG, ECoG, sEMG, EMA, PMA, or ultrasound signals.
2. Perform ASR or speech synthesis.
3. Communicate with Bluetooth or USB actuators.
4. Measure physical haptic onset latency.
5. Validate actual patient perception of tactile cues.
6. Provide emergency-service communication.

The 49 ms confirmation target is a simulated design target only. Real-world timing must be measured on the intended hardware, including scheduling, communication, actuator response, and end-to-end delivery.

### Clinical validation requirements

Before any clinical application, further work would be necessary:

* Clinical and ethics review.
* Human-subject usability and accessibility studies.
* Hardware-in-the-loop latency measurements.
* Sensor-specific signal validation.
* Tactile perception and comfort evaluation.
* Fatigue and sensor-drift threshold validation.
* Caregiver alert usability evaluation.
* Risk management and applicable medical-device regulatory assessment.

## 13. Technical Design Principles

* Python 3.8+ compatibility.
* Standard-library-only implementation.
* Deterministic simulation logic.
* Explicit input validation.
* Structured JSON telemetry.
* No external network calls.
* No mandatory persistent file writes.
* Reproducible five-scenario demonstration.
* Clear separation between simulated and physical hardware behavior.

## 14. License

MIT License.

Copyright (c) 2026 Bhawna Ahirwar.

See the `LICENSE` file in the project root.

## 15. Reference

Gonzalez-Lopez, J. A., et al. (2020).

*Silent Speech Interfaces for Speech Restoration: A Review.*

IEEE Access, Volume 8.

University of Granada.

---

**Project:** `clinical-ssi-tactile-biofeedback`

**Author:** Bhawna Ahirwar

**Purpose:** Research prototyping of disorder-aware, latency-sensitive, adaptive tactile biofeedback for Silent Speech Interfaces.
