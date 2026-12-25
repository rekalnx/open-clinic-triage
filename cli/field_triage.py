#!/usr/bin/env python3
"""
open-clinic-triage :: Field Triage & Emergency Clinical CLI
Zero internet dependencies. Fast terminal triage evaluator for disaster medics and rural clinics.
"""

import sys
import os
import json
import argparse

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

from core.triage_engine import TriageEngine, TriageColor

KB_DIR = os.path.join(BASE_DIR, "knowledge_base")

def load_json(filename: str):
    path = os.path.join(KB_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def ask_yes_no(prompt: str) -> bool:
    """Ask until the answer is clearly yes or no; a typo must never count as "no"."""
    while True:
        answer = input(prompt).strip().lower()
        if answer in ("y", "yes", "ya"):
            return True
        if answer in ("n", "no", "tidak"):
            return False
        print("    Please answer y or n.")

def breaths(text: str) -> int:
    """A respiratory rate as typed. Raises ValueError if it cannot be used."""
    value = int(text.strip())
    if value < 0:
        raise ValueError(text)
    return value

def seconds(text: str) -> float:
    """A time in seconds as typed, 2.5 or 2,5. Raises ValueError if it cannot be used."""
    value = float(text.strip().replace(",", "."))
    if not 0 <= value < float("inf"):
        raise ValueError(text)
    return value

def ask_number(prompt: str, convert, hint: str):
    """Ask until the answer is a usable number; a missing vital sign is never guessed."""
    while True:
        try:
            return convert(input(prompt))
        except ValueError:
            print(f"    Please enter {hint}.")

def run_interactive_start():
    print("\n=======================================================")
    print("  OPEN-CLINIC-TRIAGE :: ADULT START DISASTER TRIAGE")
    print("=======================================================")
    
    if ask_yes_no("[1] Can the patient walk? (y/n): "):
        res = TriageEngine.start_triage(True, True, 20, True, 1.0, True)
        print_result(res)
        return

    if not ask_yes_no("[2] Is the patient breathing spontaneously? (y/n): "):
        resumed = ask_yes_no("    -> Reposition airway (head-tilt chin-lift). Breathing now? (y/n): ")
        # No other vitals have been taken yet, and the engine does not use them here.
        res = TriageEngine.start_triage(
            can_walk=False, breathing=resumed, respiratory_rate=0,
            radial_pulse_present=False, capillary_refill_seconds=0.0,
            follows_commands=False, airway_repositioned=True
        )
        print_result(res)
        return

    rr = ask_number("[3] Enter respiratory rate (breaths per minute): ", breaths, "a whole number, for example 18")
    if rr > 30 or rr < 10:
        res = TriageEngine.start_triage(False, True, rr, True, 1.0, True)
        print_result(res)
        return

    pulse = ask_yes_no("[4] Is the radial pulse present? (y/n): ")

    # Without a pulse the result is already RED, so do not make them wait for a number.
    cap_refill = None
    if pulse:
        cap_refill = ask_number("    -> Capillary refill time in seconds: ", seconds, "a number, for example 1.5")

    if not pulse or cap_refill > 2.0:
        res = TriageEngine.start_triage(False, True, rr, pulse, cap_refill, True)
        print_result(res)
        return

    follows_cmd = ask_yes_no("[5] Can the patient follow simple commands? (e.g. 'squeeze my hand') (y/n): ")

    res = TriageEngine.start_triage(False, True, rr, pulse, cap_refill, follows_cmd)
    print_result(res)

def print_result(res):
    print("\n---------------- TRIAGE VERDICT ----------------")
    color = res["color"]
    if "RED" in color:
        print(f"\033[91;1m[!!!] {color}\033[0m")
    elif "YELLOW" in color:
        print(f"\033[93;1m[!] {color}\033[0m")
    elif "GREEN" in color:
        print(f"\033[92;1m[+] {color}\033[0m")
    else:
        print(f"\033[90;1m[x] {color}\033[0m")
    print(f"Category: {res['category']} (Priority: {res['priority_code']})")
    print(f"Action: {res['action']}")
    print("\nDecision Trace:")
    for t in res.get("trace", []):
        print(f" - {t}")
    print("------------------------------------------------\n")

def query_drug(keyword: str):
    data = load_json("who_essential_medicines.json")
    meds = data.get("medicines", [])
    results = [m for m in meds if keyword.lower() in m["generic_name"].lower() or keyword.lower() in m["indications"].lower()]
    
    print(f"\n[+] WHO Essential Medicines Query: '{keyword}' ({len(results)} matches)\n")
    for m in results:
        print(f"Generic Name: \033[1m{m['generic_name']}\033[0m")
        print(f"Therapeutic Class: {m['therapeutic_class']}")
        print(f"Indications: {m['indications']}")
        print(f"Adult Dosage: {m['adult_standard_dose']}")
        print(f"Pediatric: {m['pediatric_dose']}")
        print(f"Contraindications: \033[91m{m['major_contraindications']}\033[0m")
        print(f"Side Effects: {m['critical_side_effects']}")
        print("-" * 50)

def query_firstaid(condition_kw: str):
    data = load_json("first_aid_protocols.json")
    protocols = data.get("protocols", [])
    matches = [p for p in protocols if condition_kw.lower() in p["condition"].lower() or condition_kw.lower() in p["category"].lower()]
    
    print(f"\n[+] First Aid Protocols: '{condition_kw}' ({len(matches)} matches)\n")
    for p in matches:
        print(f"\033[1m[{p['id']}] {p['condition']} ({p['category']})\033[0m")
        print("Red Flags:")
        for rf in p["red_flags"]:
            print(f"  * \033[91m{rf}\033[0m")
        print("Immediate Step-by-Step Actions:")
        for idx, act in enumerate(p["actions"], 1):
            print(f"  {idx}. {act}")
        print("Contraindications (DO NOT):")
        for c in p.get("contraindications", []):
            print(f"  [X] {c}")
        print("=" * 60)

def main():
    parser = argparse.ArgumentParser(description="open-clinic-triage: Offline Community Health & Emergency Field Triage CLI")
    subparsers = parser.add_subparsers(dest="subcommand")

    # Triage command
    sub_triage = subparsers.add_parser(
        "triage", help="Run adult START triage",
        description="Run adult START triage. One RED sign is enough for RED. YELLOW needs all four checks: "
                    "breathing rate, pulse, capillary refill and simple commands."
    )
    sub_triage.add_argument("--walk", action="store_true", help="Patient is ambulatory")
    sub_triage.add_argument("--no-breath", action="store_true", help="Patient is not breathing")
    sub_triage.add_argument("--airway-repositioned", action="store_true",
                            help="Patient was not breathing, so the airway was opened by hand; add --no-breath if there is still no breathing")
    sub_triage.add_argument("--rr", type=breaths, help="Respiration rate (breaths per minute)")
    pulse = sub_triage.add_mutually_exclusive_group()
    pulse.add_argument("--pulse", dest="pulse", action="store_const", const=True, help="Radial pulse present")
    pulse.add_argument("--no-pulse", dest="pulse", action="store_const", const=False, help="Radial pulse absent")
    sub_triage.add_argument("--cap", type=seconds, help="Capillary refill (seconds)")
    mental = sub_triage.add_mutually_exclusive_group()
    mental.add_argument("--follows-commands", dest="follows", action="store_const", const=True, help="Can follow simple commands")
    mental.add_argument("--confused", dest="follows", action="store_const", const=False, help="Cannot follow simple commands")

    # Drug query
    sub_drug = subparsers.add_parser("drug", help="Query WHO Essential Medicines database")
    sub_drug.add_argument("keyword", help="Generic name or indication keyword")

    # First aid query
    sub_fa = subparsers.add_parser("firstaid", help="Review emergency first aid protocol")
    sub_fa.add_argument("condition", help="Condition keyword (e.g. bleeding, burn, choking)")

    # Interactive
    subparsers.add_parser("interactive", help="Step-by-step interactive terminal triage prompt")

    args = parser.parse_args()

    if args.subcommand == "interactive" or not args.subcommand:
        run_interactive_start()
    elif args.subcommand == "drug":
        query_drug(args.keyword)
    elif args.subcommand == "firstaid":
        query_firstaid(args.condition)
    elif args.subcommand == "triage":
        checks = {
            "--rr": args.rr, "--pulse or --no-pulse": args.pulse, "--cap": args.cap,
            "--follows-commands or --confused": args.follows,
        }
        missing = [name for name, value in checks.items() if value is None]
        red_sign = (args.pulse is False or args.follows is False or (args.cap or 0) > 2.0
                    or (args.rr is not None and not 10 <= args.rr <= 30))
        if missing and not (args.walk or args.no_breath or args.airway_repositioned or red_sign):
            sub_triage.error("RED cannot be ruled out yet. Also check and add: " + ", ".join(missing))
        res = TriageEngine.start_triage(
            can_walk=args.walk,
            breathing=not args.no_breath,
            respiratory_rate=args.rr,
            radial_pulse_present=args.pulse,
            capillary_refill_seconds=args.cap,
            follows_commands=args.follows,
            airway_repositioned=args.airway_repositioned
        )
        print_result(res)

if __name__ == "__main__":
    main()
