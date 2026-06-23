# Diagnostic Reasoning Question Engine - Architectural Plan

**Status:** PLANNING (NOT IMPLEMENTED)  
**Criticality:** MAJOR ARCHITECTURAL IMPROVEMENT  
**Date:** 2026-06-22

---

## Problem Statement

Current Question Engine selects questions based on **feature relationships** (graph traversal):
```
honeycombing
  ↓
Related findings: [traction_bronchiectasis, reticulation, consolidation, ground_glass, air_trapping, ...]
  ↓
Ask about next related finding regardless of diagnostic value
```

**Problem:** System asks clinically irrelevant questions that don't help diagnose.

**Example:**
- Current findings: honeycombing, traction_bronchiectasis, reticulation, basal_predominance, architectural_distortion
- System asks: pleural_effusion (clinically irrelevant)
- Should ask: subpleural_sparing (discriminates UIP vs HP)

**Root Cause:** Questions selected by pattern-feature relationships, NOT by diagnostic information gain.

---

## Solution: Diagnostic Reasoning Question Engine

### New Architecture: 4-Stage Pipeline

```
┌─────────────────────────────────────────┐
│ STAGE 1: Location Context Collection    │
│ (DONE - LocationContext Layer)          │
├─────────────────────────────────────────┤
│ • laterality (bilateral/unilateral)     │
│ • cranio_caudal (upper/middle/lower)    │
│ • axial_distribution (subpleural/...)   │
│ • extent (focal/multifocal/diffuse)     │
│ • symmetry (symmetric/asymmetric)       │
│ • subpleural_sparing (if applicable)    │
└──────────────┬──────────────────────────┘
               ↓
┌─────────────────────────────────────────┐
│ STAGE 2: Generate Current Differential  │
│ (DifferentialEngine enhanced)           │
├─────────────────────────────────────────┤
│ Input: findings + location_context      │
│ Output:                                 │
│  [                                      │
│    {diagnosis: 'uip', confidence: 0.85},│
│    {diagnosis: 'fibrotic_nsip', ...0.12}│
│    {diagnosis: 'fibrotic_hp', ...0.03}  │
│  ]                                      │
│                                         │
│ Logic:                                  │
│ • Bayesian update on current findings   │
│ • Location-weighted probabilities       │
│ • Syndrome pattern matching             │
└──────────────┬──────────────────────────┘
               ↓
┌─────────────────────────────────────────┐
│ STAGE 3: Rank Unknown Features by       │
│ Diagnostic Value (NEW: DiagnosticValue  │
│ Calculator)                             │
├─────────────────────────────────────────┤
│ For each unknown feature:                │
│   dv = calculate_diagnostic_value(      │
│     feature,                            │
│     current_differential,               │
│     current_findings                    │
│   )                                     │
│                                         │
│ Example ranking:                        │
│ subpleural_sparing: 15 (UIP vs HP)     │
│ air_trapping: 14 (UIP vs HP)           │
│ basal_predominance: 12 (UIP vs NSIP)   │
│ pleural_effusion: 2 (not discriminating)│
│ pleural_thickening: 1 (marginal)       │
│                                         │
│ Select TOP 1 feature                    │
└──────────────┬──────────────────────────┘
               ↓
┌─────────────────────────────────────────┐
│ STAGE 4: User Answers + Recalculate     │
│ (Loop back to STAGE 2)                  │
├─────────────────────────────────────────┤
│ • Add answer to findings                │
│ • Recompute differential probabilities  │
│ • Find next highest-value question      │
│ • Repeat until convergence              │
└─────────────────────────────────────────┘
```

---

## Component Changes Required

### 1. DifferentialEngine (ENHANCE)

**Current:** Generates differential from findings + syndromes

**New Responsibility:** Return ranked hypotheses with confidence scores

```python
def generate_differential_with_confidence(
    findings: Set[str],
    location_context: LocationContext,
    syndromes: List[str] = None
) -> List[Dict]:
    """
    Returns:
    [
        {
            'diagnosis': 'uip',
            'confidence': 0.85,
            'basis': ['honeycombing', 'basal_predominance', 'traction_bronchiectasis'],
            'against': []
        },
        {
            'diagnosis': 'fibrotic_nsip',
            'confidence': 0.12,
            'basis': ['reticulation', 'ground_glass'],
            'against': ['honeycombing_present']
        },
        {
            'diagnosis': 'fibrotic_hp',
            'confidence': 0.03,
            'basis': [],
            'against': ['honeycombing', 'no_air_trapping']
        }
    ]
    """
```

