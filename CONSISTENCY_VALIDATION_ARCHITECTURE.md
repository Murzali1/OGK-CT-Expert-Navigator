# Consistency Validation Layer - Architectural Plan

**Date:** 2026-06-22  
**Status:** ARCHITECTURAL PLAN (NOT IMPLEMENTED)  
**Criticality:** CRITICAL - PREVENTS INVALID DIAGNOSTIC PATHS  
**Scope:** Finding consistency validation + syndrome refinement requirements

---

## Problem Statement

System currently accepts **internally contradictory findings** and returns **non-specific syndromes**, leading to premature workflow completion.

### Evidence

```
Case: honeycombing + traction_bronchiectasis + no_reticulation

Current behavior:
1. Input: honeycombing
   → Detects: fibrotic_ild_pattern
   → Status: COMPLETE

WRONG:
✗ "fibrotic_ild_pattern" doesn't distinguish UIP from NSIP from HP from post-inflammatory
✗ Accepts no_reticulation despite honeycombing (clinically contradictory)
✗ Workflow completes without discriminators for fibrotic_ild_pattern
✗ Returns too-vague syndrome that could mean 4 different diseases
```

### Root Causes

1. **No consistency validation** - Contradictory findings accepted without warning
2. **Vague syndrome return** - fibrotic_ild_pattern is too general
3. **No syndrome refinement requirements** - No mandatory discriminators per syndrome
4. **Premature completion** - Syndrome detected immediately when should require discrimination

---

## New Architecture: Consistency Validation + Syndrome Refinement

### Layer 1: Consistency Validation

**Detect conflicting finding combinations and warn user:**

```python
class ConsistencyValidator:
    """Validates finding combinations for clinical consistency."""
    
    def __init__(self):
        self.contradictory_pairs = self._build_contradiction_map()
        self.implausible_combinations = self._build_implausibility_map()
    
    def validate_findings(
        self, 
        findings: Set[str],
        location_context: Optional[LocationContext] = None
    ) -> List[ConsistencyWarning]:
        """
        Check for contradictory or implausible finding combinations.
        
        Returns warnings (doesn't block workflow, but lowers confidence).
        """
```

**Contradiction Map (examples):**

```python
CONTRADICTORY_PAIRS = {
    # Pattern + Anti-pattern conflicts
    ('honeycombing', 'no_reticulation'): {
        'severity': 'warning',
        'message': 'Сотовое лёгкое обычно сопровождается ретикуляцией. Проверьте оценку.',
        'confidence_penalty': 0.1
    },
    
    ('traction_bronchiectasis', 'no_architectural_distortion'): {
        'severity': 'warning',
        'message': 'Тракционные бронхоэктазы указывают на деформацию архитектоники.',
        'confidence_penalty': 0.15
    },
    
    ('honeycombing', 'no_traction_bronchiectasis'): {
        'severity': 'info',
        'message': 'Сотовое лёгкое часто сопровождается тракцией. Подтвердите отсутствие.',
        'confidence_penalty': 0.05
    },
    
    # Location contradictions
    ('basal_predominance', 'upper_lobe_predominance'): {
        'severity': 'warning',
        'message': 'Одновременное преобладание в верхних и нижних долях - уточните.',
        'confidence_penalty': 0.20
    },
}

IMPLAUSIBLE_COMBINATIONS = {
    # HP markers + UIP markers together without location context
    ('centrilobular_nodules', 'honeycombing', 'subpleural_distribution'): {
        'severity': 'info',
        'message': 'Одновременное наличие центрилобулярных узелков и сотового лёгкого требует уточнения локализации.',
        'confidence_penalty': 0.10
    },
    
    # Dense consolidation + fine reticulation (contradicts OP)
    ('consolidation_dense', 'reticulation_fine'): {
        'severity': 'warning',
        'message': 'Плотная консолидация с тонкой ретикуляцией - необычная комбинация.',
        'confidence_penalty': 0.15
    },
}
```

### Layer 2: Syndrome Refinement Requirements

**Each syndrome return requires mandatory discriminators:**

