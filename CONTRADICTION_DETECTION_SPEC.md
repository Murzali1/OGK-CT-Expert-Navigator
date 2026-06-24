# Technical Specification: Contradiction Detection in ClinicalFactsRegistry

## Overview

This document specifies the implementation of contradiction detection in the `ClinicalFactsRegistry` to prevent impossible clinical states where a finding and its negation both exist (e.g., "honeycombing" AND "no_honeycombing").

## Problem Statement

**Current Behavior:**
```python
registry.register_findings({"honeycombing"})
# Status: honeycombing = PRESENT

registry.register_findings({"no_honeycombing"})
# Status: honeycombing = ABSENT (overwrites, no error)
```

**Expected Behavior:**
```python
registry.register_findings({"honeycombing"})
# Status: honeycombing = PRESENT

registry.register_findings({"no_honeycombing"})
# ValueError: Cannot change honeycombing from PRESENT to ABSENT
# (existing source: user_input, new source: user_input)
```

## Design

### 1. Contradiction Detection Logic

A contradiction exists when:
- **Same concept** appears with different statuses
- **First status:** PRESENT (finding exists) → "finding_name"
- **Second status:** ABSENT (finding doesn't exist) → "no_finding_name"
- **Change type:** PRESENT → ABSENT or ABSENT → PRESENT

### 2. Exception Hierarchy

```
Exception
├── ValueError (base class for logical errors)
│   └── ContradictionError (NEW)
│       ├── PresenceContradictionError
│       └── StatusChangeError
```

### 3. Registry Modifications

#### 3.1 New Exception Classes

**File:** `src/core/clinical_facts_registry.py`

```python
class ContradictionError(ValueError):
    """Raised when a contradiction is detected in clinical facts."""
    pass


class PresenceContradictionError(ContradictionError):
    """Raised when both X and no_X are present."""
    pass


class StatusChangeError(ContradictionError):
    """Raised when attempting to change status of established fact."""
    pass
```

#### 3.2 Audit Trail Tracking

Add to `ClinicalFactsRegistry.__init__()`:

```python
def __init__(self):
    """Initialize empty registry with audit trail."""
    self.facts: Dict[str, ClinicalFact] = {}
    self.audit_trail: List[Dict] = []  # NEW
    self.rejected_contradictions: List[Dict] = []  # NEW
```

#### 3.3 Contradiction Check Method

New method in `ClinicalFactsRegistry`:

```python
def _check_contradiction(self, concept: str, new_status: FactStatus, 
                        finding_id: str, source: str) -> bool:
    """
    Check if registering this finding would create a contradiction.
    
    Args:
        concept: The clinical concept (e.g., "honeycombing")
        new_status: FactStatus.PRESENT or ABSENT
        finding_id: Original finding ID (e.g., "honeycombing" or "no_honeycombing")
        source: Where this finding came from
    
    Returns:
        True if contradiction would occur, False if safe to register
    
    Raises:
        ContradictionError: If contradiction is found
    """
    if concept not in self.facts:
        # No existing fact, no contradiction
        return False
    
    existing_fact = self.facts[concept]
    existing_status = existing_fact.status
    
    # Check for status change
    if existing_status == FactStatus.PRESENT and new_status == FactStatus.ABSENT:
        raise PresenceContradictionError(
            f"Cannot establish '{finding_id}' (status=ABSENT) because "
            f"'{concept}' is already established as PRESENT "
            f"(source: {existing_fact.source}). "
            f"Use resolve_contradiction() to explicitly change status."
        )
    
    if existing_status == FactStatus.ABSENT and new_status == FactStatus.PRESENT:
        raise PresenceContradictionError(
            f"Cannot establish '{finding_id}' (status=PRESENT) because "
            f"'{concept}' is already established as ABSENT "
            f"(source: {existing_fact.source}). "
            f"Use resolve_contradiction() to explicitly change status."
        )
    
    # Status matches existing (PRESENT→PRESENT or ABSENT→ABSENT), no contradiction
    return False
```

#### 3.4 Updated register_findings() Method

**Current code (line 131-160):**

```python
def register_findings(self, findings: Set[str], source: str = "user_answer") -> None:
    """Register all clinical facts derived from findings."""
    for finding_id in findings:
        if finding_id not in self.FINDING_TO_CONCEPT:
            continue
        
        concept = self.FINDING_TO_CONCEPT[finding_id]
        severity = self.extract_severity(finding_id)
        
        if finding_id.startswith('no_') or '_no_' in finding_id:
            status = FactStatus.ABSENT
        else:
            status = FactStatus.PRESENT
        
        fact = ClinicalFact(
            concept_name=concept,
            status=status,
            severity=severity,
            source=source
        )
        
        # THIS IS THE BUG: No validation before overwriting
        self.facts[concept] = fact
```

**Fixed code:**

```python
def register_findings(self, findings: Set[str], source: str = "user_answer") -> None:
    """Register all clinical facts derived from findings.
    
    VALIDATION: Prevents contradictory findings (X and no_X).
    
    Args:
        findings: Set of finding IDs to register
        source: Where findings came from (e.g., "user_answer", "workflow", "inference")
    
    Raises:
        PresenceContradictionError: If contradictory findings detected
    
    Logs:
        All registration attempts to audit_trail
    """
    for finding_id in findings:
        if finding_id not in self.FINDING_TO_CONCEPT:
            continue
        
        concept = self.FINDING_TO_CONCEPT[finding_id]
        severity = self.extract_severity(finding_id)
        
        # Determine status
        if finding_id.startswith('no_') or '_no_' in finding_id:
            new_status = FactStatus.ABSENT
        else:
            new_status = FactStatus.PRESENT
        
        # NEW: Check for contradictions before registering
        try:
            self._check_contradiction(concept, new_status, finding_id, source)
        except ContradictionError as e:
            # Log rejected contradiction
            self.rejected_contradictions.append({
                'timestamp': self._get_timestamp(),
                'finding_id': finding_id,
                'concept': concept,
                'attempted_status': new_status.value,
                'existing_status': self.facts[concept].status.value if concept in self.facts else None,
                'source': source,
                'error': str(e)
            })
            # Re-raise to caller
            raise
        
        # Safe to register
        old_status = self.facts[concept].status if concept in self.facts else None
        
        fact = ClinicalFact(
            concept_name=concept,
            status=new_status,
            severity=severity,
            source=source
        )
        self.facts[concept] = fact
        
        # Log registration to audit trail
        self._log_registration(concept, old_status, new_status, finding_id, source)


def _log_registration(self, concept: str, old_status: Optional[FactStatus],
                      new_status: FactStatus, finding_id: str, source: str) -> None:
    """Log a successful registration to audit trail.
    
    Args:
        concept: The clinical concept
        old_status: Previous status (None if new concept)
        new_status: New status
        finding_id: Original finding ID
        source: Where finding came from
    """
    self.audit_trail.append({
        'timestamp': self._get_timestamp(),
        'finding_id': finding_id,
        'concept': concept,
        'old_status': old_status.value if old_status else None,
        'new_status': new_status.value,
        'source': source,
        'action': 'update' if old_status else 'create'
    })


def _get_timestamp(self) -> str:
    """Get ISO format timestamp."""
    from datetime import datetime
    return datetime.now().isoformat()
```

#### 3.5 Explicit Contradiction Resolution

Add method for deliberate status changes (with audit trail):

```python
def resolve_contradiction(self, concept: str, resolved_status: FactStatus,
                         reason: str, source: str = "manual_correction") -> None:
    """Explicitly resolve a contradiction with full audit trail.
    
    Use this when a previous finding must be overridden with explicit justification.
    
    Args:
        concept: The clinical concept to update
        resolved_status: New status (PRESENT or ABSENT)
        reason: Why status is being changed (e.g., "Radiologist review", "Correction")
        source: Who/what initiated the change
    
    Raises:
        ValueError: If concept doesn't exist or invalid status
    
    Logs:
        Resolution to audit_trail with reason and source
    """
    if concept not in self.facts:
        raise ValueError(f"Concept not found in registry: {concept}")
    
    existing_fact = self.facts[concept]
    
    # Log the resolution
    self.audit_trail.append({
        'timestamp': self._get_timestamp(),
        'concept': concept,
        'action': 'contradiction_resolution',
        'old_status': existing_fact.status.value,
        'new_status': resolved_status.value,
        'reason': reason,
        'source': source
    })
    
    # Update fact
    new_fact = ClinicalFact(
        concept_name=concept,
        status=resolved_status,
        severity=existing_fact.severity,
        source=source
    )
    self.facts[concept] = new_fact
    
    logger.warning(
        f"Contradiction resolved for '{concept}': "
        f"{existing_fact.status.value} → {resolved_status.value} "
        f"(reason: {reason}, source: {source})"
    )
```

#### 3.6 Audit Trail Query Methods

```python
def get_audit_trail(self, concept: Optional[str] = None) -> List[Dict]:
    """Get audit trail for all or specific concept.
    
    Args:
        concept: If provided, filter to this concept only
    
    Returns:
        List of audit trail entries
    """
    if concept is None:
        return self.audit_trail
    
    return [entry for entry in self.audit_trail if entry.get('concept') == concept]


def get_rejected_contradictions(self, concept: Optional[str] = None) -> List[Dict]:
    """Get all rejected contradictions.
    
    Args:
        concept: If provided, filter to this concept only
    
    Returns:
        List of rejected contradiction attempts
    """
    if concept is None:
        return self.rejected_contradictions
    
    return [entry for entry in self.rejected_contradictions 
            if entry.get('concept') == concept]


def has_contradictions(self) -> bool:
    """Check if any contradictions were attempted during session."""
    return len(self.rejected_contradictions) > 0
```

---

## API Impact

### 1. WorkflowEngine Changes

In `workflow_engine.py`, wrap registry calls:

```python
def execute_workflow(self, findings: Set[str], registry: Optional[ClinicalFactsRegistry] = None, 
                    location_state: Optional[LocationState] = None) -> Dict[str, any]:
    """Execute complete diagnostic workflow."""
    findings = set(findings) if findings else set()
    
    if registry is None:
        registry = ClinicalFactsRegistry()
    
    # NEW: Catch contradiction errors and return user-friendly response
    try:
        registry.register_findings(findings, source="user_input")
    except ContradictionError as e:
        return {
            "workflow_status": "ERROR",
            "error_type": "contradiction",
            "error_message": str(e),
            "registry": registry,
            # ... rest of response
        }
    
    # Continue with workflow...
```

### 2. FastAPI Endpoint Response

```python
@app.post("/api/analyze")
async def analyze(request: WorkflowRequest):
    """Analyze clinical findings."""
    try:
        result = workflow_engine.execute_workflow(request.findings)
        return result
    except ContradictionError as e:
        return JSONResponse(
            status_code=400,
            content={
                "error": "contradiction_detected",
                "message": str(e),
                "details": {
                    "type": type(e).__name__,
                    "timestamp": datetime.now().isoformat()
                }
            }
        )
```

---

## Testing Strategy

### Unit Tests

**File:** `tests/test_contradiction_detection.py`

```python
def test_presence_contradiction_honeycombing():
    """Test honeycombing + no_honeycombing rejection."""
    registry = ClinicalFactsRegistry()
    registry.register_findings({"honeycombing"})
    
    with pytest.raises(PresenceContradictionError) as exc_info:
        registry.register_findings({"no_honeycombing"})
    
    assert "honeycombing" in str(exc_info.value)
    assert "PRESENT" in str(exc_info.value)
    assert "ABSENT" in str(exc_info.value)


def test_presence_contradiction_reticulation():
    """Test reticulation + no_reticulation rejection."""
    registry = ClinicalFactsRegistry()
    registry.register_findings({"no_reticulation"})
    
    with pytest.raises(PresenceContradictionError):
        registry.register_findings({"reticulation"})


def test_contradiction_resolution():
    """Test explicit resolution workflow."""
    registry = ClinicalFactsRegistry()
    registry.register_findings({"honeycombing"})
    
    # Explicitly resolve
    registry.resolve_contradiction(
        concept="honeycombing",
        resolved_status=FactStatus.ABSENT,
        reason="Radiologist review of images",
        source="radiologist_correction"
    )
    
    # Status should now be ABSENT
    assert registry.get_fact_status("honeycombing") == FactStatus.ABSENT
    
    # Audit trail should record the resolution
    trail = registry.get_audit_trail("honeycombing")
    assert any(entry['action'] == 'contradiction_resolution' for entry in trail)


def test_audit_trail_tracking():
    """Test audit trail completeness."""
    registry = ClinicalFactsRegistry()
    registry.register_findings({"reticulation", "traction_bronchiectasis"})
    
    trail = registry.get_audit_trail()
    assert len(trail) == 2
    assert trail[0]['concept'] == "reticulation"
    assert trail[1]['concept'] == "traction_bronchiectasis"
    assert all('timestamp' in entry for entry in trail)
    assert all('source' in entry for entry in trail)
```

### Integration Tests

**File:** `tests/test_workflow_contradiction_handling.py`

```python
def test_workflow_rejects_contradictory_findings():
    """Test that workflow rejects contradictory findings."""
    engine = WorkflowEngine()
    
    result = engine.execute_workflow(
        {"honeycombing", "no_honeycombing"}
    )
    
    assert result["workflow_status"] == "ERROR"
    assert result["error_type"] == "contradiction"
    assert "honeycombing" in result["error_message"]
```

### API Tests

**File:** `tests/test_api_contradiction_response.py`

```python
def test_api_rejects_contradiction():
    """Test /analyze endpoint rejects contradictions."""
    response = client.post("/api/analyze", json={
        "findings": ["honeycombing", "no_honeycombing"]
    })
    
    assert response.status_code == 400
    assert response.json()["error"] == "contradiction_detected"
```

---

## Migration Path

### Phase 1: Implementation (Non-Breaking)
1. Add new exception classes
2. Add audit trail tracking
3. Implement `_check_contradiction()` method
4. Deploy with exception handling in workflow

### Phase 2: Strict Mode (Breaking Change)
1. Modify `register_findings()` to raise exceptions
2. All existing test cases must pass
3. Update API documentation

### Phase 3: Monitoring
1. Monitor production for contradiction attempts
2. Log to observability platform
3. Alert on contradiction patterns

---

## Backward Compatibility

**Non-Breaking Approach:**

Initially deploy with logging only (no exceptions):

```python
def _check_contradiction(self, concept: str, new_status: FactStatus, 
                        finding_id: str, source: str) -> bool:
    """Check contradiction and log (but don't raise)."""
    if concept not in self.facts:
        return False
    
    existing_status = self.facts[concept].status
    
    if existing_status != new_status:
        logger.warning(
            f"CONTRADICTION DETECTED: {concept} "
            f"{existing_status.value} → {new_status.value} "
            f"(source: {source})"
        )
        self.rejected_contradictions.append({...})
        
        # Return to caller with warning, let workflow decide
        return True
    
    return False
```

Then enable strict mode in Phase 2 after validating with logging data.

---

## Performance Considerations

- **O(1) lookup:** Checking existing fact is O(1) dictionary lookup
- **Minimal overhead:** Single if-statement per registration
- **Audit trail:** List append is O(1)
- **No blocking queries:** All checks are in-memory

---

## Deployment Checklist

- [ ] Contradiction detection implemented
- [ ] Audit trail logging added
- [ ] All 5 presence contradiction test cases pass
- [ ] Integration tests pass
- [ ] API tests pass
- [ ] Backward compatibility verified
- [ ] Performance benchmarks acceptable
- [ ] Error messages clear and actionable
- [ ] Documentation updated
- [ ] Monitoring configured
- [ ] Deployment to staging
- [ ] Staging validation complete
- [ ] Production deployment

---

**Document Version:** 1.0
**Last Updated:** 2026-06-23
**Status:** Ready for Implementation
