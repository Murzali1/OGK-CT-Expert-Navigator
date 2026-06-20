# SYSTEM DATAFLOW

## Purpose

Defines how information moves through the system.

---

# Step 1

Physician clicks anatomical map.

Output:

Anatomical Context

Example:

{
  "lung": "right",
  "lobe": "RLL",
  "segment": "S10",
  "zone": "subpleural"
}

---

# Step 2

Physician selects pattern.

Example:

Reticulation

Output:

Draft Finding

---

# Step 3

Question Engine activated.

Goal:

Reduce uncertainty.

Output:

Updated Finding

---

# Step 4

Finding Engine stores finding.

Output:

Structured Finding

---

# Step 5

Finding Aggregation

Multiple findings become:

Aggregated Findings

---

# Step 6

Syndrome Engine

Input:

Aggregated Findings

Output:

Detected Syndromes

---

# Step 7

Rule Engine

Input:

Syndromes
Findings
Negative Findings

Output:

Diagnostic Compatibility

---

# Step 8

Differential Engine

Output:

Primary Candidate

Alternative Diagnoses

Conflicting Diagnoses

---

# Step 9

Question Engine Re-evaluation

Generate:

Most Valuable Next Question

---

# Step 10

Report Engine

Generate:

Description

Differential Diagnosis

Impression

Diagnostic Justification