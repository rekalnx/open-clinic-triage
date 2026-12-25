"""Comprehensive Unit Tests for open-clinic-triage."""
import unittest
import os
import sys
import json
import subprocess

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from core.triage_engine import TriageEngine, TriageColor

class TestTriageEngine(unittest.TestCase):

    def test_adult_start_ambulatory_green(self):
        res = TriageEngine.start_triage(
            can_walk=True, breathing=True, respiratory_rate=18,
            radial_pulse_present=True, capillary_refill_seconds=1.2, follows_commands=True
        )
        self.assertIn("GREEN", res["color"])
        self.assertEqual(res["priority_code"], 3)

    def test_adult_start_apnea_deceased_black(self):
        res = TriageEngine.start_triage(
            can_walk=False, breathing=False, respiratory_rate=0,
            radial_pulse_present=False, capillary_refill_seconds=5.0,
            follows_commands=False, airway_repositioned=True
        )
        self.assertIn("BLACK", res["color"])
        self.assertEqual(res["priority_code"], 4)

    def test_adult_start_breathing_resumes_after_repositioning_red(self):
        # Normal vitals must not turn this into YELLOW.
        res = TriageEngine.start_triage(
            can_walk=False, breathing=True, respiratory_rate=20,
            radial_pulse_present=True, capillary_refill_seconds=1.0,
            follows_commands=True, airway_repositioned=True
        )
        self.assertIn("RED", res["color"])
        self.assertEqual(res["priority_code"], 1)
        self.assertIn("breathing resumed", " ".join(res["trace"]))
        self.assertNotIn("20 breaths/min", " ".join(res["trace"]))

    def test_adult_start_tachypnea_red(self):
        res = TriageEngine.start_triage(
            can_walk=False, breathing=True, respiratory_rate=36,
            radial_pulse_present=True, capillary_refill_seconds=1.5, follows_commands=True
        )
        self.assertIn("RED", res["color"])
        self.assertEqual(res["priority_code"], 1)

    def test_adult_start_impaired_perfusion_red(self):
        res = TriageEngine.start_triage(
            can_walk=False, breathing=True, respiratory_rate=22,
            radial_pulse_present=False, capillary_refill_seconds=3.5, follows_commands=True
        )
        self.assertIn("RED", res["color"])
        self.assertEqual(res["priority_code"], 1)

    def test_adult_start_unknown_refill_is_not_normal(self):
        with self.assertRaises(ValueError):
            TriageEngine.start_triage(
                can_walk=False, breathing=True, respiratory_rate=20,
                radial_pulse_present=True, capillary_refill_seconds=None, follows_commands=True
            )

    def test_adult_start_altered_mental_red(self):
        res = TriageEngine.start_triage(
            can_walk=False, breathing=True, respiratory_rate=20,
            radial_pulse_present=True, capillary_refill_seconds=1.5, follows_commands=False
        )
        self.assertIn("RED", res["color"])
        self.assertEqual(res["priority_code"], 1)

    def test_adult_start_stable_yellow(self):
        res = TriageEngine.start_triage(
            can_walk=False, breathing=True, respiratory_rate=20,
            radial_pulse_present=True, capillary_refill_seconds=1.5, follows_commands=True
        )
        self.assertIn("YELLOW", res["color"])
        self.assertEqual(res["priority_code"], 2)

    def test_jumpstart_pediatric(self):
        # Ambulatory
        res_walk = TriageEngine.pediatric_jumpstart(True, True, 25, True, "Alert")
        self.assertIn("GREEN", res_walk["color"])

        # Severe respiratory distress
        res_fast = TriageEngine.pediatric_jumpstart(False, True, 52, True, "Alert")
        self.assertIn("RED", res_fast["color"])

        # Unresponsive
        res_unresp = TriageEngine.pediatric_jumpstart(False, True, 28, True, "Unresponsive")
        self.assertIn("RED", res_unresp["color"])

        # Stable
        res_stable = TriageEngine.pediatric_jumpstart(False, True, 26, True, "Alert")
        self.assertIn("YELLOW", res_stable["color"])

    def test_evaluate_vitals(self):
        # Stable
        res_ok = TriageEngine.evaluate_vitals(72, 120, 80, 16, 98.0, 36.8)
        self.assertEqual(res_ok["acuity_tier"], "STABLE")

        # Critical: severe shock
        res_crit = TriageEngine.evaluate_vitals(140, 75, 45, 34, 86.0, 39.8)
        self.assertEqual(res_crit["acuity_tier"], "CRITICAL")
        self.assertTrue(res_crit["requires_immediate_doctor"])

    def test_knowledge_base_schemas(self):
        kb_dir = os.path.join(BASE_DIR, "knowledge_base")
        
        # Check medicines
        with open(os.path.join(kb_dir, "who_essential_medicines.json")) as f:
            meds = json.load(f)
            self.assertIn("medicines", meds)
            self.assertGreater(len(meds["medicines"]), 0)
            first_m = meds["medicines"][0]
            self.assertIn("generic_name", first_m)
            self.assertIn("adult_standard_dose", first_m)

        # Check first aid
        with open(os.path.join(kb_dir, "first_aid_protocols.json")) as f:
            fa = json.load(f)
            self.assertIn("protocols", fa)
            self.assertGreater(len(fa["protocols"]), 0)

        # Check decision trees
        with open(os.path.join(kb_dir, "symptom_decision_trees.json")) as f:
            trees = json.load(f)
            self.assertIn("decision_trees", trees)
            self.assertGreater(len(trees["decision_trees"]), 0)