```python
SYNDROME_REFINEMENT_REQUIREMENTS = {
    'fibrotic_ild_pattern': {
        'description': 'Generic fibrotic finding - MUST be refined to specific diagnosis',
        'required_discriminators': [
            'basal_predominance',        # UIP marker
            'subpleural_distribution',   # UIP/NSIP marker
            'laterality',                # Assesses symmetry
            'symmetry',                  # UIP=symmetric, others variable
            'subpleural_sparing',        # HP marker
        ],
        'refinement_path': 'MUST discriminate to: uip | fibrotic_nsip | fibrotic_hp | post_inflammatory_fibrosis',
        'cannot_complete_without': [
            'subpleural_distribution',
            'symmetry'
        ]
    },
    
    'probable_uip_pattern': {
        'description': 'Probable UIP pattern - requires confirmation of UIP discriminators',
        'required_discriminators': [
            'basal_predominance',
            'subpleural_distribution',
            'symmetry',
            'architectural_distortion',
            'traction_bronchiectasis'
        ],
        'must_have_at_least': [
            'basal_predominance',
            'subpleural_distribution'
        ]
    },
    
    'organizing_pneumonia_pattern': {
        'description': 'OP pattern - requires confirmation of consolidation pattern',
        'required_discriminators': [
            'consolidation_distribution',
            'bronchocentric_pattern',
            'air_bronchogram_presence'
        ],
        'cannot_complete_without': [
            'consolidation_distribution'
        ]
    },
    
    'localized_fibrotic_scar_pattern': {
        'description': 'Scar pattern - requires localization confirmation',
        'required_discriminators': [
            'laterality',
            'unilateral_or_focal',
            'location_upper_or_mid'
        ],
        'cannot_complete_without': [
            'unilateral_or_focal'
        ]
    },
    
    'acute_infection_pattern': {
        'description': 'Acute infection - requires pattern confirmation',
        'required_discriminators': [
            'consolidation_lobar_or_segmental',
            'pleural_effusion_presence',
            'rapid_progression'
        ]
    },
    
    'necrotizing_infection_pattern': {
        'description': 'Necrotizing infection - pathognomonic for certain organisms',
        'required_discriminators': [
            'cavitation_number',
            'wall_thickness',
            'air_fluid_level'
        ],
        'cannot_complete_without': [
            'cavitation_number'
        ]
    }
}
```

### Layer 3: Syndrome Completion Validator

```python
class SyndromeCompletionValidator:
    """Validates if detected syndromes have sufficient refinement."""
    
    def __init__(self):
        self.refinement_requirements = SYNDROME_REFINEMENT_REQUIREMENTS
    
    def validate_syndrome_set(
        self,
        detected_syndromes: List[str],
        current_findings: Set[str],
        location_context: Optional[LocationContext]
    ) -> Tuple[bool, List[str]]:
        """
        Check if detected syndromes have required discriminators.
        
        Returns: (is_complete, missing_discriminators)
        
        Example:
        Input: detected_syndromes=['fibrotic_ild_pattern']
               current_findings={'honeycombing', 'traction'}
        
        Output: (False, ['basal_predominance', 'subpleural_distribution', 'symmetry', ...])
        """
        
        missing = []
        
        for syndrome in detected_syndromes:
            if syndrome not in self.refinement_requirements:
                continue  # Syndrome doesn't have requirements
            
            requirements = self.refinement_requirements[syndrome]
            must_have = requirements.get('cannot_complete_without', [])
            
            # Check mandatory discriminators
            for discriminator in must_have:
                if discriminator not in current_findings:
                    missing.append(discriminator)
        
        return len(missing) == 0, missing
```

### Layer 4: Workflow Completion Rule Update

**Modify can_complete_workflow() to include syndrome refinement:**

