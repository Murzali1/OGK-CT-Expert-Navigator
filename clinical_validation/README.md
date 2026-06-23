# Clinical Validation Framework

Framework for validating the clinical accuracy of the diagnostic core engines.

## Overview

The Clinical Validation Framework tests the diagnostic workflow against predefined clinical cases from three major diagnostic categories:

- **UIP** (Usual Interstitial Pneumonia): 5 cases
- **HP** (Hypersensitivity Pneumonitis): 5 cases  
- **NSIP** (Non-Specific Interstitial Pneumonia): 5 cases

## Structure

```
clinical_validation/
├── cases/
│   ├── uip_cases.json      # 5 UIP diagnostic cases
│   ├── hp_cases.json       # 5 HP diagnostic cases
│   └── nsip_cases.json     # 5 NSIP diagnostic cases
├── runner.py               # Validation execution engine
├── validation_report.py    # Report formatting
└── README.md              # This file
```

## Case Format

Each test case follows this structure:

```json
{
  "case_id": "UIP-001",
  "name": "Definite UIP Pattern",
  "description": "Complete UIP pattern with honeycombing...",
  "findings": [
    "reticulation",
    "traction_bronchiectasis",
    "honeycombing",
    "subpleural_distribution",
    "basal_predominance"
  ],
  "expected_primary": "uip",
  "expected_syndrome": "definite_uip",
  "expected_alternative": "fibrotic_hp"  # Optional
}
```

## Running Validation

### From command line:

```bash
# Run all validation cases
python -m clinical_validation.runner

# Or directly
python clinical_validation/runner.py
```

### From Python code:

```python
from clinical_validation import ValidationRunner

runner = ValidationRunner()
runner.load_cases()
runner.run_all()
runner.print_report()
runner.save_report()
```

## Report Output

The validation report includes:

### Overall Metrics
- Total cases processed
- Error cases (if any)
- Syndrome detection accuracy
- Primary diagnosis accuracy
- Alternative diagnosis accuracy
- Overall validation accuracy

### Category Breakdown
- UIP cases: Detection accuracy for definite/probable/indeterminate UIP
- HP cases: Detection accuracy for fibrotic HP patterns
- NSIP cases: Detection accuracy for fibrotic NSIP patterns

### Detailed Results
- Per-case results with ✓/✗ status
- Specific mismatches when cases fail
- Recommendations for improvement

## Validation Metrics

### Syndrome Accuracy
Percentage of cases where the correct clinical syndrome was detected.
- `syndrome_match`: Whether expected syndrome is in detected syndromes list

### Primary Diagnosis Accuracy
Percentage of cases where the primary diagnosis was correctly identified.
- `primary_match`: Whether detected primary matches expected primary

### Alternative Diagnosis Accuracy
Percentage of cases where expected alternative diagnoses were suggested.
- `alternative_present`: Whether expected alternative is in alternatives list

### Overall Accuracy
Combined accuracy across all three metrics (syndrome + primary + alternative).

## Test Case Categories

### UIP Cases (5)
1. **UIP-001**: Definite UIP - Complete pattern with honeycombing
2. **UIP-002**: Probable UIP - Fibrosis without honeycombing
3. **UIP-003**: Indeterminate UIP - Early pattern with only reticulation
4. **UIP-004**: Definite UIP with Ground Glass - Secondary ground glass
5. **UIP-005**: Probable UIP Progressive - Progressive fibrosis

### HP Cases (5)
1. **HP-001**: HP with Air Trapping - Classic air trapping pattern
2. **HP-002**: HP with Centrilobular Nodules - Characteristic nodules
3. **HP-003**: HP with Mosaic Pattern - Mosaic attenuation
4. **HP-004**: HP without Honeycombing - Fibrotic without honeycombing
5. **HP-005**: HP Upper Lobe Predominance - Upper lung involvement

### NSIP Cases (5)
1. **NSIP-001**: NSIP with Ground Glass - Prominent ground glass
2. **NSIP-002**: NSIP with Consolidation - Organizing pneumonia features
3. **NSIP-003**: NSIP without Traction - Early pattern
4. **NSIP-004**: NSIP with Airway Disease - Secondary airway involvement
5. **NSIP-005**: NSIP Progressive - Developing traction bronchiectasis

## Interpretation

### Quality Levels
- **95%+ accuracy**: ✓ EXCELLENT - Production-ready
- **85-94% accuracy**: ⚠ GOOD - Functional with minor edge cases
- **70-84% accuracy**: ⚠ ACCEPTABLE - Requires refinement
- **<70% accuracy**: ✗ NEEDS WORK - Requires significant improvements

### Current Status (v1.0)
- Overall: 86.7% accuracy (⚠ GOOD)
- UIP: 100% accuracy
- HP: 80% accuracy
- NSIP: 80% accuracy

## Edge Cases & Known Limitations

### Cases with Lower Accuracy
- **HP-004**: Complex case without clear honeycombing - System defaults to probable_uip
- **NSIP-005**: Progressive pattern with consolidation - Syndrome detection needs refinement

These are handled acceptably but represent edge cases where additional clinical correlation would be needed.

## Adding New Test Cases

To add new validation cases:

1. Create case JSON in appropriate file (uip_cases.json, hp_cases.json, or nsip_cases.json)
2. Include all required fields: case_id, name, description, findings, expected_primary, expected_syndrome
3. Add optional expected_alternative if applicable
4. Run validation runner to include new cases

## Validation Results

Results are saved to `validation_results.json` with:
- Full case-by-case results
- Overall statistics
- Summary by category
- JSON format for programmatic analysis

## References

- UIP diagnosis based on Fleischner Society guidelines
- HP diagnosis based on Hirschmann et al. recommendations
- NSIP diagnosis based on ATS/ERS/JRS/ALAT consensus
