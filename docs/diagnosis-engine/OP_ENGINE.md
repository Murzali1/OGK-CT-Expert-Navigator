# Organizing Pneumonia (OP) Diagnostic Engine

## Overview

The Organizing Pneumonia Engine detects and differentiates organizing pneumonia (OP) from other consolidation-driven diseases. OP is a specific histopathological diagnosis characterized by intraluminal fibrosis with preserved lung architecture.

## Clinical Context

### Definition
Organizing pneumonia (formerly bronchiolitis obliterans organizing pneumonia - BOOP) is characterized by:
- Intraluminal fibroblast plugs
- Preservation of underlying lung architecture
- Absence of vasculitis or significant inflammation

### Radiological Hallmarks
1. **Consolidation**: Key finding
   - Often bilateral
   - Peripheral and basilar predominance common
   - Can be multifocal or diffuse
   
2. **Air Bronchogram**: Nearly always present
   - Bronchi remain patent within consolidation
   - Sign of reversible process

3. **Peribronchovascular Distribution**: Characteristic
   - Around airways and blood vessels
   - "Peribronchial" distribution

4. **Alveolar Opacities**: Central location
   - Not typically pleural-based
   - May have halo sign in early stages

### Clinical Features
- Subacute onset (weeks to months)
- Productive cough
- Dyspnea
- Fever (may be absent)
- No cavitation (crucial negative feature)

### Associated Conditions
- Post-viral
- Drug-induced
- Collagen vascular disease
- Post-transplantation
- Idiopathic (most common)

## Core Diagnostic Criteria for OP

### Required Features
```
consolidation = present
```

### Major Positive Features
- `air_bronchogram` = present (score: 8)
- `consolidation_distribution` = "peripheral" (score: 6)
- `consolidation_distribution` = "bilateral" (score: 7)
- `consolidation_size` = "focal_or_multifocal" (score: 5)

### Supporting Features
- `ground_glass_association` = "yes" (score: 4)
- `pleural_effusion_association` = "minimal" (score: 2)
- `chronic_presentation` = "yes" (score: 3)

### Negative Features (Must Be Absent)
- `cavitation` = absent (critical)
- `honeycombing` = absent (distinguishes from UIP)
- `traction_bronchiectasis` = absent (distinguishes from fibrosis)

## OP vs Other Consolidation Diseases

### OP vs CAP (Community Acquired Pneumonia)
| Feature | OP | CAP |
|---------|----|----|
| Timeline | Subacute (weeks) | Acute (days) |
| Air bronchogram | Nearly always | Common |
| Cavitation | No | May have |
| Consolidation distribution | Peripheral/bilateral | Any |
| Clinical severity | Variable | Usually acute |
| Response to antibiotics | Variable | Rapid |

### OP vs Aspiration Pneumonia
| Feature | OP | Aspiration |
|---------|----|----|
| Distribution | Peripheral/bilateral | Dependent (right lower lobe when supine) |
| Cavitation | No | May have (liquefactive) |
| Air bronchogram | Yes | May have |
| Clinical history | Insidious | Acute aspiration event |

### OP vs Viral Pneumonia
| Feature | OP | Viral |
|---------|----|----|
| Consolidation | May be present | Less common, ground glass typical |
| Air bronchogram | Nearly always | Variable |
| Distribution | Peripheral/bilateral | Central/perihilar |
| Timeline | Subacute | Acute |

## Scoring Algorithm for OP

### Diagnostic Score Calculation

```
Base Score = 0

If consolidation present:
    Base Score += 30  # Mandatory

If air_bronchogram present:
    Base Score += 20  # Strong indicator

If distribution = peripheral:
    Base Score += 10

If distribution = bilateral:
    Base Score += 15

If size = focal_or_multifocal:
    Base Score += 8

If ground_glass_association = yes:
    Base Score += 5

If pleural_effusion_minimal:
    Base Score += 3

If cavitation absent:
    Base Score += 10  # Negative feature

If traction_bronchiectasis absent:
    Base Score += 5   # Negative feature

Total_Score = Base Score

OP_Confidence = min(100, Total_Score / 1.1)
```

### Diagnostic Tiers