```python
def can_complete_workflow(
    differential: List[DifferentialHypothesis],
    syndromes: List[str],
    current_findings: Set[str],
    location_context: LocationContext,
    discriminator_completeness: DifferentialCompleteness,
    syndrome_completeness: SyndromeCompletionValidator
) -> Tuple[bool, str]:
    """
    Enhanced workflow completion validation.
    
    Requirements:
    1. Primary diagnosis fully characterized
    2. Location context complete
    3. All differential discriminators evaluated (from DifferentialCompleteness)
    4. All syndrome refinement requirements met (from SyndromeCompletionValidator)
    5. No consistency warnings unresolved
    """
    
    # Requirement 1: Primary diagnosis characterized
    # [existing logic]
    
    # Requirement 2: Location complete
    # [existing logic]
    
    # Requirement 3: Differential discriminators
    # [existing logic from DifferentialCompleteness]
    
    # NEW Requirement 4: Syndrome refinement
    syndromes_complete, missing_discriminators = syndrome_completeness.validate_syndrome_set(
        syndromes,
        current_findings,
        location_context
    )
    
    if not syndromes_complete:
        return False, f"Syndrome refinement incomplete: missing {missing_discriminators}"
    
    # NEW Requirement 5: Consistency validation
    consistency_warnings = consistency_validator.validate_findings(
        current_findings,
        location_context
    )
    
    high_severity = [w for w in consistency_warnings if w.severity in ['warning', 'error']]
    if high_severity:
        return False, f"Resolve consistency warnings before completion: {[w.message for w in high_severity]}"
    
    # All requirements met
    return True, "Workflow complete and validated"
```

---

## Integration Points

### 1. Question Engine Integration

**When honeycombing detected:**

```python
# Current (WRONG):
syndromes = syndrome_engine.detect_syndromes({'honeycombing'})
if syndromes:
    return complete_workflow()  # WRONG!

# New (CORRECT):
syndromes = syndrome_engine.detect_syndromes({'honeycombing'})
if syndromes:
    # Check if syndromes have sufficient refinement
    is_complete, missing = syndrome_completeness_validator.validate_syndrome_set(
        syndromes,
        {'honeycombing'},
        location_context
    )
    
    if not is_complete:
        # Enforce required discriminators
        next_discriminator = self._get_top_required_discriminator(
            syndromes,
            missing
        )
        return self._create_question(next_discriminator)
    else:
        return complete_workflow()
```

### 2. Syndrome Engine Output

**Modify detect_syndromes() return:**

```python
# Current:
return {
    'detected_syndromes': ['fibrotic_ild_pattern'],
    'supporting_findings': [...],
    'missing_findings': [...]
}

# New (add refinement metadata):
return {
    'detected_syndromes': ['fibrotic_ild_pattern'],
    'supporting_findings': [...],
    'missing_findings': [...],
    'refinement_required': {
        'fibrotic_ild_pattern': {
            'required_discriminators': ['basal_predominance', 'subpleural_distribution', ...],
            'missing_discriminators': ['basal_predominance', 'subpleural_distribution', 'symmetry']
        }
    },
    'consistency_warnings': [
        {
            'pair': ('honeycombing', 'no_reticulation'),
            'severity': 'warning',
            'message': '...',
            'confidence_penalty': 0.10
        }
    ]
}
```

### 3. Consistency Warnings in API Response

**Include warnings in next_question response:**

```python
{
    "question": "Is basal predominance present?",
    "target_feature": "basal_predominance",
    "type": "syndrome_refinement",
    "reason": "Required to refine fibrotic_ild_pattern diagnosis",
    "consistency_warnings": [
        {
            "severity": "warning",
            "message": "Сотовое лёгкое обычно сопровождается ретикуляцией",
            "confidence_penalty": 0.10
        }
    ]
}
```

---

## Implementation Strategy

### Phase 1: Build Validation Maps

1. [ ] Create CONTRADICTORY_PAIRS map (20+ pairs)
2. [ ] Create IMPLAUSIBLE_COMBINATIONS map
3. [ ] Create SYNDROME_REFINEMENT_REQUIREMENTS (all syndromes)
4. [ ] Define confidence penalties per inconsistency

### Phase 2: Core Validators

1. [ ] Implement ConsistencyValidator class
2. [ ] Implement SyndromeCompletionValidator class
3. [ ] Implement get_consistency_warnings()
4. [ ] Implement validate_syndrome_set()

### Phase 3: Workflow Integration

1. [ ] Modify can_complete_workflow() to check syndrome refinement
2. [ ] Add consistency validation to completion rule
3. [ ] Modify detect_syndromes() to include refinement metadata
4. [ ] Update select_next_question() to enforce syndrome refinement