**Changes:**
- Add location_context parameter
- Return confidence scores (0-1)
- Return basis (supporting findings) for each hypothesis
- Return conflicts (findings against hypothesis)
- Implement Bayesian probability updates

---

### 2. DiagnosticValueCalculator (NEW)

**Responsibility:** Calculate how much a feature discriminates between current hypotheses

```python
class DiagnosticValueCalculator:
    """
    Computes diagnostic_value for each unknown feature:
    
    diagnostic_value(feature) = 
        sum over each hypothesis pair (h1, h2):
            | P(feature | h1) - P(feature | h2) | 
            * | P(h1 | current_findings) - P(h2 | current_findings) |
    
    Interpretation:
    - High DV: Feature strongly discriminates between likely hypotheses
    - Low DV: Feature doesn't help distinguish (marginal findings)
    """
    
    def calculate_for_feature(
        feature: str,
        current_differential: List[Dict],  # From DifferentialEngine
        current_findings: Set[str],
        location_context: LocationContext
    ) -> float:
        """
        Returns diagnostic_value (0-20 scale)
        
        Examples:
        - subpleural_sparing between UIP vs HP: 15
        - air_trapping between UIP vs HP: 14
        - pleural_effusion (not discriminating): 2
        """
        
    def calculate_for_all_features(
        unknown_features: Set[str],
        current_differential: List[Dict],
        current_findings: Set[str],
        location_context: LocationContext
    ) -> Dict[str, float]:
        """Returns {feature: diagnostic_value} ranked descending"""
```

**Calculation Logic:**

```
diagnostic_value(feature) = 
    Σ over all diagnosis pairs (h1, h2) where P(h1) > threshold and P(h2) > threshold:
        | likelihood(feature | h1) - likelihood(feature | h2) |
        × | confidence(h1) - confidence(h2) |
```

**Data Sources:**
- `likelihood(feature | diagnosis)` from DiagnosticFeatureMap
- `confidence(h)` from DifferentialEngine
- Feature base rates from clinical literature

---

### 3. QuestionEngine (REFACTOR)

**Current Flow:**
```
select_next_question(findings, location_state)
  ├─ Check TIER 1: Location questions
  ├─ Check TIER 2: Characteristics
  ├─ Check TIER 3: Discriminating features
  └─ Check TIER 4: Related findings
```

**New Flow:**
```
select_next_question(findings, location_state)
  ├─ STAGE 1: Ensure location_context complete
  │   ├─ If missing: return location question
  │   └─ If complete: continue to STAGE 2
  │
  ├─ STAGE 2: Generate current_differential
  │   └─ Call DifferentialEngine.generate_differential_with_confidence()
  │
  ├─ STAGE 3: Rank unknown features by diagnostic value
  │   ├─ Get unknown_features = all_possible_features - current_findings
  │   ├─ Calculate diagnostic_value for each
  │   ├─ Filter by registry (skip known facts)
  │   └─ Sort by diagnostic_value descending
  │
  └─ STAGE 4: Return top question
      └─ Create question for highest-value feature
```

**New Methods:**
```python
def _ensure_location_complete(
    location_state: LocationState
) -> Optional[Dict]:
    """Return location question if any required field missing"""

def _generate_current_differential(
    findings: Set[str],
    location_context: LocationContext
) -> List[Dict]:
    """Call DifferentialEngine with location context"""

def _rank_by_diagnostic_value(
    unknown_features: Set[str],
    current_differential: List[Dict],
    findings: Set[str],
    location_context: LocationContext,
    registry: ClinicalFactsRegistry
) -> List[Tuple[str, float]]:
    """Return features sorted by diagnostic_value (highest first)"""

def _select_next_question(
    current_findings: Set[str],
    location_state: LocationState,
    clinical_facts_registry: ClinicalFactsRegistry
) -> Dict:
    """New unified question selection"""
```

