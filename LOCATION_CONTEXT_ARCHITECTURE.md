# Location Context Layer — Architectural Plan

**Status:** PLANNING (Not implemented yet)  
**Criticality:** BLOCKING for diagnostic accuracy  
**Date:** 2026-06-22

---

## Problem Statement

Current system diagnoses patterns WITHOUT location information:

```
honeycombing + traction_bronchiectasis
→ Could be UIP, post-inflammatory fibrosis, chronic HP, or fibrotic NSIP
→ System doesn't know WHERE these findings are
→ Falls back to generic checklist questions
```

**Reality in Radiology:**
Location context changes diagnosis completely:
- **Bilateral basal subpleural** → Typical UIP
- **Focal unilateral upper** → Post-inflammatory fibrosis  
- **Upper/mid + air trapping** → Chronic HP
- **Lower symmetric + subpleural sparing** → Fibrotic NSIP

---

## Solution: Location Context Layer

### 1. Data Model

#### LocationContext Structure
```python
@dataclass
class LocationContext:
    """Complete spatial characterization of a finding."""
    
    # REQUIRED: Laterality
    laterality: Literal["right", "left", "bilateral"]
    
    # REQUIRED: Cranio-caudal distribution
    cranio_caudal: Literal["upper", "middle", "lower", "diffuse"]
    
    # REQUIRED: Axial distribution pattern
    axial_distribution: Literal[
        "subpleural",           # At lung periphery
        "peribronchovascular",  # Around bronchi/vessels
        "central",              # Central lung zones
        "diffuse"               # Entire lung
    ]
    
    # REQUIRED: Extent of involvement
    extent: Literal["focal", "multifocal", "diffuse"]
    
    # REQUIRED: Symmetry
    symmetry: Literal["symmetric", "asymmetric", "unilateral"]
    
    # OPTIONAL: Subpleural sparing (important for HP vs UIP)
    subpleural_sparing: Optional[bool]
    
    # METADATA
    source: Literal["user_input", "lung_map", "inferred"]
    confidence: float  # 0.0-1.0 (1.0 = certain, <1.0 = uncertain from questions)
```

#### Enhanced Finding Model
```python
@dataclass
class Finding:
    """Finding with mandatory location context."""
    
    pattern_id: str  # e.g., "honeycombing"
    location_context: LocationContext  # NOW MANDATORY
    characteristics: Dict[str, Any]  # Severity, morphology, etc.
    timestamp: datetime
```

### 2. Question Engine Priority Stack

**NEW PRIORITY HIERARCHY (MUST ENFORCE):**

```
Level 1: LocationContext (MANDATORY FIRST)
├── laterality: "Is this finding on the right, left, or both sides?"
├── cranio_caudal: "Location? Upper lobes / Middle / Lower lobes / Diffuse?"
├── axial_distribution: "Subpleural / Around bronchi / Central / Diffuse?"
├── extent: "Is it focal, multifocal, or diffuse?"
├── symmetry: "Symmetric involvement or asymmetric/unilateral?"
└── subpleural_sparing: "Is there sparing (no findings) at the lung edge?"
                        (Only if HP suspected)

Level 2: PatternCharacteristics (ONLY AFTER LOCATION)
├── honeycombing_size: "Honeycomb size? Small / Medium / Large"
├── honeycombing_density: "Density? Sparse / Moderate / Dense"
├── reticulation_type: "Reticulation pattern? Fine / Coarse"
└── ... (pattern-specific questions)

Level 3: RelatedFindings (ONLY AFTER LEVELS 1-2)
├── traction_bronchiectasis: "Are there traction bronchiectasis?"
├── air_trapping: "Is there air trapping / mosaic attenuation?"
└── ... (other related findings)

Level 4: DiagnosticHypotheses (ONLY AFTER LEVELS 1-3)
├── differential candidates
├── discriminating features
└── supporting/excluding findings
```

### 3. Workflow Changes

**CURRENT (Wrong):**
```
Finding selected
  ↓
Related findings checklist
  ↓
Syndrome detection
  ↓
Diagnosis
```

**NEW (Correct):**
```
Finding selected
  ↓
COLLECT LocationContext (Questions)
  ↓
Pattern characteristics (Questions)
  ↓
Related findings (Only diagnostic ones)
  ↓
Syndrome detection (Location-aware)
  ↓
Diagnosis
```

### 4. Modified Components

#### A. Question Engine Changes