### Phase 4: API & Reporting

1. [ ] Update question response to include consistency warnings
2. [ ] Update workflow completion message with validation details
3. [ ] Add confidence penalty calculations

### Phase 5: Testing

1. [ ] Unit tests for contradiction detection
2. [ ] Unit tests for syndrome refinement validation
3. [ ] Integration tests for workflow completion rule
4. [ ] Test cases for each syndrome type

---

## Data Structures

### ConsistencyWarning

```python
@dataclass
class ConsistencyWarning:
    severity: Literal['info', 'warning', 'error']
    pair: Tuple[str, str]
    message: str
    confidence_penalty: float  # 0.05-0.25
    recommendation: str  # "Verify reticulation assessment"
```

### SyndromeRefinement

```python
@dataclass
class SyndromeRefinement:
    syndrome: str
    required_discriminators: List[str]
    missing_discriminators: List[str]
    cannot_complete_without: List[str]  # Mandatory subset
    refinement_path: str  # "MUST discriminate to: UIP | NSIP | HP | ..."
```

---

## Examples

### Example 1: Honeycombing Alone

```
Input: findings = {honeycombing}

ConsistencyValidator:
  ✓ No contradictions
  ✓ Valid finding

SyndromeEngine:
  ✓ Detects: fibrotic_ild_pattern
  
SyndromeCompletionValidator:
  ✗ Missing: basal_predominance, subpleural_distribution, symmetry, subpleural_sparing
  
Workflow:
  → Cannot complete
  → Must ask: basal_predominance (to discriminate UIP vs others)
```

### Example 2: Honeycombing + No Reticulation

```
Input: findings = {honeycombing, no_reticulation}

ConsistencyValidator:
  ⚠️ WARNING: honeycombing + no_reticulation (unusual combination)
  → Confidence penalty: -10%
  → Recommendation: "Verify reticulation assessment"

SyndromeEngine:
  ✓ Detects: fibrotic_ild_pattern
  ✓ confidence: 0.90 - 0.10 = 0.80
  
SyndromeCompletionValidator:
  ✗ Missing: basal_predominance, subpleural_distribution, symmetry
  
Workflow:
  → Cannot complete (inconsistency + incomplete refinement)
  → Must resolve warning AND ask required discriminators
```

### Example 3: Complete UIP Workup

```
Input: findings = {
    honeycombing,
    traction_bronchiectasis,
    architectural_distortion,
    basal_predominance,
    subpleural_distribution,
    bilateral_symmetric
}
location_context: {
    laterality: bilateral,
    cranio_caudal: lower,
    axial_distribution: subpleural,
    symmetry: symmetric
}

ConsistencyValidator:
  ✓ All findings consistent
  
SyndromeEngine:
  ✓ Detects: probable_uip (confidence: 0.95)
  
SyndromeCompletionValidator:
  ✓ All refinement requirements met
  
DifferentialCompleteness:
  ✓ NSIP discriminators evaluated (subpleural_sparing checked)
  ✓ HP discriminators evaluated (air_trapping checked)
  
Workflow:
  ✓ Complete and validated
  → "UIP confirmed and refined, NSIP ruled out, HP ruled out"
```

---

## Success Criteria

✅ **No contradictory findings accepted** - honeycombing + no_reticulation → warning  
✅ **Non-specific syndromes refined** - fibrotic_ild_pattern forces discriminators  
✅ **Mandatory discriminators enforced** - Cannot complete without them  
✅ **Confidence penalties** - Contradictions lower syndrome confidence  
✅ **Clear workflow blocking** - Message explains what's missing  
✅ **User can override** - Warning doesn't block, but blocks completion  

---

## Backward Compatibility

- **Non-breaking** - Adds validation, doesn't change existing findings
- **Stricter completion** - Some workflows that previously completed may now require more questions
- **Warnings helpful** - Alerts user to inconsistencies without blocking

---

**Status:** Ready for Phase 1 - Building validation maps

**Critical Principle:** "Validate consistency and enforce syndrome refinement before workflow completion"
