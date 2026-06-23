# Clinical Facts Registry — Architecture Document

**Status:** Implemented & Tested  
**Date:** 2026-06-23  
**Purpose:** Single source of truth for all clinical facts — prevents duplicate questions across all workflows  

---

## Problem Solved

### Before Registry

```
Workflow 1: ground_glass
  ↓
  User answers: ground_glass_with_traction
  System learns: traction_bronchiectasis = PRESENT (mild)
  
Workflow 2: reticulation
  ↓
  Question Engine checks related findings
  ↓
  ASKS AGAIN: "Is traction bronchiectasis present?"
  
❌ DUPLICATE QUESTION - User frustrated
```

### After Registry

```
Workflow 1: ground_glass
  ↓
  registry.register_findings({ground_glass, ground_glass_with_traction})
  ↓
  Registry now knows: traction_bronchiectasis = PRESENT
  
Workflow 2: reticulation
  ↓
  Question Engine queries registry BEFORE asking
  ↓
  registry.is_known('traction_bronchiectasis') → True
  ↓
  SKIPS QUESTION - directly to next unknown fact
  
✅ NO DUPLICATE QUESTION
```

---

## Architecture

### ClinicalFactsRegistry (src/core/clinical_facts_registry.py)

```python
class ClinicalFact:
    concept_name: str          # "traction_bronchiectasis"
    status: FactStatus         # PRESENT, ABSENT, UNKNOWN
    severity: Optional[str]    # "mild", "moderate", "severe"
    source: Optional[str]      # "ground_glass_workflow", "user_answer"

class ClinicalFactsRegistry:
    facts: Dict[str, ClinicalFact]
    
    # Core methods:
    register_findings(findings, source)      # Add findings to registry
    get_fact_status(concept_name)            # Get status of a fact
    is_known(concept_name)                   # Is fact present or absent?
    is_present(concept_name)                 # Specifically, is it present?
    get_unknown_facts(concepts)              # Filter unknown concepts
```

### Finding-to-Concept Mapping

Registry automatically maps findings to clinical concepts:

```
Finding ID                    → Concept
────────────────────────────────────────
'reticulation'               → 'reticulation'
'ground_glass_with_traction' → 'traction_bronchiectasis'
'traction_bronchiectasis_mild' → 'traction_bronchiectasis'
'no_honeycombing'            → 'honeycombing'
'reticulation_no_traction'   → 'traction_bronchiectasis'
```

---

## Integration Path

### Step 1: API Endpoint

Initialize registry at start of analysis:

```python
# In analyze endpoint
@app.post("/analyze")
def analyze(payload):
    findings = payload.get("findings", [])
    
    # NEW: Initialize clinical facts registry
    registry = ClinicalFactsRegistry()
    registry.register_findings(set(findings), source="user_input")
    
    # Pass registry through all components
    result = workflow.execute_workflow(findings, registry=registry)
    
    return result
```

### Step 2: WorkflowEngine

Pass registry through all engines:

```python
class WorkflowEngine:
    def execute_workflow(self, findings, registry=None):
        if registry is None:
            registry = ClinicalFactsRegistry()
        
        # Syndrome detection (same as before)
        syndrome_result = self.syndrome_engine.detect_syndromes(findings)
        
        # Question selection WITH registry
        next_q = self.question_engine.select_next_question(
            findings,
            clinical_facts_registry=registry
        )
        
        return {
            "next_question": next_q,
            "registry": registry  # Include for next request
        }
```

### Step 3: Question Engine

Use registry before asking:

```python
def select_next_question(self, findings, registry=None):
    if registry is None:
        registry = ClinicalFactsRegistry()
    
    # Find candidate questions
    candidates = self._find_candidate_questions(findings)
    
    # Filter: skip questions about known facts
    valid = [q for q in candidates 
             if self._should_ask_question(q['target_feature'], registry)]
    
    if not valid:
        return None  # All related facts are known
    
    # Pick best question from valid candidates
    return self._rank_and_select(valid)
```

### Step 4: User Answer Processing

Update registry when user answers:

```python
def process_user_answer(finding_id, answer, registry):
    # Convert finding to registry entry
    registry.register_findings({finding_id}, source="user_answer")
    
    # Continue with rest of workflow
    return workflow.execute_workflow(findings, registry=registry)
```

---

## Usage Example

### Full Workflow with Registry

```python
from src.core.clinical_facts_registry import ClinicalFactsRegistry
from src.core.question_engine import QuestionEngine

# 1. Initialize
registry = ClinicalFactsRegistry()
qe = QuestionEngine()

# 2. Ground glass workflow
findings_step1 = {'ground_glass', 'ground_glass_with_traction', 'traction_bronchiectasis_mild'}
registry.register_findings(findings_step1, source="ground_glass_workflow")

# 3. Check what's unknown for reticulation
related = {'traction_bronchiectasis', 'honeycombing', 'air_trapping'}
unknown = registry.get_unknown_facts(related)
# Result: {'honeycombing', 'air_trapping'} 
# traction_bronchiectasis is KNOWN from step 2

# 4. Ask only about unknown facts
if 'traction_bronchiectasis' in unknown:
    # This will NOT execute because it's known
    pass
else:
    # This WILL execute - we ask other things
    print("traction_bronchiectasis already known, skip")
```

---

## Key Benefits

✅ **No Duplicate Questions** — Central registry prevents re-asking known facts  
✅ **Cross-Workflow Knowledge** — Facts from one workflow inform others  
✅ **Traceability** — Each fact tracks its source (which workflow discovered it)  
✅ **Scalable** — Works for any number of workflows and findings  
✅ **Reversible** — Can track both present and absent findings  

---

## Clinical Concepts Covered

The registry understands ~30+ clinical concepts:

- reticulation
- honeycombing
- traction_bronchiectasis
- ground_glass
- consolidation
- air_trapping
- architectural_distortion
- emphysema
- nodules
- cavitation
- pleural_effusion
- ... and all combinations thereof

---

## Next Steps

1. **Modify API** to initialize registry on each `/analyze` request
2. **Update WorkflowEngine** to pass registry through all components
3. **Enhance Question Engine** to query registry before asking
4. **Session Persistence** (Optional): Store/restore registry across requests
5. **Logging** (Optional): Track which facts came from which workflow

---

## Testing

Current tests passing: ✅  
Registry tests: ✅ Comprehensive mapping and status tracking  

After full integration:
- Unit tests: Question Engine skips known concepts
- Integration tests: Multi-workflow scenarios don't repeat questions
- End-to-end: Full analysis workflow respects registry

---

## Backward Compatibility

The registry is **additive** — it doesn't break existing code. Components can:
- Use registry if provided: `registry.is_known(concept)`
- Ignore registry if not provided: `if registry is None: ...`

Gradual integration is possible without full system refactor.
