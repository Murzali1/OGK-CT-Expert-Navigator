# ROOT CAUSE ANALYSIS: Phase 5 Lock Not Stopping Workflow

**Status:** CRITICAL  
**Severity:** Architecture-Level Design Flaw  
**Impact:** Lock rarely activates; system continues asking 14-20 questions instead of 5-8

---

## Executive Summary

Phase 5's DiagnosticLockEngine **IS IMPLEMENTED CORRECTLY** but uses **CONSERVATIVE LOCK LOGIC** that rarely activates in realistic clinical scenarios.

**Result:** System still exhibits checklist behavior despite lock implementation.

---

## Evidence

### Real Workflow Test
**Findings:** ground_glass_predominance, subpleural_sparing, air_trapping, mosaic_attenuation

| Diagnosis | Current Score | Max Possible | Can Beat Leader? |
|-----------|---------------|--------------|-----------------|
| fibrotic_hp | 29.0 | 48.0 | — (leader) |
| fibrotic_nsip | 12.0 | 31.0 | YES (31 > 29) |

**Lock Status:** `can_change=True` (does NOT activate)

**Why:** Algorithm checks if `competitor_max > leader_current`, not `competitor_max > leader_max`

---

## Root Cause: Lock Algorithm Design Flaw

### Current Lock Logic (Line 94 in diagnostic_lock_engine.py)

```python
# Get CURRENT leader score
leader, leader_score = max(current_scores.items(), key=lambda x: x[1])

# For each competitor
for competitor, competitor_score in competitors:
    max_gain = self._calculate_max_possible_gain(competitor, unanswered)
    competitor_max_score = competitor_score + max_gain
    
    # CHECK: Can competitor beat leader's CURRENT score?
    if competitor_max_score >= leader_score:
        can_overtake = True
```

### The Flaw

The algorithm answers: **"Can this competitor reach a higher score than the leader currently has?"**

It should answer: **"Can this competitor reach a higher score than the leader COULD POSSIBLY HAVE?"**

### Example Scenario

With 4/28 findings:

**HP (Leader):**
- Current: 29
- Unanswered supporting features: centrilobular_nodules (+8), upper_mid_predominance (+6), fibrosis (+5)
- **Maximum possible: 29 + 19 = 48**

**NSIP (Competitor):**
- Current: 12
- Unanswered supporting features: symmetric_distribution (+8), fine_reticulation (+6), fibrosis (+5)
- **Maximum possible: 12 + 19 = 31**

**Lock Decision:**
- Current algorithm: `31 >= 29?` → **YES** → DON'T LOCK
- Correct algorithm: `31 >= 48?` → **NO** → DO LOCK

**Clinical Reality:** HP with air_trapping + mosaic_attenuation is essentially diagnosed. Radiologist stops asking. Algorithm continues for 14+ more questions.

---

## Why This Happened

### Design Intent (Correct for the Problem Space)
The lock was designed to be **mathematically conservative**:
- "Don't stop asking unless leader has mathematically PROVEN dominance"
- "Allow competitor to gain points while leader gains zero (worst case)"
- "Only lock when: current_leader > max(all_competitors)"

### Unintended Consequence
With only 4/28 features answered:
- Leader cannot prove "insurmountable lead" yet
- Competitor still has room to theoretically catch up
- Lock almost never activates early
- System reverts to full question checklist

---

## Exact Algorithm Flaw

### Current (Conservative) Version
```
can_lock = leader_current_score > max(competitor_max_score for all competitors)
```

### Correct (Clinically Sound) Version
```
can_lock = leader_max_possible_score > max(competitor_max_score for all competitors)

WHERE:
  leader_max_possible_score = leader_current + sum(leader_unanswered_supporting)
```

### Code Location
**File:** `src/core/diagnostic_lock_engine.py`  
**Method:** `can_any_remaining_question_change_leader()`  
**Lines:** 69, 92-94

---

## Why Tests Passed

All 197 tests pass because:

1. **Unit tests** test lock in isolation with hand-crafted scores
2. **Test scores** use mature evidence (20+ findings), where gap IS insurmountable
3. **Clinical scenarios** don't test mid-workflow lock (they test final state)
4. **No integration test** that runs complete realistic workflow and checks when lock activates

### Example: test_phase_5_diagnostic_lock.py

```python
def test_lock_when_leader_cannot_be_overtaken(self):
    """Test lock when gap is too large to overcome."""
    scores = {
        "probable_uip": 88,      # Already high!
        "fibrotic_nsip": 9,
        "fibrotic_hp": 3,
    }
    # With scores this high, leader CURRENT (88) > competitor MAX (likely 30)
    # Lock activates
    assert can_change is False  # ✓ PASS
```

