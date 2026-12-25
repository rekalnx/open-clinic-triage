"""
open-clinic-triage :: Core Clinical & Emergency Triage Engine
Implements standardized international triage protocols:
1. START (Simple Triage and Rapid Treatment) - Disaster & Mass Casualty Adult Protocol
2. JumpSTART - Pediatric Mass Casualty Protocol
3. ESI (Emergency Severity Index) - 5-level acuity scoring
4. Vital Signs Acuity Assessment (NEWS2 / Pediatric Early Warning)
"""

from typing import Dict, Any, List, Optional
from enum import Enum

class TriageColor(str, Enum):
    RED = "RED (IMMEDIATE / ACUTE)"
    YELLOW = "YELLOW (DELAYED / URGENT)"
    GREEN = "GREEN (MINOR / MINIMAL)"
    BLACK = "BLACK (DECEASED / EXPECTANT)"

class ESIAcuity(int, Enum):
    LEVEL_1 = 1  # Resuscitation: Immediate life-saving intervention needed
    LEVEL_2 = 2  # Emergent: High risk, confused, severe pain, vitals in danger zone
    LEVEL_3 = 3  # Urgent: Stable, requires two or more resources
    LEVEL_4 = 4  # Less Urgent: Stable, requires one resource
    LEVEL_5 = 5  # Non-Urgent: Stable, requires no resources

