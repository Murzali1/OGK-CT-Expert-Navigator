# OGK Source Of Truth

Purpose:

Resolve conflicts between assumptions, documentation, source code and runtime.

Priority order:

1. Runtime evidence
2. Source code
3. Documentation
4. Assumptions

Rules:

If runtime contradicts documentation:

RUNTIME WINS

If source code contradicts documentation:

SOURCE CODE WINS

Documentation must then be updated.

Never declare architectural facts from assumptions.

Every claim must include:

FILE:
FUNCTION:
LINE:
RUNTIME EVIDENCE:

If evidence conflicts:

Report:

CONFLICT DETECTED

Example:

Ground Glass has no questions.

Required:

- inspect runtime
- inspect source code
- inspect documentation

Only then issue verdict.

Possible verdicts:

VERIFIED
PARTIALLY VERIFIED
UNKNOWN
CONFLICT DETECTED

Never guess.
