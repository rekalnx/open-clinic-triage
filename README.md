# open-clinic-triage 🏥

> **Offline-first Community Health & Disaster Triage System.**  
> **Implements WHO Essential Medicine Protocols & START / JumpSTART Triage Algorithms. Zero Cloud. Zero Network Required.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Tests: 22/22 Passing](https://img.shields.io/badge/tests-22%2F22%20passing-success.svg)](tests/)
[![Offline: 100% Zero-Network](https://img.shields.io/badge/offline-100%25%20zero--network-brightgreen.svg)]()
[![Standards: WHO%20%7C%20START](https://img.shields.io/badge/standards-WHO%20%7C%20START-orange.svg)]()

In natural disasters (earthquakes, tsunamis, floods), conflicts, or remote rural areas without internet access, community health workers, first responders, and volunteers must triage patients and reference life-saving medical information under high stress.

`open-clinic-triage` provides a **100% offline-operable system** featuring a deterministic clinical triage engine, searchable WHO Model Essential Medicines catalog, evidence-based first-aid protocols, and a field-ready offline web application.

---

## ⚠️ Medical & Educational Disclaimer

> **IMPORTANT:** This software implements deterministic clinical decision flowcharts based on established humanitarian protocols (such as the Simple Triage and Rapid Treatment - START system and the WHO Model List of Essential Medicines). It is created for **emergency prioritization, humanitarian field reference, and disaster training**. It does **not** replace licensed medical judgment, professional clinical diagnosis, or hospital emergency services. In non-disaster settings with accessible healthcare, always consult qualified healthcare professionals.

---

## 🚀 Key Modules & Capabilities

### 1. Standardized Triage Engines ([`core/triage_engine.py`](core/triage_engine.py))
- **START Protocol (Adult Mass Casualty)**: Evaluates ambulatory status, spontaneous respirations, perfusion (radial pulse & capillary refill), and mental command comprehension to assign standard triage tags:
  - 🔴 **RED (Immediate)**: Life-threatening injuries requiring immediate intervention.
  - 🟡 **YELLOW (Delayed)**: Serious injuries; stable for prioritized queue.
  - 🟢 **GREEN (Minor)**: Walking wounded.
  - ⚫ **BLACK (Expectant / Deceased)**: Apneic or non-survivable.
- **JumpSTART Protocol (Pediatric < 8 Years)**: Incorporates pediatric apnea physiology and rescue breath response.
- **Vital Signs Evaluator (NEWS2 Aligned)**: Automated threshold checking for severe bradycardia, tachycardia, shock hypotension, and critical hypoxemia (SpO2 < 90%).

### 2. Searchable Knowledge Bases ([`knowledge_base/`](knowledge_base/))
- **WHO Essential Medicines Catalog**: Curated generic drug profiles (adult/pediatric dosage, therapeutic class, indications, contraindications, and critical toxicity/side effects).
- **Emergency First-Aid Protocols**: Standard operating guidelines for severe hemorrhage, airway obstruction (Heimlich), thermal burns, bone fractures, anaphylaxis, and accidental hypothermia.
- **Symptom Decision Trees**: Structured clinical trees for acute chest pain, respiratory distress, and dehydration/diarrhea (WHO Plan A/B/C).

### 3. Dual Interfaces: CLI & Offline Web
- **Field Terminal CLI ([`cli/field_triage.py`](cli/field_triage.py))**: Designed for field laptops, rugged terminals, and low-power devices.
- **Standalone Offline Web App ([`web/index.html`](web/index.html))**: Single-file HTML5/CSS/JS application with zero external CDN dependencies—runs on any browser, mobile phone, or tablet completely offline.

---

## 🏃 Quickstart

### 1. Terminal Field Triage (Interactive)
```bash
git clone https://github.com/rekalnx/open-clinic-triage.git
cd open-clinic-triage

# Run interactive step-by-step triage
python3 cli/field_triage.py interactive
```

### 2. Query WHO Essential Medicines Offline
```bash
# Search by generic name or condition
python3 cli/field_triage.py drug paracetamol
python3 cli/field_triage.py drug asthma
```

### 3. Query First Aid Protocols
```bash
python3 cli/field_triage.py firstaid bleeding
python3 cli/field_triage.py firstaid burns
```

### 4. Launch Offline Web Interface
Simply double-click `web/index.html` or serve locally:
```bash
python3 -m http.server 8080 --directory web/
# Open http://localhost:8080 in any browser
```

---

## 🧪 Testing

Run the automated test suite verifying all triage algorithms and schema integrity:

```bash
python3 tests/test_triage.py
```

---

## 📄 License
MIT © [Reihan Valentino (rekalnx)](https://github.com/rekalnx)