**New Method: `select_location_questions()`**
```python
def select_location_questions(self, finding: Finding) -> Optional[Question]:
    """
    Priority order for LocationContext questions.
    
    MUST ask in this order:
    1. laterality (right/left/bilateral)
    2. cranio_caudal (upper/middle/lower/diffuse)
    3. axial_distribution (subpleural/peribronchovascular/central/diffuse)
    4. extent (focal/multifocal/diffuse)
    5. symmetry (symmetric/asymmetric/unilateral)
    6. subpleural_sparing (if HP suspected)
    
    Return: Next unanswered location question
    Return None: LocationContext complete
    """
```

**Modified Method: `select_next_question()`**
```python
def select_next_question(self, findings: Set[Finding]) -> Question:
    # NEW LAYER 1: Location questions
    location_q = self.select_location_questions(findings)
    if location_q:
        return location_q  # PRIORITY 1
    
    # LAYER 2: Characteristic questions
    char_q = self.select_characteristic_questions(findings)
    if char_q:
        return char_q
    
    # LAYER 3: Related findings
    related_q = self.select_related_findings_questions(findings)
    if related_q:
        return related_q
    
    # LAYER 4: Diagnostic hypothesis
    diagnostic_q = self.select_discriminating_questions(findings)
    return diagnostic_q
```

#### B. Syndrome Engine Changes

**Location-Aware Pattern Recognition:**

```python
def detect_syndromes(self, findings: Set[Finding]) -> Dict:
    """
    NOW uses LocationContext to disambiguate patterns.
    
    Same pattern with different locations = different syndromes.
    """
    detected = []
    
    for finding in findings:
        # Extract pattern + location
        pattern = finding.pattern_id
        location = finding.location_context
        
        # Pattern + Location → Syndrome
        if pattern == 'honeycombing':
            if location.cranio_caudal == 'lower' and location.laterality == 'bilateral':
                detected.append('typical_uip_pattern')
            elif location.extent == 'focal' and location.laterality == 'unilateral':
                detected.append('localized_fibrotic_scar_pattern')
            elif location.cranio_caudal == 'upper' and location.axial_distribution == 'peribronchovascular':
                detected.append('chronic_hp_pattern')
        
        # ... (similar for other patterns)
    
    return detected
```

**New Syndrome Rules (Location-Based):**

```
typical_uip_pattern:
  required:
    - pattern: honeycombing OR traction_bronchiectasis
    - location.cranio_caudal: lower
    - location.axial_distribution: subpleural
    - location.laterality: bilateral
    - location.symmetry: symmetric

localized_fibrotic_scar_pattern:
  required:
    - pattern: reticulation OR architectural_distortion
    - location.extent: focal
    - location.laterality: unilateral OR asymmetric
    - location.cranio_caudal: upper OR middle

chronic_hp_pattern:
  required:
    - pattern: honeycombing OR reticulation
    - location.cranio_caudal: upper OR middle
    - findings: air_trapping OR centrilobular_nodules

fibrotic_nsip_pattern:
  required:
    - pattern: ground_glass AND reticulation
    - location.cranio_caudal: lower
    - location.symmetry: symmetric
    - optional: location.subpleural_sparing = true
```

#### C. Differential Engine Changes

**Location-Aware Preliminary Diagnosis:**

```python
def generate_differential(self, findings: Set[Finding]) -> Dict:
    """
    Uses location context to generate more accurate preliminary diagnoses.
    """
    # Preliminary diagnoses MUST consider location
    preliminary = []
    
    for finding in findings:
        location = finding.location_context
        pattern = finding.pattern_id
        
        # Location context shifts diagnosis probability
        if pattern == 'honeycombing':
            base_prob = {'uip': 0.7, 'nsip': 0.15, 'hp': 0.1, 'scar': 0.05}
            
            if location.cranio_caudal == 'lower' and location.laterality == 'bilateral':
                # Typical UIP presentation
                base_prob = {'uip': 0.9, 'nsip': 0.08, 'hp': 0.01, 'scar': 0.01}
            elif location.extent == 'focal' and location.laterality == 'unilateral':
                # Localized scarring
                base_prob = {'scar': 0.85, 'uip': 0.05, 'nsip': 0.05, 'hp': 0.05}
            elif location.cranio_caudal == 'upper' and any([...]):
                # HP presentation
                base_prob = {'hp': 0.7, 'uip': 0.15, 'nsip': 0.1, 'scar': 0.05}
    
    # Use base_prob for diagnosis ordering
    return sorted_by_probability(preliminary)
```