class TestFieldCLI(unittest.TestCase):
    """Runs cli/field_triage.py the way a field worker does."""

    def run_cli(self, *args, answers=(), status=0):
        done = subprocess.run(
            [sys.executable, os.path.join(BASE_DIR, "cli", "field_triage.py"), *args],
            input="".join(a + "\n" for a in answers), stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, universal_newlines=True, timeout=30
        )
        self.assertEqual(done.returncode, status, done.stdout)
        return done.stdout

    def test_interactive_breathing_resumes_after_repositioning_red(self):
        out = self.run_cli("interactive", answers=["n", "n", "y"])
        self.assertIn("RED (IMMEDIATE", out)
        self.assertIn("breathing resumed", out)

    def test_interactive_still_not_breathing_black(self):
        out = self.run_cli("interactive", answers=["n", "n", "n"])
        self.assertIn("BLACK (DECEASED", out)

    def test_interactive_unclear_answer_is_asked_again(self):
        # "ya" is Indonesian for yes. It used to count as "no" and end in BLACK.
        self.assertIn("GREEN (MINOR", self.run_cli("interactive", answers=["ya"]))
        out = self.run_cli("interactive", answers=["", "yse", "y"])
        self.assertEqual(out.count("Please answer y or n."), 2)
        self.assertIn("GREEN (MINOR", out)

    def test_interactive_missing_number_is_asked_again(self):
        # A blank rate used to be read as 20 breaths/min.
        out = self.run_cli("interactive", answers=["n", "y", "", "abc", "-4", "34.5", "34"])
        self.assertEqual(out.count("Please enter a whole number"), 4)
        self.assertIn("RED (IMMEDIATE", out)
        self.assertIn("34 breaths/min", out)

    def test_interactive_slow_capillary_refill_with_pulse_red(self):
        out = self.run_cli("interactive", answers=["n", "y", "20", "y", "4"])
        self.assertIn("RED (IMMEDIATE", out)
        self.assertIn("Compromised perfusion: Cap refill 4.0s (>2s).", out)

    def test_interactive_no_pulse_red_at_once(self):
        out = self.run_cli("interactive", answers=["n", "y", "20", "n"])
        self.assertIn("RED (IMMEDIATE", out)
        self.assertIn("Compromised perfusion: Radial pulse missing.", out)

    def test_interactive_stable_patient_yellow(self):
        out = self.run_cli("interactive", answers=["n", "y", "20", "y", "1.5", "y"])
        self.assertIn("YELLOW (DELAYED", out)

    def test_interactive_capillary_refill_rejects_nan(self):
        out = self.run_cli("interactive", answers=["n", "y", "20", "y", "nan", "inf", "2,5"])
        self.assertEqual(out.count("Please enter a number"), 2)
        self.assertIn("Cap refill 2.5s", out)

    def test_triage_command_never_guesses_a_vital_sign(self):
        normal = ["--rr", "20", "--pulse", "--cap", "1.5", "--follows-commands"]
        self.assertIn("YELLOW (DELAYED", self.run_cli("triage", *normal))
        for left_out in (normal[2:], normal[:2] + normal[3:], normal[:3] + normal[5:], normal[:5], []):
            out = self.run_cli("triage", *left_out, status=2)
            self.assertIn("RED cannot be ruled out yet", out)
            self.assertNotIn("VERDICT", out)
        for bad in ("nan", "inf", "-1", "fast"):
            self.assertNotIn("VERDICT", self.run_cli("triage", *normal, "--cap=" + bad, status=2))
            self.assertNotIn("VERDICT", self.run_cli("triage", *normal, "--rr=" + bad, status=2))

    def test_triage_command_one_red_sign_is_enough(self):
        for sign, reason in ((["--no-pulse"], "Radial pulse missing."), (["--cap", "2.5"], "Cap refill 2.5s"),
                             (["--confused"], "Cannot follow"), (["--rr", "36"], "36 breaths/min")):
            out = self.run_cli("triage", *sign)
            self.assertIn("RED (IMMEDIATE", out)
            self.assertIn(reason, out)
            self.assertNotIn("intact", out)
            self.assertNotIn("None", out)
        self.assertIn("GREEN (MINOR", self.run_cli("triage", "--walk"))

    def test_triage_command_airway_repositioned(self):
        self.assertIn("RED (IMMEDIATE", self.run_cli("triage", "--airway-repositioned"))
        self.assertIn("BLACK (DECEASED", self.run_cli("triage", "--airway-repositioned", "--no-breath"))
        self.assertIn("RED (IMMEDIATE", self.run_cli("triage", "--no-breath"))

if __name__ == "__main__":
    unittest.main()
