# Architecture Trace: Location → Diagnostic Engine Disconnect

## Problem Statement

**Input:** Ground glass + focal + unilateral + upper + asymmetric  
**Expected behavior:** Suppress diffuse ILD, ask about consolidation/reticulation/etc.  
**Actual behavior:** Immediately discriminate UIP vs HP vs NSIP  

**Root cause:** Location context is collected but NOT integrated into diagnostic reasoning.

---

## Complete Execution Trace

### STEP 1: Frontend → API Request

**Frontend sends:**
```json
{
  "findings": ["ground_glass_predominance"],
  "location_response": {
    "location_field": "laterality",
    "value": "right"
  },
  "location_state": {
    "answered_fields": ["laterality"],
    "location_context": {
      "laterality": "right",
      "cranio_caudal": null,
      "axial_distribution": null,
      "extent": null,
      "symmetry": null
    }
  }
}
```

**After full location answers:**
```json
{
  "findings": ["ground_glass_predominance"],
  "location_state": {
    "answered_fields": ["laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"],
    "location_context": {
      "laterality": "right",           ← UNILATERAL
      "cranio_caudal": "upper",        ← FOCAL DISTRIBUTION
      "axial_distribution": "subpleural",
      "extent": "focal",               ← SMALL AREA
      "symmetry": "asymmetric"         ← NOT BILATERAL
    }
  }
}
```

---

### STEP 2: API Endpoint Processing

**File:** `src/api/main.py`  
**Endpoint:** `POST /analyze`  
**Lines:** 217-295

```python
async def analyze(request: AnalysisRequest):
    findings_set = set(request.findings)  # = {"ground_glass_predominance"}
    
    # Initialize location state
    location_state = LocationState()
    
    # Lines 256-269: Restore location state from request
    if request.location_state:
        location_context_data = request.location_state.location_context
        location_state.location_context = LocationContext(
            laterality="right",           # ← STORED
            cranio_caudal="upper",        # ← STORED
            axial_distribution="subpleural",  # ← STORED
            extent="focal",               # ← STORED
            symmetry="asymmetric"         # ← STORED
        )
        location_state.answered_fields = {
            "laterality", "cranio_caudal", 
            "axial_distribution", "extent", "symmetry"
        }
    
    # Line 295: Execute workflow with location_state
    workflow_result = workflow_engine.execute_workflow(
        findings_set,
        registry=registry,
        location_state=location_state  # ← PASSED
    )
```

**Status:** Location context PROPERLY STORED and PASSED ✓

---

### STEP 3: WorkflowEngine Entry Point

**File:** `src/core/workflow_engine.py`  
**Method:** `execute_workflow(findings, registry, location_state)`  
**Lines:** 60-166

```python
def execute_workflow(self, findings, registry=None, location_state=None):
    # Line 60: Receive findings and location_state
    findings = set(findings)  # = {"ground_glass_predominance"}
    location_state = location_state or LocationState()  # = LocationState with answers
    
    # Line 85: Calculate evidence scores
    # ⚠️ CRITICAL: Does NOT pass location_state
    evidence_scores = self.evidence_engine.recalculate(findings)
    
    # evidence_scores = [
    #     DiagnosticScore(diagnosis="probable_uip", score=8.0, ...),
    #     DiagnosticScore(diagnosis="fibrotic_hp", score=8.0, ...),
    #     DiagnosticScore(diagnosis="fibrotic_nsip", score=8.0, ...),
    # ]
    
    # Line 86: Convert to differential
    differential_early = self._convert_evidence_to_differential(evidence_scores)
    # = {"primary_candidate": "probable_uip", "alternative_candidates": [...]}
    
    # Line 89: Select next question
    # ⚠️ CRITICAL: Passes location_state but NOT location's clinical meaning
    next_question = self.question_engine.select_next_question(
        current_findings=findings,  # = {"ground_glass_predominance"}
        pattern_state={},
        clinical_facts_registry=registry,
        differential=differential_early,  # ← Treats all ILD equally
        location_state=location_state,    # ← Passed but not acted upon
        evidence_scores=evidence_scores
    )
```