### 5. Data Flow Integration

#### Phase 1: Question-Based (Current)
```
User clicks "honeycombing"
  ↓
System asks location questions:
  "Which side?"
  "Which level?"
  "Subpleural?"
  "Symmetric?"
  ↓
LocationContext collected
  ↓
Enhanced Finding created with LocationContext
  ↓
Rest of workflow proceeds
```

#### Phase 2: Lung Map Integration (Future)
```
User clicks lung zone on map
  ↓
Metadata includes automatic LocationContext:
  - Coordinates → Anatomical location
  - Zone → laterality, cranio_caudal, axial_distribution
  ↓
Finding + LocationContext auto-populated
  ↓
Questions skipped (location known)
  ↓
Pattern characteristics questions only
```

### 6. Implementation Checklist

#### Step 1: Data Model
- [ ] Create `LocationContext` dataclass
- [ ] Create `Finding` dataclass with mandatory LocationContext
- [ ] Update type hints across codebase

#### Step 2: Question Engine
- [ ] Implement `select_location_questions()`
- [ ] Implement question template library for location questions
- [ ] Modify `select_next_question()` to enforce priority stack
- [ ] Add location context validation

#### Step 3: Syndrome Engine
- [ ] Rewrite syndrome rules to include location requirements
- [ ] Create location-aware pattern matching logic
- [ ] Update `detect_syndromes()` to use location context
- [ ] Test with location-specific test cases

#### Step 4: Differential Engine
- [ ] Add location-aware preliminary diagnosis
- [ ] Update diagnosis probability weighting
- [ ] Integrate with new syndrome detection

#### Step 5: Testing
- [ ] Unit tests for LocationContext questions
- [ ] Integration tests for Location + Pattern → Syndrome
- [ ] End-to-end workflow tests
- [ ] Edge cases (bilateral asymmetric, focal diffuse, etc.)

#### Step 6: Backward Compatibility
- [ ] Handle existing findings without location (infer or ask)
- [ ] Migration path for stored findings
- [ ] API versioning if needed

### 7. Question Templates (Location Layer)

```python
LOCATION_QUESTIONS = {
    'laterality': {
        'question': 'Какая локализация? (Which side?)',
        'options': [
            {'label': 'Справа (Right)', 'value': 'right'},
            {'label': 'Слева (Left)', 'value': 'left'},
            {'label': 'Двусторонне (Bilateral)', 'value': 'bilateral'},
        ]
    },
    'cranio_caudal': {
        'question': 'Какой уровень? (Which level?)',
        'options': [
            {'label': 'Верхние доли (Upper)', 'value': 'upper'},
            {'label': 'Средний уровень (Middle)', 'value': 'middle'},
            {'label': 'Нижние доли (Lower)', 'value': 'lower'},
            {'label': 'Диффузно (Diffuse)', 'value': 'diffuse'},
        ]
    },
    # ... (more location questions)
}
```

### 8. Migration Path

**Week 1-2: Data Model**
- Define LocationContext, Finding structures
- No breaking changes to existing code

**Week 3-4: Question Engine**
- Add location question selection
- Test with manual location input

**Week 5-6: Syndrome Engine**
- Rewrite rules with location requirements
- Validate against test cases

**Week 7-8: Integration & Testing**
- Full workflow testing
- Edge case handling
- Documentation

**Future: Lung Map Integration**
- Replace location questions with map clicks
- Auto-populate LocationContext from coordinates

---

## Success Criteria

✅ honeycombing alone → collects location context before asking related findings  
✅ Same pattern + different locations → different syndrome detection  
✅ Syndrome detection uses location as primary discriminator  
✅ Question priority enforced: location → characteristics → related → diagnostic  
✅ All tests passing with location-aware logic  
✅ 100% of findings have valid LocationContext  

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Breaking existing code | Gradual migration with API versioning |
| Complex location rules | Start simple, expand with experience |
| User friction (more questions) | Pre-populate from lung map when available |
| Type safety | Strict validation of LocationContext |
| Backward compatibility | Infer location from patterns if missing |

---

## Future Enhancement: Lung Map Integration

Once location context layer is stable:
1. Integrate interactive lung map
2. User clicks zone → auto-populate location metadata
3. Questions reduced (location known from click)
4. More precise diagnosis from anatomical coordinates
5. Proper 3D representation of findings

---

**Next Phase:** Implement LocationContext layer following this plan, starting with data model and question engine.