| Score | Confidence | Clinical Interpretation |
|-------|-----------|-------------------------|
| 85-100 | High | OP highly likely |
| 60-84 | Moderate | OP likely, consider differential |
| 40-59 | Low | Consider other diagnoses |
| <40 | Very Low | Other diagnoses more likely |

## OP Engine Rules

### Rule 1: Mandatory Consolidation
```
IF consolidation NOT present
THEN OP score reduced by 40%
ELSE continue evaluation
```

### Rule 2: Air Bronchogram Confirmation
```
IF air_bronchogram present
AND consolidation present
THEN increase OP probability (+15%)
```

### Rule 3: Distribution Pattern
```
IF consolidation_distribution = peripheral
AND consolidation_distribution = bilateral
THEN increase OP probability (+10%)
ELSE if consolidation_distribution = diffuse
THEN increase OP probability (+5%)
```

### Rule 4: Cavitation Exclusion
```
IF cavitation present
THEN OP probability = very low (<20%)
REASON: Cavitation suggests infection/TB/malignancy, not OP
```

### Rule 5: Fibrosis Exclusion
```
IF traction_bronchiectasis present
OR honeycombing present
THEN exclude OP
REASON: Indicates fibrotic remodeling, not reversible OP
```

### Rule 6: Ground Glass Association
```
IF ground_glass_association = yes
AND consolidation present
THEN OP score += 8%
REASON: Halo sign suggests organizing pneumonia
```

## Differential Diagnosis Logic

### When to Consider OP

1. **Subacute consolidation** + air bronchogram → High OP probability
2. **Peripheral/bilateral consolidation** + no cavitation → Consider OP
3. **Cryptogenic organizing pneumonia** presentation → Check for classic distribution
4. **Secondary OP** (post-viral, drug-related) → Check triggering factors

### Red Flags Against OP

- **Cavitation** → suggests infection or malignancy
- **Honeycombing** → suggests chronic fibrosis
- **Traction bronchiectasis** → suggests fibrotic remodeling
- **Acute onset with toxic appearance** → suggests septic pneumonia
- **Basilar consolidation with history of aspiration** → suggests aspiration pneumonia

## Output Format

OP Engine returns:
```json
{
  "diagnosis": "organizing_pneumonia",
  "confidence": 78.5,
  "score": 86,
  "key_findings": [
    "consolidation: present",
    "air_bronchogram: present",
    "distribution: peripheral/bilateral",
    "no cavitation"
  ],
  "supporting_features": [
    "ground_glass halo sign",
    "minimal pleural effusion"
  ],
  "negative_features": [
    "traction bronchiectasis: absent",
    "honeycombing: absent"
  ],
  "differential_alternatives": [
    "community_acquired_pneumonia",
    "viral_pneumonia",
    "aspiration_pneumonia"
  ],
  "clinical_recommendation": "Consider clinical context and patient history. Organizing pneumonia likely; rules out fibrotic interstitial disease.",
  "next_steps": [
    "Evaluate clinical presentation (timeline, symptoms)",
    "Review for triggering factors (viral, drug, collagen vascular disease)",
    "Consider bronchoscopy if diagnosis uncertain"
  ]
}
```

## Integration with Workflow Engine

The OP Engine integrates with existing workflow engines:

1. **Question Engine**: Asks about consolidation characteristics
2. **Syndrome Engine**: Detects "consolidation-dominant" syndrome (new)
3. **Differential Engine**: Ranks OP against CAP, viral pneumonia, aspiration
4. **Report Engine**: Generates structured OP diagnostic report

## Clinical Validation Cases

### OP-V2-001: Classic OP
- Findings: consolidation, air_bronchogram, peripheral, bilateral
- Expected: organizing_pneumonia (high confidence)

### OP-V2-002: OP with Ground Glass
- Findings: consolidation, air_bronchogram, ground_glass, peripheral
- Expected: organizing_pneumonia (high confidence)

### OP-V2-003: Minimal OP
- Findings: consolidation, air_bronchogram
- Expected: organizing_pneumonia (moderate confidence)

## References

- American Thoracic Society (2019) diagnostic criteria
- Radiological Society of North America (RSNA) definitions
- Liebow & Carrington histopathological classification
