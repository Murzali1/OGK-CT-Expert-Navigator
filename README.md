# OGK CT Expert Navigator

Medical imaging diagnostic system for ILD (Interstitial Lung Disease) CT analysis.

**Status:** Phase 4 Complete - Diagnostic Core Verified

---

## Quick Start

### Installation

```bash
# Clone repository
git clone <repo-url>
cd OGK-CT-Expert-Navigator

# Install dependencies
pip install -r requirements.txt

# Run server
python -m uvicorn src.api.main:app --reload
```

### Testing

```bash
# Run core regression tests (clinical scenarios)
pytest tests/test_clinical_scenarios_ild.py -v

# Run full test suite
pytest tests/ -v

# Expected result: 174/174 tests pass
```

---

## Architecture

**Phase 1-2: Diagnostic Evidence Scoring Engine**
- Dynamic differential ranking after each finding
- Evidence weights for 5 ILD diagnoses
- Recalculates on every request

**Phase 3: Discriminator-Aware Question Selection**
- Questions prioritized by diagnostic value
- Selects features that distinguish competing diagnoses
- Four-tier priority system (Location → Characteristics → Discriminators → Related)

**Phase 4: Diagnostic Sufficiency Engine**
- Workflow completion based on evidence sufficiency
- Not just when questions run out
- Confidence thresholds verified clinically

---

## Core Components

| Component | Purpose | Status |
|-----------|---------|--------|
| `diagnostic_evidence_engine.py` | Recalculate differential | ✅ Stable |
| `diagnostic_evidence_map.py` | Evidence weights (5 diagnoses) | ✅ Stable |
| `diagnostic_value_calculator.py` | Feature discrimination scoring | ✅ Stable |
| `diagnostic_discriminators.py` | Discriminators per diagnosis pair | ✅ Stable |
| `diagnostic_sufficiency_engine.py` | Completion readiness assessment | ✅ Stable |
| `question_engine.py` | Smart question selection | ✅ Stable |
| `location_context.py` | Spatial context layer | ✅ Stable |

---

## Regression Testing

### Before Committing

```bash
# REQUIRED: Clinical scenarios must pass
pytest tests/test_clinical_scenarios_ild.py -v

# REQUIRED: Full test suite must pass
pytest tests/ -v
```

### Clinical Scenarios (7 Verified)

1. **Typical UIP** - Classic presentation → sufficient=TRUE
2. **Fibrotic HP** - Hypersensitivity pneumonitis → sufficient=TRUE
3. **Fibrotic NSIP** - NSIP pattern → sufficient=TRUE
4. **Localized Scar** - Focal findings → moderate confidence
5. **Organizing Pneumonia** - OP pattern → sufficient=TRUE
6. **Ambiguous ILD** - Insufficient data → asks discriminators
7. **Contradictory Findings** - Inconsistent data → defensive

### Regression Protection

See [DO_NOT_BREAK_CORE_RULES.md](docs/DO_NOT_BREAK_CORE_RULES.md) for:
- Question priority order (LOCKED)
- Evidence weight consistency
- Discriminator completeness
- Sufficiency threshold rules
- Clinical report terminology

---

## Development Guidelines

### Adding a New Diagnosis

NEVER add a diagnosis without:
1. Evidence weights in `diagnostic_evidence_map.py`
2. Discriminators for each existing diagnosis pair
3. Sufficiency profile in `diagnostic_sufficiency_engine.py`
4. At least 1 clinical scenario testing it
5. All 174+ tests passing

### Modifying Question Engine

NEVER change question priority without:
1. Understanding why (Location → Characteristics → Discriminators → Related)
2. Running `pytest tests/test_phase_3_discriminators.py -v`
3. Running `pytest tests/test_clinical_scenarios_ild.py -v`
4. All tests passing

### Changing Sufficiency Thresholds

NEVER modify confidence thresholds without:
1. Clinical justification (why is 0.65 wrong?)
2. Running `pytest tests/test_phase_4_sufficiency.py -v`
3. Running `pytest tests/test_clinical_scenarios_ild.py -v`
4. All tests passing

---

## Architecture Checkpoints

**Phase 4 Checkpoint (CURRENT)**
- [ARCHITECTURE_CHECKPOINT_PHASE_4.md](docs/ARCHITECTURE_CHECKPOINT_PHASE_4.md)
- All diagnostic core engines verified
- 174/174 tests passing
- 7/7 clinical scenarios passing
- Core is LOCKED for stability

**Next Phase: Clinical Report Builder Polishing**
- Do NOT add new diagnoses before checkpoint
- Do NOT modify question engine before checkpoint
- Safe to improve report generation
- Safe to enhance clinical terminology

---

## API Documentation

### POST /analyze

Request:
```json
{
  "findings": ["honeycombing", "traction_bronchiectasis", ...],
  "location_context": {...},
  "registry_state": {...}
}
```

Response:
```json
{
  "next_question": {...},
  "differential": {
    "evidence_scores": {
      "hypotheses": [
        {
          "diagnosis": "probable_uip",
          "score": 34.0,
          "confidence": 0.92,
          "supporting_features": [...],
          "opposing_features": [...]
        }
      ]
    }
  },
  "diagnostic_sufficiency": {
    "sufficient": true,
    "confidence_level": "high",
    "leading_diagnosis": "probable_uip",
    "reason": "All required features present..."
  }
}
```

---

## Documentation

- [Architecture Checkpoint](docs/ARCHITECTURE_CHECKPOINT_PHASE_4.md) - Stable core overview
- [Core Rules](docs/DO_NOT_BREAK_CORE_RULES.md) - Enforcement guidelines
- [Memory Index](memory/MEMORY.md) - Project history and decisions

---

## Test Coverage

```
Total Tests: 174
├─ Clinical Scenarios: 7
├─ Phase 4 Sufficiency: 18
├─ Phase 3 Discriminators: 17
├─ Phase 1-2 Evidence: 12
└─ Existing Tests: 120

Status: 174/174 PASS ✅
```

---

## Contributing

1. Read [DO_NOT_BREAK_CORE_RULES.md](docs/DO_NOT_BREAK_CORE_RULES.md)
2. Make changes
3. Run: `pytest tests/test_clinical_scenarios_ild.py -v`
4. Run: `pytest tests/ -v`
5. Both must pass (174/174)
6. Submit PR

---

## License

Proprietary - Kayrat Murzalin

---

**Last Updated:** 2026-06-22  
**Phase 4 Checkpoint Complete**
