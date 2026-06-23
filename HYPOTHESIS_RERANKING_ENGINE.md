# Hypothesis Re-ranking Engine - Architectural Plan

**Date:** 2026-06-22  
**Status:** ARCHITECTURAL PLAN (NOT IMPLEMENTED)  
**Criticality:** CRITICAL - ENABLES DYNAMIC DIAGNOSIS UPDATES  
**Scope:** Recalculate differential after each new finding

---

## Problem Statement

Differential diagnosis is calculated **once** and **never updated** as new findings are gathered. This breaks the diagnostic reasoning pipeline.

### Evidence

```
Finding sequence with timestamps:

T1: findings = {honeycombing, traction_bronchiectasis}
    differential = [UIP (0.85), NSIP (0.12), HP (0.03)]

T2: User answers: air_trapping = yes
    findings = {honeycombing, traction_bronchiectasis, air_trapping, mosaic_attenuation}
    differential = [UIP (0.85), NSIP (0.12), HP (0.03)] ❌ WRONG
    Expected = [HP (0.75+), NSIP (0.15), UIP (0.05-)]

T3: User answers: no_centrilobular_nodules
    findings = {honeycombing, traction, air_trapping, mosaic_attenuation, no_centrilobular_nodules}
    differential = [UIP (0.85), NSIP (0.12), HP (0.03)] ❌ STILL WRONG
    Expected = [NSIP (0.50+), HP (0.30), UIP (0.15)]
```

### Why This Breaks Diagnosis

**Current behavior:** Questions selected based on outdated confidence scores
- At T1: System asks about features discriminating UIP vs NSIP (correct for T1)
- At T2: System still asks UIP vs NSIP questions (WRONG - now should ask UIP vs HP)
- At T3: System still uses outdated scores (completely diverged from reality)

---

## Current Architecture - Where Differential Lives

### 1. Single Calculation Point

**workflow_engine.py (line 67):**
```python
differential_early = self.differential_engine.generate_differential(findings, [])
```

**workflow_engine.py (line 82):**
```python
differential_result = self.differential_engine.generate_differential(
    findings, detected_syndromes
)
```

**Problem:** Called only twice in `execute_workflow()`:
- Once at start (before syndromes detected)
- Once at end (after all syndromes detected)
- **Never in response to user input**

### 2. Question Selection Uses Static Differential

**question_engine.py (line 165-174):**
```python
if differential:
    discriminating_q = self._select_discriminating_question(
        current_findings,
        differential,  ← Same differential from LAST call, never updated
        pattern_state,
        clinical_facts_registry
    )
```

### 3. Data Flow (BROKEN)

```
workflow_engine.execute_workflow(findings)
  ├─ Generate differential_early (ONCE)
  ├─ Call question_engine.select_next_question(differential=differential_early)
  │   ├─ Uses differential_early for question selection
  │   └─ Returns question based on OLD confidence scores
  ├─ [User answers question, findings updated in frontend]
  ├─ [Next request arrives with NEW findings]
  └─ Call question_engine.select_next_question(differential=differential_early) ← SAME OBJECT
      └─ Still using original differential!
      
Result: Finding doesn't change diagnosis ranking
```

---

## Solution: Hypothesis Re-ranking Engine

### Architecture

```
┌──────────────────────────────────┐
│ Workflow Request (findings set)   │
│ {honeycombing, air_trapping, ...}│
└────────────┬──────────────────────┘
             │
             ↓
┌──────────────────────────────────────────────────────────┐
│ Hypothesis Re-ranking Engine                             │
│                                                          │
│ Input: current_findings + location_context              │
│                                                          │
│ Process:                                                 │
│ 1. Detect syndromes from findings                        │
│ 2. Calculate P(diagnosis | findings) for EACH diagnosis │
│ 3. Re-rank by posterior probability                      │
│ 4. Update confidence scores                             │
│                                                          │
│ Output: Updated differential with NEW rankings          │
└────────────┬──────────────────────────────────────────────┘
             │
             ↓
┌──────────────────────────────────────────────────────────┐
│ Question Engine                                          │
│ - Receives FRESH differential (just calculated)         │
│ - Selects questions based on CURRENT hypothesis ranking │
│ - Discriminates between CURRENT leaders, not old ones   │
└──────────────────────────────────────────────────────────┘
```

### 1. Core Engine