class TriageEngine:
    """Standardized deterministic triage algorithms for field clinics & offline triage."""

    @staticmethod
    def start_triage(
        can_walk: bool,
        breathing: bool,
        respiratory_rate: Optional[int],
        radial_pulse_present: Optional[bool],
        capillary_refill_seconds: Optional[float],
        follows_commands: Optional[bool],
        airway_repositioned: bool = False
    ) -> Dict[str, Any]:
        """
        Executes adult START (Simple Triage and Rapid Treatment) algorithm.
        Standard protocol used by disaster responders worldwide.

        Set ``airway_repositioned`` when the patient was not breathing and the
        airway was opened by hand (head-tilt chin-lift). ``breathing`` is then
        the state after that: True means breathing resumed (RED), False means
        it did not (BLACK).

        Pass None for a sign that was not checked. One RED sign is enough for
        RED, but YELLOW needs every check: without it, ValueError is raised.
        """
        trace = []

        # Step 1: Ambulatory status
        if can_walk:
            trace.append("Patient is ambulatory (can walk).")
            return {
                "color": TriageColor.GREEN.value,
                "priority_code": 3,
                "category": "Minor",
                "action": "Direct to minor treatment area; reassess periodically.",
                "trace": trace
            }

        trace.append("Patient is non-ambulatory.")

        # Step 2: Respiration check
        if not breathing:
            if not airway_repositioned:
                trace.append("Patient not breathing initially. Reposition airway.")
                return {
                    "color": TriageColor.RED.value,
                    "priority_code": 1,
                    "category": "Immediate",
                    "action": "Immediate airway intervention required: perform head-tilt chin-lift or jaw-thrust.",
                    "trace": trace
                }
            else:
                trace.append("Airway repositioned; patient still not breathing.")
                return {
                    "color": TriageColor.BLACK.value,
                    "priority_code": 4,
                    "category": "Expectant / Deceased",
                    "action": "Provide comfort measures if palliative; prioritize salvageable victims in mass casualty.",
                    "trace": trace
                }

        if airway_repositioned:
            # RED whatever the other vitals are, so they are not looked at here.
            trace.append("Patient was not breathing until the airway was repositioned; breathing resumed.")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Keep the airway open and watch breathing continuously; high risk of the airway blocking again.",
                "trace": trace
            }

        if respiratory_rate is None:
            trace.append("Patient is breathing; respiratory rate not checked.")
        else:
            trace.append(f"Patient is breathing at {respiratory_rate} breaths/min.")
        if respiratory_rate is not None and (respiratory_rate > 30 or respiratory_rate < 10):
            trace.append(f"Abnormal respiration rate: {respiratory_rate} bpm (outside 10-30 range).")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Immediate airway & oxygenation support needed.",
                "trace": trace
            }

        # Step 3: Perfusion check (Radial pulse / Capillary refill)
        perfusion_problems = []
        if radial_pulse_present is not None and not radial_pulse_present:
            perfusion_problems.append("Radial pulse missing")
        if capillary_refill_seconds is not None and capillary_refill_seconds > 2.0:
            perfusion_problems.append(f"Cap refill {capillary_refill_seconds}s (>2s)")
        if perfusion_problems:
            trace.append("Compromised perfusion: " + ", ".join(perfusion_problems) + ".")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Control major hemorrhages, elevate lower extremities, evaluate for hemorrhagic shock.",
                "trace": trace
            }

        if radial_pulse_present is None or capillary_refill_seconds is None:
            trace.append("Perfusion not fully checked.")
        else:
            trace.append("Perfusion intact (radial pulse present, cap refill <= 2s).")

        # Step 4: Mental status (Follows simple commands)
        if follows_commands is not None and not follows_commands:
            trace.append("Altered mental status: Cannot follow simple commands.")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Monitor neurological status, protect airway, position safely.",
                "trace": trace
            }

        if None in (respiratory_rate, radial_pulse_present, capillary_refill_seconds, follows_commands):
            raise ValueError("RED cannot be ruled out: not every sign was checked")

        trace.append("Mental status intact: Can follow simple commands.")
        return {
            "color": TriageColor.YELLOW.value,
            "priority_code": 2,
            "category": "Delayed",
            "action": "Significant injury requiring hospital care; stable for delayed transport under monitoring.",
            "trace": trace
        }

    @staticmethod
    def pediatric_jumpstart(
        can_walk: bool,
        breathing: bool,
        respiratory_rate: int,
        pulse_present: bool,
        avpu: str,  # "Alert", "Verbal", "Pain", "Unresponsive"
        rescue_breaths_given: bool = False
    ) -> Dict[str, Any]:
        """
        Executes JumpSTART Pediatric Triage algorithm for patients under 8 years.
        Accounts for pediatric apnea physiology and respiratory-driven arrest.
        """
        trace = []

        if can_walk:
            trace.append("Child is ambulatory.")
            return {
                "color": TriageColor.GREEN.value,
                "priority_code": 3,
                "category": "Minor",
                "action": "Secondary triage with caregiver; evaluate for non-obvious pediatric trauma.",
                "trace": trace
            }

        if not breathing:
            if not pulse_present:
                trace.append("Apneic with no peripheral pulse.")
                return {
                    "color": TriageColor.BLACK.value,
                    "priority_code": 4,
                    "category": "Deceased",
                    "action": "No respiratory or circulatory effort.",
                    "trace": trace
                }
            elif not rescue_breaths_given:
                trace.append("Apneic with palpable pulse: Give 5 rescue ventilations.")
                return {
                    "color": TriageColor.RED.value,
                    "priority_code": 1,
                    "category": "Immediate",
                    "action": "Deliver 5 rescue ventilations immediately; re-evaluate respiratory drive.",
                    "trace": trace
                }
            else:
                trace.append("Persistent apnea after rescue ventilations.")
                return {
                    "color": TriageColor.BLACK.value,
                    "priority_code": 4,
                    "category": "Deceased",
                    "action": "Unresponsive to rescue ventilation in mass casualty setting.",
                    "trace": trace
                }

        if respiratory_rate < 15 or respiratory_rate > 45:
            trace.append(f"Abnormal pediatric respiration: {respiratory_rate} bpm (Normal: 15-45).")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Immediate pediatric respiratory intervention and oxygenation.",
                "trace": trace
            }

        if not pulse_present:
            trace.append("No peripheral pulse detected.")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Severe pediatric shock protocol.",
                "trace": trace
            }

        avpu_upper = avpu.upper()
        if avpu_upper in ["PAIN", "UNRESPONSIVE", "P", "U"]:
            trace.append(f"Altered pediatric neurological status: AVPU={avpu_upper}.")
            return {
                "color": TriageColor.RED.value,
                "priority_code": 1,
                "category": "Immediate",
                "action": "Immediate neurological evaluation, maintain cervical spine precautions if trauma.",
                "trace": trace
            }

        trace.append(f"Pediatric patient alert/responsive to verbal with stable vitals.")
        return {
            "color": TriageColor.YELLOW.value,
            "priority_code": 2,
            "category": "Delayed",
            "action": "Urgent pediatric assessment; stable for prioritized queue.",
            "trace": trace
        }

    @staticmethod
    def evaluate_vitals(
        heart_rate: int,
        systolic_bp: int,
        diastolic_bp: int,
        respiratory_rate: int,
        spo2_percent: float,
        temperature_c: float
    ) -> Dict[str, Any]:
        """Evaluates vital signs against emergency thresholds (derived from NEWS2)."""
        warnings = []
        critical_flags = []

        # Heart Rate
        if heart_rate < 40:
            critical_flags.append(f"Severe Bradycardia (HR: {heart_rate} bpm < 40)")
        elif heart_rate < 50:
            warnings.append(f"Bradycardia (HR: {heart_rate} bpm)")
        elif heart_rate > 130:
            critical_flags.append(f"Severe Tachycardia (HR: {heart_rate} bpm > 130)")
        elif heart_rate > 100:
            warnings.append(f"Tachycardia (HR: {heart_rate} bpm)")

        # Blood Pressure
        if systolic_bp < 90:
            critical_flags.append(f"Hypotension / Shock indicator (Systolic BP: {systolic_bp} mmHg < 90)")
        elif systolic_bp > 180:
            critical_flags.append(f"Hypertensive Crisis alert (Systolic BP: {systolic_bp} mmHg > 180)")

        # SpO2
        if spo2_percent < 90.0:
            critical_flags.append(f"Critical Hypoxemia (SpO2: {spo2_percent}% < 90%)")
        elif spo2_percent < 95.0:
            warnings.append(f"Mild Hypoxemia (SpO2: {spo2_percent}%)")

        # Temperature
        if temperature_c < 35.0:
            critical_flags.append(f"Hypothermia (Temp: {temperature_c}°C < 35°C)")
        elif temperature_c >= 39.5:
            critical_flags.append(f"Hyperpyrexia / High Fever (Temp: {temperature_c}°C >= 39.5°C)")
        elif temperature_c >= 38.0:
            warnings.append(f"Fever (Temp: {temperature_c}°C)")

        acuity = "CRITICAL" if critical_flags else ("MODERATE_RISK" if warnings else "STABLE")

        return {
            "acuity_tier": acuity,
            "critical_flags": critical_flags,
            "warnings": warnings,
            "requires_immediate_doctor": len(critical_flags) > 0
        }
