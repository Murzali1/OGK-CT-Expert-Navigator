# Clinical Validation Report

**Generated:** 2026-06-28 21:06:35

## Executive Summary

This document summarizes the autonomous clinical validation run.

**Environment:** Autonomous Environment Manager v2
**Test Runner:** Playwright with visible browser (headless: false, slowMo: 1500ms)
**Infrastructure:** Fully automated—no manual server monitoring required

## Test Results

| Pattern | Status | Failure Type | Evidence |
|---------|--------|--------------|----------|
| Single diagnostic workflow | ✅ PASS | N/A | [View](validation_results/a001_single_diagnostic) |
| Multitrack (Add Another Finding) | ❌ FAIL | UNKNOWN | [View](validation_results/phase2-multitrack-simple) |
| Multitrack isolation (no cross-contamination) | ✅ PASS | N/A | [View](validation_results/multitrack-isolation) |
| Fresh load diagnostic | ✅ PASS | N/A | [View](validation_results/diagnostic-phase2-fresh-load) |
| Regression - multitrack | ✅ PASS | N/A | [View](validation_results/final-regression-multitrack) |

## Metrics

**Total Tests:** 5
**Passed:** 4
**Failed:** 1
**Pass Rate:** 80.0%

## Artifacts

All test artifacts (videos, traces, screenshots, HTML reports) are saved in:

```
validation_results/
├── a001_single_diagnostic/
│   ├── report.html
│   ├── artifacts/
│   │   ├── *.webm (video recording)
│   │   └── *.png (screenshots)
│   └── *.json (trace files)
├── phase2-multitrack-simple/
│   └── ...
└── [other test directories]
```

**To review results:**
1. Open `validation_results/<test-name>/report.html` in a browser
2. Watch `validation_results/<test-name>/artifacts/*.webm` for video playback
3. Check trace files for detailed execution timeline

## Environment Report

Full environment startup report:

```
╔════════════════════════════════════════════════════════════════╗
║                 ENVIRONMENT REPORT                             ║
╚════════════════════════════════════════════════════════════════╝

Generated: 2026-06-28 21:04:45

STARTUP STATUS:
  Backend start:     PASS
  Frontend start:    PASS
  Smoke test:        PASS

RUNTIME STATUS:
  Runtime stability: PASS
  Unexpected crash:  NO
  Traceback found:   NO

RUNTIME FAILURES (if any):
  Reason: 
  Time:   

SERVICES:
  Backend:  http://0.0.0.0:8000 (PID: 80553)
  Frontend: http://localhost:8080 (PID: 80554)
  Monitor:  [ready]

LOGS:
  Backend:  /Users/dr.murzalin/Projects/OGK-CT-Expert-Navigator/logs/backend.log
  Frontend: /Users/dr.murzalin/Projects/OGK-CT-Expert-Navigator/logs/frontend.log

OVERALL STATUS:
  All checks PASSED - Environment is READY
  Safe to run Playwright tests
  Background monitor is active

Health check interval: 5 seconds
Monitor will stop when Playwright tests complete.

Last backend log (30 lines):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

====================================================================================================
[SAFETY AUDIT] ClinicalDescriptionBuilder.build_description ENTRY
[SAFETY AUDIT] INPUT findings (1): ['ground_glass']
[SAFETY AUDIT] INPUT location_context: {'laterality': 'right', 'cranio_caudal': 'upper', 'axial_distribution': 'subpleural', 'extent': 'focal', 'symmetry': 'asymmetric', 'subpleural_sparing': None, 'source': 'structured_finding', 'confidence': 0.0}
====================================================================================================

[DEBUG_SECTION] Captured structured_findings_list: 1 findings
[DEBUG_SECTION] Active finding: ground_glass
[DEBUG_SECTION] Processing 1 structured findings for derivation
[DEBUG_SECTION] LocationEvidenceAdapter imported successfully
[DEBUG_SECTION] Finding 0: derived 4 features
[DEBUG_SECTION] Building backend_received array from 1 findings
[DEBUG_SECTION] Added finding 0 to backend_received: pattern=ground_glass
[DEBUG_SECTION] Active finding index: 0, derived features count: 4
[DEBUG_SECTION] Populated all debug fields. selected_pattern=ground_glass

====================================================================================================
BACKEND: DEBUG STRUCTURED FINDING INFO
====================================================================================================
selected_pattern: ground_glass
selected_region: right_upper
selected_location_context: True
structured_finding_created: True
derived_location_features count: 4
  Features: ['focal_process', 'upper_predominance', 'asymmetric_distribution', 'subpleural_distribution']
backend_received_structured_findings count: 1
====================================================================================================

INFO:     127.0.0.1:59547 - "POST /analyze HTTP/1.1" 200 OK
```

## Conclusion

Final Status: **TECHNICAL_VALIDATION_FAIL ❌**

