# Location-First Structured Finding — Debug Guide

## Overview

This debug guide helps verify that the location-first workflow is functioning correctly. When a user clicks a lung region on the map and selects a pattern, the system should create a **structured finding** with the location context attached to the pattern.

## Test Scenario

```
1. Open the application
2. Click "left_upper" region on the lung map
3. Select "ground_glass" from the pattern grid
4. Open browser console (F12)
5. Check the debug output
```

## Expected Console Output

### Frontend: After Pattern Selection

```
========== FRONTEND: STRUCTURED FINDING CREATED ==========
selected_pattern: ground_glass
selected_region: left_upper
selected_location_context: {
  laterality: "left",
  cranio_caudal: "upper",
  axial_distribution: "subpleural",
  extent: "focal",
  symmetry: "asymmetric"
}
structured_finding_created: {
  id: "finding_1708234857123",
  pattern: "ground_glass",
  location_context: {
    laterality: "left",
    cranio_caudal: "upper",
    axial_distribution: "subpleural",
    extent: "focal",
    symmetry: "asymmetric"
  },
  derived_location_features: [],
  characteristics: {}
}
=========================================================
```

### Frontend: Before API Request

```
========== FRONTEND: PREPARING API REQUEST ==========
Selected findings: ["ground_glass"]
Structured finding: {
  id: "finding_1708234857123",
  pattern: "ground_glass",
  location_context: {
    laterality: "left",
    cranio_caudal: "upper",
    axial_distribution: "subpleural",
    extent: "focal",
    symmetry: "asymmetric"
  },
  derived_location_features: [],
  characteristics: {}
}
Location state: {...}
====================================================

DEBUG: Including structured_findings in payload: [...]
DEBUG: Final payload being sent to API:
{
  "findings": ["ground_glass"],
  "structured_findings": [
    {
      "pattern": "ground_glass",
      "location_context": {
        "laterality": "left",
        "cranio_caudal": "upper",
        "axial_distribution": "subpleural",
        "extent": "focal",
        "symmetry": "asymmetric"
      },
      "derived_location_features": [],
      "characteristics": {}
    }
  ]
}
```

### Backend: On Receipt

Check server logs:

```
====================================================================================================
BACKEND: INCOMING /analyze REQUEST
====================================================================================================
Findings: ['ground_glass']
Structured findings: [StructuredFinding(...)]

Structured Finding 0:
  pattern: ground_glass
  location_context: LocationContextModel(
    laterality='left', 
    cranio_caudal='upper', 
    axial_distribution='subpleural', 
    extent='focal', 
    symmetry='asymmetric'
  )
  derived_location_features: []
====================================================================================================

====================================================================================================
BACKEND: DEBUG STRUCTURED FINDING INFO
====================================================================================================
Structured findings received: {
  "backend_received_structured_findings": [
    {
      "pattern": "ground_glass",
      "location_context": {
        "laterality": "left",
        "cranio_caudal": "upper",
        "axial_distribution": "subpleural",
        "extent": "focal",
        "symmetry": "asymmetric"
      },
      "derived_location_features": []
    }
  ]
}
====================================================================================================
```

### Frontend: After API Response

```
========== BACKEND RESPONSE: DEBUG INFO ==========
✓ Structured findings received by backend:
{
  "backend_received_structured_findings": [
    {
      "pattern": "ground_glass",
      "location_context": {
        "laterality": "left",
        "cranio_caudal": "upper",
        "axial_distribution": "subpleural",
        "extent": "focal",
        "symmetry": "asymmetric"
      },
      "derived_location_features": []
    }
  ]
}
==================================================
```

## API Response Field

The `/analyze` endpoint response now includes:

```json
{
  "debug_structured_finding": {
    "backend_received_structured_findings": [
      {
        "pattern": "ground_glass",
        "location_context": {
          "laterality": "left",
          "cranio_caudal": "upper",
          "axial_distribution": "subpleural",
          "extent": "focal",
          "symmetry": "asymmetric"
        },
        "derived_location_features": [
          "unilateral_process",
          "upper_predominance",
          "subpleural_distribution",
          "focal_process",
          "asymmetric_distribution"
        ]
      }
    ]
  },
  "next_question": { ... },
  "syndromes": [...],
  ...
}
```

## Verification Checklist

- ✅ Frontend creates structured_finding with location_context attached
- ✅ Frontend sends structured_findings in API payload
- ✅ Backend receives and logs structured_findings
- ✅ API response includes debug_structured_finding
- ✅ pattern field matches selected pattern
- ✅ location_context is populated (NOT null)
- ✅ All 5 location fields present (laterality, cranio_caudal, axial_distribution, extent, symmetry)

## Troubleshooting

### Issue: No structured_finding in frontend logs

**Check:**
1. Did you click a lung zone? (should see "Location selected" message)
2. Did you select a pattern? (should see "Pattern selected" message)
3. Check browser console for errors

### Issue: Backend doesn't receive structured_findings

**Check:**
1. Look for "BACKEND: INCOMING /analyze REQUEST" in server logs
2. Verify `structured_findings` field is in the payload
3. Confirm pattern and location_context are populated

### Issue: API response missing debug_structured_finding

**Check:**
1. Response includes other debug fields? (debug_state)
2. Check server logs for errors building debug info
3. Verify API model includes DebugStructuredFinding field

## Debug Output Locations

| Component | Output Location | Trigger |
|-----------|-----------------|---------|
| Frontend: Map click | Browser Console | Click lung region |
| Frontend: Pattern select | Browser Console | Select pattern from grid |
| Frontend: API request | Browser Console | Network tab shows POST |
| Backend: Request receipt | Server logs (stdout) | HTTP request received |
| Backend: Structured findings | Server logs (stdout) | After parsing request |
| API Response | Browser Console (Network tab) | Response JSON |

## Expected Behavior Flow

```
User clicks "left_upper" zone
    ↓
onLocationSelected() fires
    ↓
locationContext derived: {laterality: "left", cranio_caudal: "upper", ...}
    ↓
Location chip displayed
    ↓
Pattern selection grid shown
    ↓
User clicks "ground_glass" pattern
    ↓
onPatternSelected() fires
    ↓
structuredFinding created with locationContext
    ↓
analyzeFindings() called
    ↓
API request sent with structured_findings array
    ↓
Backend receives and processes
    ↓
API response includes debug info
    ↓
Frontend displays results
```

## Files with Debug Output

- `frontend/app.js`: Lines for structured finding creation, API request logging
- `src/api/main.py`: Lines for request receipt logging and debug response building

## Disabling Debug Output

To remove debug console output, comment out or remove:
- Frontend: `console.log()` statements in onPatternSelected() and analyzeFindings()
- Backend: `print()` statements in /analyze endpoint

Debug fields in API response can be removed by setting them to None if no longer needed.