---

### 4. Diagnostic Feature Map (EXTEND)

**Current:** Maps diagnoses to discriminating features

**New:** Add likelihood calculations

```python
def get_feature_likelihood_given_diagnosis(
    feature: str,
    diagnosis: str
) -> float:
    """
    P(feature | diagnosis)
    
    Examples:
    - P(subpleural_sparing | fibrotic_hp) = 0.95
    - P(subpleural_sparing | uip) = 0.05
    - P(honeycombing | uip) = 0.90
    - P(honeycombing | fibrotic_nsip) = 0.10
    """
```

---

## Data Structures

### LocationContext (EXISTS)
```python
@dataclass
class LocationContext:
    laterality: str
    cranio_caudal: str
    axial_distribution: str
    extent: str
    symmetry: str
    subpleural_sparing: Optional[bool]
```

### DifferentialHypothesis (NEW)
```python
@dataclass
class DifferentialHypothesis:
    diagnosis: str
    confidence: float  # 0-1
    basis: List[str]  # Supporting findings
    conflicts: List[str]  # Conflicting findings
    posterior_probability: float
```

### DiagnosticValueScore (NEW)
```python
@dataclass
class DiagnosticValueScore:
    feature: str
    value: float  # 0-20 scale
    reason: str  # Why this value (which hypotheses it discriminates)
```

---

## Diagnostic Value Calculation Details

### Scale: 0-20

**20+:** Pathognomonic finding (immediately diagnostic)
- honeycombing → UIP

**15-20:** Very high discriminating value
- subpleural_sparing (UIP=0.05 vs HP=0.95)
- centrilobular_nodules (HP=0.9 vs UIP=0.05)

**10-14:** High discriminating value
- basal_predominance (UIP=0.8 vs NSIP=0.4)
- air_trapping (HP=0.85 vs UIP=0.1)

**5-9:** Moderate discriminating value
- consolidation (OP=0.9 vs Infection=0.7)
- pleural_effusion (Infection=0.6 vs UIP=0.2)

**1-4:** Low discriminating value
- pleural_thickening (marginal in most)
- mediastinal_lymphadenopathy (general finding)

**0:** Not discriminating
- Features supporting all hypotheses equally

### Calculation Formula

```
DV(feature) = 
    Σ_{i,j: i<j} Δlikelihood(i,j) × Δconfidence(i,j)

where:
  Δlikelihood(i,j) = |P(feature|H_i) - P(feature|H_j)|
  Δconfidence(i,j) = |conf(H_i) - conf(H_j)|
  
  Only sum over hypothesis pairs where both have conf > 5%
```

---

## Integration Points

### With Existing Systems

#### 1. LocationContext Layer
- **Input:** Location answers from user
- **Output:** LocationContext object
- **Used by:** DifferentialEngine, DiagnosticValueCalculator

#### 2. DifferentialEngine
- **Current:** Returns differential diagnoses
- **Enhanced:** Now also returns confidence scores + basis
- **Called by:** QuestionEngine stage 2

#### 3. DiagnosticFeatureMap
- **Current:** Maps diagnoses to discriminating features
- **Extended:** Add likelihood P(feature | diagnosis)
- **Used by:** DiagnosticValueCalculator

#### 4. ClinicalFactsRegistry
- **Current:** Prevents duplicate questions
- **Role:** Filter out already-known facts before ranking
- **Used by:** QuestionEngine stage 3

#### 5. SyndromeEngine
- **Current:** Detects syndromes from findings
- **Role:** Provides syndrome input to DifferentialEngine
- **Unchanged:** No modifications needed

---

## Example Trace: UIP Case

### Input
```
findings: {honeycombing, traction_bronchiectasis, reticulation, 
           architectural_distortion, basal_predominance}
location_context: {
  laterality: bilateral,
  cranio_caudal: lower,
  axial_distribution: subpleural,
  extent: diffuse,
  symmetry: symmetric,
  subpleural_sparing: false
}
```