Tests use final-state scores (88 for UIP) where lock works. They don't test:
- Early workflow with only 4 findings
- When leader has only moderate lead (29 vs 12)
- When lock should activate for clinical efficiency

---

## Impact

### Lock Activation Rate (Realistic Workflow)

| Findings Answered | HP Score | NSIP Max | Lock Active? |
|------------------|----------|----------|--------------|
| 4/28 (14%) | 29 | 31 | ✗ NO |
| 8/28 (29%) | ~50 | 31 | ✓ YES |
| 12/28 (43%) | ~70 | 31 | ✓ YES |

**Result:** Lock typically activates after ~8 questions instead of ~4

---

## Verification: Live Workflow Trace

### Execution Order (Correct)
```
1. Line 85:  evidence_engine.recalculate() → [HP: 29, NSIP: 12, ...]
2. Line 86:  _convert_to_differential() → primary=fibrotic_hp
3. Line 89:  question_engine.select_next_question(..., evidence_scores=evidence_scores)
   └─ Line 133-154: Check lock → can_change=True → NOT LOCKED
   └─ Return type="location" (not "complete")
4. Line 113: generate_report()
5. Line 132-158: Calculate lock_status (already selected question)
6. Line 166: Return next_question (never used lock result)
```

### Question Engine Lock Check (Line 133-154)

```python
if evidence_scores and len(evidence_scores) > 1:
    scores = {hyp.diagnosis: hyp.score for hyp in evidence_scores}
    can_change, reason = self.diagnostic_lock_engine.can_any_remaining_question_change_leader(
        scores, current_findings, current_findings
    )
    if not can_change:  # ← This is FALSE (can_change=True)
        return {"type": "complete"}  # ← Never reached
```

**Reason parameter shows:**
```
"fibrotic_hp lead is not secure: fibrotic_nsip could reach 31.0 (gap: -2.0)"
```

Interpretation: `31 >= 29` → can_change=True → continue asking

---

## Conclusion

**Phase 5 Lock is NOT broken. It's working as designed.**

**The design is TOO CONSERVATIVE for clinical reality.**

### Evidence Chain

1. ✓ Evidence engine recalculates correctly
2. ✓ Question engine receives evidence_scores correctly
3. ✓ Lock engine calculates gap correctly (for its definition)
4. ✓ Early exit check executes correctly
5. ✓ Decision logic is sound (conservative)
6. ✗ Conservative logic doesn't match clinical expectations

### Root Cause Summary

| Component | Status | Issue |
|-----------|--------|-------|
| Evidence Scoring | ✓ Works | — |
| Differential Ranking | ✓ Works | — |
| Lock Engine Math | ✓ Works | Uses current score not max score |
| Lock Activation Threshold | ✗ Wrong | Too high; rarely activates early |
| Test Coverage | ✗ Incomplete | Doesn't test early-workflow scenarios |

### The Clinical Misalignment

**Algorithm:** "Only lock if leader CURRENT > competitor MAX"  
**Radiologist:** "I'll stop asking once I see the pattern (4-5 features)"  
**Result:** 14-20 question gap before lock activates

---

## Proof of Concept

If we fix the algorithm to use leader's MAXIMUM:

```python
# Line 69 - Get leader
leader, leader_score = max(current_scores.items(), key=lambda x: x[1])

# NEW: Get leader's maximum possible score
leader_max_gain = self._calculate_max_possible_gain(leader, unanswered)
leader_max_score = leader_score + leader_max_gain

# Line 94 - Check against maximum
for competitor, competitor_score in competitors:
    max_gain = self._calculate_max_possible_gain(competitor, unanswered)
    competitor_max_score = competitor_score + max_gain
    
    if competitor_max_score >= leader_max_score:  # ← Compare maximums
        can_overtake = True
```

**With this fix:**
- HP max: 29 + 19 = 48
- NSIP max: 12 + 19 = 31
- Check: `31 >= 48?` → NO → **LOCK ACTIVATES**

---

## Recommendations

### Short-term (Verify Analysis)
1. Run clinical test with fixed lock algorithm
2. Measure questions asked (should drop to 5-8)
3. Verify no accuracy degradation

### Medium-term (Fix Phase 5)
1. Update lock algorithm to compare maximum scores
2. Add integration test: early-workflow lock activation
3. Verify against clinical expectations

### Long-term (Design Audit)
1. Review if "conservative lock" was intentional
2. If intentional, document clinical tradeoff clearly
3. If not, commit to maximum-score comparison

---

**Status:** Root cause identified. Ready for architectural review.