```python
class HypothesisRerankingEngine:
    """Recalculates differential after each finding."""
    
    def __init__(self, differential_engine, syndrome_engine, feature_map):
        self.differential_engine = differential_engine
        self.syndrome_engine = syndrome_engine
        self.feature_map = feature_map
    
    def recalculate_differential(
        self,
        current_findings: Set[str],
        location_context: LocationContext,
        previous_differential: Optional[List[Dict]] = None
    ) -> List[DifferentialHypothesis]:
        """
        Recalculate differential based on CURRENT findings.
        
        Algorithm:
        1. Detect syndromes from current findings
        2. For each diagnosis in consideration set:
           a. Get prior probability P(diagnosis)
           b. Calculate likelihood P(findings | diagnosis)
           c. Apply Bayes: P(diagnosis | findings) = P(findings | diagnosis) × P(diagnosis)
           d. Normalize to sum to 1.0
        3. Re-rank by posterior probability
        4. Return updated differential
        
        Args:
            current_findings: ALL findings gathered so far
            location_context: Spatial metadata for findings
            previous_differential: Optional - for incremental updates
        
        Returns:
            List[DifferentialHypothesis] sorted by confidence descending
        """
        
        # Step 1: Detect syndromes from CURRENT findings
        syndromes = self.syndrome_engine.detect_syndromes(current_findings)
        
        # Step 2: Calculate posterior for each diagnosis
        posteriors = {}
        
        for diagnosis in ALL_DIAGNOSES:  # UIP, NSIP, HP, OP, Infection, etc.
            
            # Get prior P(diagnosis)
            prior = self._get_prior_probability(diagnosis)
            
            # Get likelihood P(findings | diagnosis)
            likelihood = self._calculate_likelihood(
                diagnosis,
                current_findings,
                location_context,
                syndromes
            )
            
            # Bayes theorem: P(diagnosis | findings) ∝ P(findings | diagnosis) × P(diagnosis)
            posterior = likelihood * prior
            posteriors[diagnosis] = posterior
        
        # Step 3: Normalize posteriors to sum to 1.0
        total = sum(posteriors.values())
        normalized = {d: p/total for d, p in posteriors.items()}
        
        # Step 4: Sort by confidence descending
        ranked = sorted(
            normalized.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        # Step 5: Return as DifferentialHypothesis objects
        return self._format_as_hypotheses(ranked, syndromes)
    
    def _calculate_likelihood(
        self,
        diagnosis: str,
        current_findings: Set[str],
        location_context: LocationContext,
        detected_syndromes: List[str]
    ) -> float:
        """
        Calculate P(findings | diagnosis).
        
        Likelihood = Π P(each finding | diagnosis)
        
        Considers:
        1. Presence/absence of supporting findings
        2. Presence/absence of excluding findings
        3. Location alignment with diagnosis pattern
        4. Syndrome matching
        
        Returns probability 0.0-1.0
        """
        likelihood = 1.0
        
        # Get diagnosis profile from feature map
        supports = self.feature_map.get_supporting_findings(diagnosis)
        excludes = self.feature_map.get_excluding_findings(diagnosis)
        
        for finding in current_findings:
            if finding in supports:
                # This finding supports diagnosis
                likelihood *= 0.95  # High support
            elif finding in excludes:
                # This finding contradicts diagnosis
                likelihood *= 0.05  # Strong against
            elif finding.startswith('no_'):
                # Negative finding
                base_finding = finding[3:]
                if base_finding in excludes:
                    likelihood *= 0.90  # Not having excluding finding is good
                elif base_finding in supports:
                    likelihood *= 0.10  # Not having supporting finding is bad
        
        # Apply location alignment bonus/penalty
        location_alignment = self._check_location_alignment(diagnosis, location_context)
        likelihood *= (1.0 + location_alignment)  # -0.5 to +0.5 adjustment
        
        return min(likelihood, 1.0)  # Cap at 1.0
```

### 2. Integration with Workflow

**Modified workflow_engine.py:**

```python
def execute_workflow(
    self,
    findings: Set[str],
    registry: Optional[ClinicalFactsRegistry] = None,
    location_state: Optional[LocationState] = None,
    previous_differential: Optional[List[Dict]] = None  ← PASS PREVIOUS
) -> Dict[str, any]:
    """
    Execute workflow with DYNAMIC differential recalculation.
    
    NEW: Recalculate differential on EACH request
    """
    findings = set(findings) if findings else set()
    
    # Initialize
    if registry is None:
        registry = ClinicalFactsRegistry()
    if location_state is None:
        location_state = LocationState()
    
    registry.register_findings(findings, source="user_input")
    pattern_state = self.question_engine._initialize_pattern_state(findings)
    
    # NEW: RECALCULATE DIFFERENTIAL BASED ON CURRENT FINDINGS
    # This is the key change - differential is NOW FRESH, not stale
    differential_current = self.hypothesis_reranking_engine.recalculate_differential(
        findings,
        location_state.location_context,
        previous_differential=previous_differential  # For incremental updates
    )
    
    # Step 2: Syndrome detection (uses latest differential)
    syndrome_result = self.syndrome_engine.detect_syndromes(findings)
    detected_syndromes = syndrome_result.get('detected_syndromes', [])
    
    # Step 3: Question selection (uses FRESH differential)
    next_question = self.question_engine.select_next_question(
        findings,
        pattern_state,
        clinical_facts_registry=registry,
        differential=differential_current,  ← FRESH DIFFERENTIAL
        location_state=location_state
    )
    
    # ... rest of workflow ...
    
    return {
        "next_question": next_question,
        "syndromes": detected_syndromes,
        "differential": differential_current,  ← RETURN FRESH DIFFERENTIAL
        "workflow_status": {...},
        "registry": registry,
        "location_state": location_state
    }
```