### STAGE 2: Generate Current Differential
```
[
  {diagnosis: 'uip', confidence: 0.85, basis: [honeycombing, traction, basal, subpleural], against: [no_air_trapping]},
  {diagnosis: 'fibrotic_nsip', confidence: 0.12, basis: [reticulation], against: [honeycombing]},
  {diagnosis: 'fibrotic_hp', confidence: 0.03, basis: [], against: [honeycombing, no_subpleural_sparing]}
]
```

### STAGE 3: Rank Unknown Features

| Feature | P(feat\|UIP) | P(feat\|NSIP) | P(feat\|HP) | Δ likelihood | Δ confidence | DV |
|---------|-------------|-------------|-----------|-------------|-------------|-----|
| subpleural_sparing | 0.05 | 0.2 | 0.95 | 0.90 | 0.82 | **15** |
| air_trapping | 0.10 | 0.2 | 0.85 | 0.75 | 0.82 | **14** |
| consolidation | 0.1 | 0.3 | 0.05 | 0.25 | 0.73 | **8** |
| pleural_effusion | 0.2 | 0.2 | 0.2 | 0 | 0.73 | **0** |

**Next question:** "Is subpleural_sparing present?" (DV = 15)

---

## Implementation Roadmap

### Phase 1: Data Preparation
1. [ ] Add likelihood values to DiagnosticFeatureMap
2. [ ] Define diagnostic value thresholds
3. [ ] Map feature-diagnosis probabilities from literature

### Phase 2: Core Components
1. [ ] Implement DiagnosticValueCalculator
2. [ ] Enhance DifferentialEngine with confidence scores
3. [ ] Add get_feature_likelihood_given_diagnosis() to DiagnosticFeatureMap

### Phase 3: QuestionEngine Integration
1. [ ] Refactor select_next_question() to use new pipeline
2. [ ] Add _rank_by_diagnostic_value() method
3. [ ] Integrate with LocationContext

### Phase 4: Testing & Validation
1. [ ] Unit tests for diagnostic_value calculation
2. [ ] Integration tests for complete pipeline
3. [ ] Validation against clinical cases

---

## Success Criteria

✅ System asks location questions first (DONE)  
✅ System asks characteristics after location complete (DONE)  
✅ **NEW:** System ranks unknown features by diagnostic_value  
✅ **NEW:** High-value questions appear before low-value ones  
✅ **NEW:** Clinically irrelevant questions (pleural_effusion for UIP) never asked  
✅ **NEW:** Current differential recalculates after each answer  
✅ All 120 tests passing  

---

## Test Cases for Validation

### Case 1: UIP vs NSIP vs HP
```
Current: honeycombing, traction_bronchiectasis, reticulation, 
         architectural_distortion, basal_predominance
         (location: bilateral, lower, subpleural, diffuse, symmetric)

Expected next question (DV):
1. subpleural_sparing (15) ✓ discriminates UIP vs HP
2. air_trapping (14) ✓ discriminates UIP vs HP
3. pleural_effusion (2) ✗ should NOT be asked (low DV)
```

### Case 2: OP vs Infection
```
Current: consolidation, air_bronchogram, ground_glass
         (location: bilateral, lower, peribronchovascular)

Expected next question:
1. organizing_pattern (13) ✓
2. rapid_progression (11) ✓
3. pleural_thickening (1) ✗ should NOT be asked
```

### Case 3: Localized Scar vs UIP
```
Current: reticulation, architectural_distortion
         (location: unilateral, upper, focal)

Expected next question:
1. laterality confirmation (already done in location)
2. traction_bronchiectasis (12) ✓ discriminates focal vs diffuse
3. honeycombing (10) ✓
4. ground_glass (5) ✗ less relevant
```

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Likelihood values incorrect | Use conservative estimates, validate against literature |
| Performance impact (many calculations) | Cache diagnostic values, limit to top-N unknown features |
| Complex probability updates | Start with simple Bayes, add sophistication incrementally |
| Breaking existing tests | Comprehensive unit tests before integration |

---

## Backward Compatibility

- **LocationContext layer:** Already implemented ✓
- **DifferentialEngine changes:** Additive (new return fields)
- **QuestionEngine refactor:** Internal change (same input/output interface)
- **API:** No changes (same request/response format)

---

**Status:** READY FOR IMPLEMENTATION  
**Next Step:** Implement DifferentialEngine confidence scoring + DiagnosticValueCalculator
