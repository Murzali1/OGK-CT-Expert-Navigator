# ILD FIBROSIS AUDIT 2026-06-29

Status: ENGINE IMPROVEMENT OPPORTUNITY DETECTED

## Summary

Architectural distortion is currently underutilized in ILD differential logic.

Current implementation uses architectural distortion primarily for:

- post-inflammatory fibrosis detection
- fibrosis classification
- report generation

However, architectural distortion is not currently used as a supporting feature for:

- UIP
- Probable UIP
- Fibrotic NSIP
- Chronic HP

This creates an inconsistency because:

traction bronchiectasis
→ causes architectural distortion
→ scores for UIP

while

architectural distortion
→ scores 0 for UIP

## Current Usage

### syndrome_layer.py

Used for:
- post-inflammatory fibrosis
- fibrotic pattern identification

### differential_engine.py

Current impact:
+1 only for post-inflammatory diagnoses

## Missing Usage

Potential future supporting finding:

architectural_distortion

for:

- UIP
- Probable UIP
- Fibrotic NSIP
- Chronic HP

## Counterfactual Analysis

Scenario A:

architectural_distortion = YES

Expected:

- stronger evidence for established fibrosis
- increased confidence for fibrotic ILD patterns

Scenario B:

architectural_distortion = NO

Expected:

- lower confidence for established fibrosis

## Clinical Interpretation

Architectural distortion represents:

- loss of normal lung architecture
- remodeling
- established fibrosis

Therefore it likely deserves stronger weighting in fibrotic ILD engines.

## Preliminary Classification

Current engine classification:

IMPORTANT

Clinical classification:

CRITICAL

## Recommendation

Future engine enhancement:

Investigate adding:

architectural_distortion

to supporting findings for:

- UIP
- Probable UIP
- Fibrotic NSIP
- Chronic HP

Do not implement without dedicated validation.

## Risk

LOW

Potential effect:

Improved fibrosis reasoning consistency.

