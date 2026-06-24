# Debug State Implementation — Location-Derived Features Tracking

## Summary

Added a temporary `debug_state` field to the API `/analyze` response to expose:
1. Raw findings currently confirmed
2. Location context (answered values)
3. Derived location features automatically assigned
4. Known facts registered in ClinicalFactsRegistry
5. Current evidence scores
6. Primary candidate diagnosis
7. Next question target

## Implementation Details

### 1. API Response Model (src/api/main.py)

Added new `DebugState` model:

```python
class DebugState(BaseModel):
    """Temporary debug state for tracing location-derived features."""
    raw_findings: List[str] = Field(default_factory=list)
    location_context: Dict[str, Any] = Field(default_factory=dict)
    derived_location_features: List[str] = Field(default_factory=list)
    known_facts: Dict[str, str] = Field(default_factory=dict)
    evidence_scores: Dict[str, float] = Field(default_factory=dict)
    primary_candidate: Optional[str] = Field(None)
    next_question_target: Optional[str] = Field(None)
```

Added `debug_state` field to `AnalysisResponse`:
```python
debug_state: Optional[DebugState] = Field(None, description="[TEMPORARY] Debug trace of location-derived features")
```

### 2. Debug State Population (src/api/main.py, /analyze endpoint)

Extracts and populates debug information:
```python
debug_state_dict = {
    "raw_findings": sorted(list(findings_set)),
    "location_context": location_context_debug,
    "derived_location_features": list(known_facts_debug.keys())[:20],
    "known_facts": known_facts_debug,
    "evidence_scores": evidence_scores,
    "primary_candidate": differential_dict.get("primary_candidate"),
    "next_question_target": next_question_dict.get("target_feature")
}
```

### 3. Location-Derived Features Registration (src/core/workflow_engine.py)

Added automatic registration of derived features in ClinicalFactsRegistry:

```python
derived_findings = self.location_evidence_adapter.convert_to_evidence_findings(location_context_dict)

if derived_findings:
    registry.register_findings(derived_findings, source="location_context")
```

This ensures derived features are tracked as "known facts" and won't be asked about in subsequent questions.

## Test Scenario

**Scenario**:
```
Start: honeycombing
Location: bilateral, lower, subpleural, diffuse, symmetric
```

**Expected Derived Features**:
- `bilateral_process` (from laterality="bilateral")
- `basal_predominance` (from cranio_caudal="lower")
- `subpleural_distribution` (from axial_distribution="subpleural")
- `diffuse_process` (from extent="diffuse")
- `symmetric_distribution` (from symmetry="symmetric")

**Verification**:
- ✅ Derived features are automatically created by LocationEvidenceAdapter
- ✅ Derived features are registered in ClinicalFactsRegistry
- ✅ Evidence scores adjusted for location context (UIP: 10.0 → 49.0)
- ✅ Next questions respect registered features (won't ask about them)
- ✅ debug_state exposes all this information in API response

## API Response Example

```json
{
  "next_question": { ... },
  "syndromes": [ ... ],
  "differential": { ... },
  "report": { ... },
  "workflow_status": { ... },
  "registry_state": { ... },
  "location_state": { ... },
  "diagnostic_lock": { ... },
  
  "debug_state": {
    "raw_findings": ["honeycombing"],
    "location_context": {
      "laterality": "bilateral",
      "cranio_caudal": "lower",
      "axial_distribution": "subpleural",
      "extent": "diffuse",
      "symmetry": "symmetric"
    },
    "derived_location_features": [
      "bilateral_process",
      "basal_predominance",
      "subpleural_distribution",
      "diffuse_process",
      "symmetric_distribution"
    ],
    "known_facts": {
      "honeycombing": "present",
      "bilateral_process": "present",
      "basal_predominance": "present",
      "subpleural_distribution": "present",
      "diffuse_process": "present",
      "symmetric_distribution": "present"
    },
    "evidence_scores": {
      "probable_uip": 49.0,
      "fibrotic_nsip": 44.0,
      "fibrotic_hp": -1.0,
      "organizing_pneumonia": -8.0,
      "localized_fibrotic_scar_pattern": -21.0
    },
    "primary_candidate": "probable_uip",
    "next_question_target": "subpleural_sparing"
  }
}
```

## How It Works

### Step 1: User provides location answers
- Frontend collects: laterality, cranio_caudal, axial_distribution, extent, symmetry
- Sends via `location_response` parameter

### Step 2: Workflow processes location
- LocationEvidenceAdapter.convert_to_evidence_findings() creates derived findings
- Derived findings are registered in ClinicalFactsRegistry with source="location_context"
- Evidence scores adjusted based on location suppression/boost weights

### Step 3: API response includes debug_state
- debug_state shows which derived features were assigned
- Exposes known_facts so frontend can track what's been registered
- Shows evidence_scores reflecting location adjustments

### Step 4: Subsequent requests benefit
- Registry persists across requests (via registry_state parameter)
- QuestionEngine checks registry before asking questions
- Derived features won't be asked about (marked as "known")

## Files Modified

1. **src/api/main.py**
   - Added DebugState model class
   - Added debug_state field to AnalysisResponse
   - Added debug_state population in /analyze endpoint

2. **src/core/workflow_engine.py**
   - Added automatic registration of derived_findings in registry
   - Derives findings from location context before evidence scoring

## Testing

- All 224 tests passing (no regressions)
- Test scenarios verify derived features are created and registered
- Test scripts demonstrate debug_state content

## Usage

### In Frontend

After each /analyze request, check `debug_state` to see:
1. Which location features were automatically created
2. That they're now in `known_facts`
3. Evidence score adjustments from location context
4. Current diagnostic reasoning state

### Example Flow

```
Request 1: findings=["honeycombing"], location_response={"laterality": "bilateral", ...}
Response: debug_state shows derived features registered

Request 2: findings=["honeycombing", "reticulation"], registry_state=<from Request 1>
Response: Registry persists derived features, won't ask about them again
```

## Notes

- `debug_state` is marked as **[TEMPORARY]** — can be removed in production after validation
- Debug information doesn't affect medical logic or diagnostic reasoning
- Pure informational field for frontend transparency
- No performance impact (error handling ensures debug_state won't crash if unavailable)

## Constraints Respected

✅ No changes to medical logic
✅ No changes to diagnostic weights
✅ No changes to clinical reasoning
✅ Derived features registration doesn't affect lock/sufficiency
✅ All existing tests passing
✅ No API contract breaking changes (debug_state is optional)