**Status:** Location state PASSED but clinical meaning NOT EXTRACTED ✗

---

### STEP 4: EvidenceEngine - Where Location Is Lost

**File:** `src/core/diagnostic_evidence_engine.py`  
**Method:** `recalculate(findings)`  
**Lines:** 30-50

```python
def recalculate(self, findings):
    """
    Recalculate differential based on findings.
    
    ⚠️ SIGNATURE: Only takes findings, NOT location_state
    """
    
    # Line 35: Get all diagnoses
    diagnoses = list(DIAGNOSTIC_EVIDENCE_MAP.keys())
    
    scores = []
    for diagnosis in diagnoses:
        # Calculate score based ONLY on findings
        # Does NOT consider location
        score = 0
        evidence = get_evidence_for_diagnosis(diagnosis)
        
        # Only looks at findings, not location context
        for finding in findings:  # = {"ground_glass_predominance"}
            if finding in evidence.get("supporting", {}):
                score += evidence["supporting"][finding]
            elif finding in evidence.get("opposing", {}):
                score += evidence["opposing"][finding]
        
        scores.append(DiagnosticScore(
            diagnosis=diagnosis,
            score=score,
            supporting_features=[...],
            opposing_features=[...]
        ))
    
    return scores
```

**Status:** Location context COMPLETELY IGNORED ✗✗✗

**Why:** EvidenceEngine signature doesn't include location_state parameter.

---

### STEP 5: Evidence Scoring Without Location Context

**Current calculation:**
```
For ground_glass_predominance:

probable_uip:
  - ground_glass_predominance: -6 (opposing)
  - Score = -6

fibrotic_hp:
  - ground_glass_predominance: 0 (not mapped)
  - Score = 0

fibrotic_nsip:
  - ground_glass_predominance: +8 (supporting)
  - Score = +8
```

**What SHOULD happen with focal + unilateral:**
```
Focal + unilateral ground glass

→ This is NOT diffuse ILD

→ Not probable_uip (requires diffuse basal)
→ Not fibrotic_hp (requires diffuse distribution)
→ Not fibrotic_nsip (requires symmetric)

→ This is LOCALIZED PROCESS

→ Differential: consolidation? infection? nodule? localized scar?

→ NOT UIP/HP/NSIP until we determine if diffuse
```

**Location-aware scoring SHOULD be:**
```
Location context: focal, unilateral, asymmetric, upper

→ SUPPRESS diffuse ILD diagnoses
→ BOOST localized process diagnosis
→ CHANGE differential completely
```

**Status:** Location suppression logic NOT IMPLEMENTED ✗✗✗

---

### STEP 6: QuestionEngine Launch

**File:** `src/core/question_engine.py`  
**Method:** `select_next_question(..., location_state, evidence_scores)`  
**Lines:** 96-200

```python
def select_next_question(
    self,
    current_findings,  # = {"ground_glass_predominance"}
    location_state,    # = LocationState with focal/unilateral/asymmetric
    evidence_scores,   # = [UIP:0, HP:0, NSIP:+8] (unchanged by location)
    ...
):
    
    # Line 135-142: TIER 1 Location questions
    if current_findings:
        if not location_state.is_location_complete():
            return self._select_location_question(location_state)
    
    # Lines 144-170: TIER 2 Pattern characteristics
    # (skipped since only ground_glass, no characteristics in pattern_state)
    
    # Lines 172-182: TIER 2 High-value discriminators
    if differential:
        # ⚠️ LAUNCHES ILD DISCRIMINATORS
        high_value_q = self._select_high_value_discriminator(
            current_findings,
            differential,  # ← Still treats as diffuse ILD
            clinical_facts_registry
        )
        
        if high_value_q:
            # Returns: air_trapping? mosaic_attenuation? centrilobular_nodules?
            return high_value_q
```

**Status:** Location-aware syndrome formation NOT implemented ✗✗✗

**Why:** QuestionEngine receives location_state but doesn't use it to filter discriminators.

---

## Data Flow Diagram: Where Location Is Lost