### 3. Frontend Integration

**Modified API response (main.py):**

```python
# In analyze endpoint

# Recalculate differential on EACH request
workflow_result = workflow_engine.execute_workflow(
    findings_set,
    registry=registry,
    location_state=location_state,
    previous_differential=previous_differential  ← PASS PREVIOUS STATE
)

# Updated differential is now in response
differential = workflow_result['differential']

# Return to frontend
return {
    "next_question": {...},
    "syndromes": [...],
    "differential": {
        "hypotheses": [
            {
                "diagnosis": "fibrotic_hp",
                "confidence": 0.72,
                "basis": ["air_trapping", "mosaic_attenuation"],
                "against": ["no_centrilobular_nodules"]
            },
            ...
        ],
        "timestamp": "2026-06-22T..."
    },
    ...
}
```

### 4. Frontend Display (Optional Enhancement)

**Show how differential ranking changed:**

```javascript
if (previous_differential) {
    const changes = compare_differentials(previous, current);
    
    // Show ranking changes
    if (changes.ranking_changed) {
        console.log("Diagnosis ranking updated:");
        changes.movers.forEach(mover => {
            console.log(`${mover.diagnosis}: ${mover.old_rank} → ${mover.new_rank}`);
            console.log(`  Confidence: ${mover.old_conf.toFixed(2)} → ${mover.new_conf.toFixed(2)}`);
        });
    }
}
```

---

## Implementation Strategy

### Phase 1: Build Re-ranking Engine

1. [ ] Create HypothesisRerankingEngine class
2. [ ] Implement recalculate_differential()
3. [ ] Implement _calculate_likelihood() with Bayesian update
4. [ ] Implement _check_location_alignment()

### Phase 2: Integrate with Workflow

1. [ ] Modify workflow_engine.execute_workflow()
2. [ ] Pass fresh differential to question_engine
3. [ ] Pass previous_differential for incremental updates

### Phase 3: API Integration

1. [ ] Update analyze endpoint to receive previous_differential
2. [ ] Return updated differential in response
3. [ ] Ensure serialization/deserialization works

### Phase 4: Frontend Integration

1. [ ] Accept differential from API
2. [ ] Optional: Display ranking changes to user
3. [ ] Pass previous_differential in next request

### Phase 5: Testing

1. [ ] Unit tests for likelihood calculation
2. [ ] Integration tests for re-ranking flow
3. [ ] Test case: air_trapping should shift ranking to favor HP
4. [ ] Test case: no_centrilobular_nodules should reduce HP confidence

---

## Success Criteria

✅ **Air trapping + mosaic attenuation favors HP over UIP**
✅ **Adding findings changes differential ranking** (not static)
✅ **Question selection adapts to new differential** (asks HP discriminators, not UIP discriminators)
✅ **Confidence scores update with each finding**
✅ **Location context influences likelihood calculation**

---

## Example: Expected Behavior After Implementation

```
T1: {honeycombing, traction_bronchiectasis}
    differential = [UIP (0.85), NSIP (0.12), HP (0.03)]
    Questions: About UIP vs NSIP discrimination

T2: Add air_trapping + mosaic_attenuation
    differential = [HP (0.72), NSIP (0.18), UIP (0.10)] ← UPDATED
    Questions: Now about HP vs NSIP/UIP discrimination

T3: Add no_centrilobular_nodules
    differential = [NSIP (0.50), HP (0.35), UIP (0.15)] ← UPDATED
    Questions: Now about NSIP vs others discrimination

T4: Add basal_predominance + subpleural_sparing = false
    differential = [UIP (0.60), NSIP (0.25), HP (0.15)] ← UPDATED
    Questions: Back to UIP consideration, but with updated confidence
```

---

**Status:** Ready for Phase 1 - Building Re-ranking Engine

**Critical Principle:** "Findings drive diagnosis; differential updates dynamically after each new finding"
