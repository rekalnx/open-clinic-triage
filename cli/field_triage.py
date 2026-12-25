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

def run_interactive_start():
    print("\n=======================================================")
    print("  OPEN-CLINIC-TRIAGE :: ADULT START DISASTER TRIAGE")
    print("=======================================================")
    
    walk_input = input("[1] Can the patient walk? (y/n): ").strip().lower()
    can_walk = walk_input in ["y", "yes"]
    if can_walk:
        res = TriageEngine.start_triage(True, True, 20, True, 1.0, True)
        print_result(res)
        return

    breath_input = input("[2] Is the patient breathing spontaneously? (y/n): ").strip().lower()
    breathing = breath_input in ["y", "yes"]
    
    if not breathing:
        reposition = input("    -> Reposition airway (head-tilt chin-lift). Breathing now? (y/n): ").strip().lower()
        # No other vitals have been taken yet, and the engine does not use them here.
        res = TriageEngine.start_triage(
            can_walk=False, breathing=reposition in ["y", "yes"], respiratory_rate=0,
            radial_pulse_present=False, capillary_refill_seconds=0.0,
            follows_commands=False, airway_repositioned=True
        )
        print_result(res)
        return

    rr_str = input("[3] Enter respiratory rate (breaths per minute): ").strip()
    try:
        rr = int(rr_str)
    except ValueError:
        rr = 20

    if rr > 30 or rr < 10:
        res = TriageEngine.start_triage(False, True, rr, True, 1.0, True)
        print_result(res)
        return

    pulse_input = input("[4] Is the radial pulse present? (y/n): ").strip().lower()
    pulse = pulse_input in ["y", "yes"]
    
    cap_refill = 1.0
    if not pulse:
        cap_str = input("    -> Capillary refill time in seconds: ").strip()
        try: cap_refill = float(cap_str)
        except ValueError: cap_refill = 3.0

    if not pulse or cap_refill > 2.0:
        res = TriageEngine.start_triage(False, True, rr, pulse, cap_refill, True)
        print_result(res)
        return

    cmd_input = input("[5] Can the patient follow simple commands? (e.g. 'squeeze my hand') (y/n): ").strip().lower()
    follows_cmd = cmd_input in ["y", "yes"]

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
    sub_triage = subparsers.add_parser("triage", help="Run adult START triage")
    sub_triage.add_argument("--walk", action="store_true", help="Patient is ambulatory")
    sub_triage.add_argument("--no-breath", action="store_true", help="Patient is not breathing")
    sub_triage.add_argument("--airway-repositioned", action="store_true",
                            help="Airway was opened by hand; add --no-breath if the patient still does not breathe")
    sub_triage.add_argument("--rr", type=int, default=20, help="Respiration rate (bpm)")
    sub_triage.add_argument("--no-pulse", action="store_true", help="Radial pulse absent")
    sub_triage.add_argument("--cap", type=float, default=1.5, help="Capillary refill (seconds)")
    sub_triage.add_argument("--confused", action="store_true", help="Cannot follow simple commands")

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
        res = TriageEngine.start_triage(
            can_walk=args.walk,
            breathing=not args.no_breath,
            respiratory_rate=args.rr,
            radial_pulse_present=not args.no_pulse,
            capillary_refill_seconds=args.cap,
            follows_commands=not args.confused,
            airway_repositioned=args.airway_repositioned
        )
        print_result(res)

if __name__ == "__main__":
    main()