```
Frontend
  ↓
  Sends: location_response + location_state
  ↓
API /analyze
  ↓
  Stores location properly ✓
  ↓
WorkflowEngine.execute_workflow()
  ↓
  Receives location_state ✓
  ↓
  ⚠️ Does NOT pass to EvidenceEngine
  ↓
EvidenceEngine.recalculate(findings)
  ↓
  ⚠️ Signature: recalculate(findings) only
  ⚠️ No location_state parameter
  ⚠️ Returns scores unchanged by location
  ↓
QuestionEngine.select_next_question()
  ↓
  Receives location_state ✓
  ⚠️ But doesn't use it to modify discriminators
  ⚠️ Launches ILD discriminators regardless
  ↓
Returns: "Which ILD is this?"
  ↓
User: "But it's focal and unilateral!"
```

---

## Root Causes (5 Architecture Gaps)

### GAP 1: EvidenceEngine Ignores Location

**File:** `src/core/diagnostic_evidence_engine.py`  
**Current signature:**
```python
def recalculate(self, findings):  # ← NO location_state
```

**Should be:**
```python
def recalculate(self, findings, location_context=None):
    # Apply location-aware suppression/boosting
```

**Impact:** Scores calculated as if all ILD is diffuse.

---

### GAP 2: Location-Aware Diagnosis Suppression Not Implemented

**Missing logic:**
```python
# Should exist but doesn't:
def _apply_location_modifiers(self, scores, location_context):
    """
    Suppress diagnoses that don't match location pattern.
    
    Examples:
    - Focal + unilateral → suppress probable_uip (needs diffuse)
    - Focal + upper → suppress fibrotic_nsip (needs symmetric lower)
    - Asymmetric → suppress all symmetric-required diagnoses
    """
    
    if location_context.extent == "focal" and location_context.laterality == "unilateral":
        # These scores don't make sense for localized disease
        scores["probable_uip"] *= 0.1  # Suppress by 90%
        scores["fibrotic_nsip"] *= 0.1
        # Boost localized_process likelihood
    
    return scores
```

**Missing:** This entire category of logic.

---

### GAP 3: QuestionEngine Doesn't Check Location Before Launching ILD Discriminators

**File:** `src/core/question_engine.py`  
**Missing check:**
```python
def select_next_question(...):
    # Should check FIRST:
    
    if location_state and self._is_localized_pattern(location_state):
        # Don't ask ILD discriminators
        # Ask localization-specific questions instead
        return self._select_localization_questions()
    
    # Only if widespread:
    if self._is_diffuse_pattern(location_state):
        return self._select_ibd_discriminators()
```

**Current:** No such check exists.

---

### GAP 4: Syndrome Formation Layer Not Implemented

**Missing entirely:**
```python
class SyndromeFormationEngine:
    def classify_from_location(self, location_context):
        """
        Classify syndrome based on location.
        
        Examples:
        - Focal → LocalizedProcess
        - Bilateral symmetric lower → PossibleILD
        - Asymmetric focal → LocalizedProcess
        """
```

**Impact:** No way to distinguish diffuse vs localized before launching discriminators.

---

### GAP 5: Location-to-Finding Conversion Incomplete

**Current state:**
```python
# Location answers stored in location_state object
# But NOT converted to findings that EvidenceEngine uses

location_state = {
    "laterality": "right",      # ← Stored
    "extent": "focal",          # ← Stored
    "symmetry": "asymmetric"    # ← Stored
}

findings = {"ground_glass_predominance"}  # ← Location NOT included

# Should include:
findings = {
    "ground_glass_predominance",
    "location_laterality_unilateral",
    "location_extent_focal",
    "location_symmetry_asymmetric"
}
```

**Impact:** EvidenceEngine never sees location as evidence.

---

## Why System Still Launches ILD Discriminators

### Sequence of Events

1. **User inputs:** ground_glass + focal + unilateral + asymmetric

2. **EvidenceEngine sees:** Only ground_glass_predominance
   - Doesn't know it's focal/unilateral
   - Calculates as if diffuse
   - Returns: probably_uip=0, fibrotic_hp=0, fibrotic_nsip=8

3. **Differential:** "This looks like NSIP"

4. **QuestionEngine:**
   - Receives location_state (focal, unilateral)
   - But differential already says "diffuse ILD"
   - No syndrome classification exists
   - Launches: "air_trapping? mosaic_attenuation? centrilobular_nodules?"

5. **User:** "But it's focal!"

6. **System:** "Your focal ground glass might have hidden air_trapping..."

---

## Clinical vs. Architectural Understanding

### Radiologist's Brain
```
Ground glass + focal + unilateral
    ↓
Pattern: Localized inflammatory process
    ↓
Questions: Consolidation? Infection? Nodule? Scar?
    ↓
NOT "Is this UIP or HP?"
```

### Current System's Brain
```
Ground glass (focal/unilateral ignored)
    ↓
Evidence scores: probable_uip=?, fibrotic_hp=?, fibrotic_nsip=8
    ↓
Questions: air_trapping? mosaic? centrilobular?
    ↓
Assumes diffuse ILD despite location
```

---

## Architecture Disconnect Summary

| Layer | Location Data | Status | Problem |
|-------|---|---|---|
| **API** | Receives ✓ | Stored ✓ | None |
| **WorkflowEngine** | Receives ✓ | Passed ✓ | Not forwarded to Evidence |
| **EvidenceEngine** | Never receives ✗ | Not available ✗ | Doesn't accept location parameter |
| **QuestionEngine** | Receives ✓ | Stored ✓ | Not used to filter discriminators |
| **SyndromeFormation** | Should receive | Doesn't exist ✗ | Missing entire layer |
| **LocationSuppression** | Should apply | Doesn't exist ✗ | Missing diagnosis suppression logic |

---

## Required Fixes (Not Implemented)

### Fix 1: Update EvidenceEngine Signature
```python
# NOW:
def recalculate(self, findings):

# SHOULD BE:
def recalculate(self, findings, location_context=None):
    # Apply location modifiers
```

### Fix 2: Implement Syndrome Formation
```python
class SyndromeFormationEngine:
    def classify(self, location_context, primary_pattern):
        if location_context.extent == "focal":
            return "localized_process"
        elif location_context.symmetry == "symmetric" and \
             location_context.cranio_caudal == "lower":
            return "diffuse_ild_pattern"
```

### Fix 3: Location-Aware Question Selection
```python
def select_next_question(...):
    # NEW: Check location before launching discriminators
    if self._is_localized(location_state):
        return self._select_localization_questions()
```

### Fix 4: Location-to-Evidence Conversion
```python
# Convert location answers to findings
location_findings = self._convert_location_to_findings(location_state)
all_findings = findings.union(location_findings)

# Pass to evidence engine
evidence_scores = evidence_engine.recalculate(all_findings, location_state)
```

---

## Conclusion

**Location context IS collected and stored, but ARCHITECTURALLY DISCONNECTED from diagnostic reasoning.**

The system treats location as "nice to have UI context" rather than "critical diagnostic evidence."

**The clinical error:** focal + unilateral ground glass should DRAMATICALLY change differential reasoning, but current architecture has no mechanism to do this.

**Next steps:** Implement Syndrome Formation Layer to bridge this architectural gap.

---

## Exact Code Locations Involved

| Component | File | Method | Issue |
|-----------|------|--------|-------|
| API receives location | src/api/main.py | analyze() | Line 256-269: receives properly |
| API passes to workflow | src/api/main.py | analyze() | Line 295: passes properly |
| Workflow doesn't forward | src/core/workflow_engine.py | execute_workflow() | Line 85: calls evidence WITHOUT location |
| Evidence ignores location | src/core/diagnostic_evidence_engine.py | recalculate() | Line 30: signature has no location param |
| Question engine receives location | src/core/question_engine.py | select_next_question() | Line 102-103: receives but doesn't use |
| No syndrome formation | (doesn't exist) | — | Missing entire layer |
| No location suppression | (doesn't exist) | — | Missing entire layer |

---

**Status:** Architecture trace complete. All gaps identified. No fixes applied.
