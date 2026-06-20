# DIFFERENTIAL ENGINE

## Purpose

Generate ranked differential diagnosis based on:

- findings
- syndromes
- clinical context
- negative findings

The engine does not assign final diagnosis.

The engine generates diagnostic hypotheses.

Final diagnosis remains physician responsibility.

---

# Inputs

## Findings

Examples:

- ground glass opacity
- reticulation
- honeycombing
- traction bronchiectasis
- air trapping
- centrilobular nodules

---

## Syndromes

Examples:

- Fibrotic UIP-like Syndrome
- Fibrotic NSIP-like Syndrome
- Fibrotic HP-like Syndrome
- Organizing Pneumonia-like Syndrome

---

## Clinical Context

Optional:

- age
- sex
- smoking
- bird exposure
- autoimmune disease
- immunosuppression
- fever

---

## Negative Findings

Examples:

- no honeycombing
- no air trapping
- no centrilobular nodules

---

# Diagnostic Process

Step 1

Generate candidate diagnoses.

---

Step 2

Collect supporting findings.

---

Step 3

Collect conflicting findings.

---

Step 4

Rank hypotheses.

---

# Output Structure

Primary Diagnosis Candidate

Alternative Diagnoses

Supporting Findings

Conflicting Findings

Recommended Additional Checks

---

# Example

Primary Candidate

UIP

Supporting Findings

- honeycombing
- traction bronchiectasis
- reticulation
- basal predominance
- subpleural distribution

Conflicting Findings

- none

---

Alternative Diagnosis

Fibrotic HP

Supporting Findings

- fibrosis

Conflicting Findings

- no air trapping
- no centrilobular nodules

---

# Explanation Requirement

Every diagnosis must explain itself.

Forbidden:

UIP because score = 92

Required:

UIP supported by:

- honeycombing
- traction bronchiectasis
- reticulation
- subpleural distribution

---

# Active Guidance Integration

The engine can request additional evaluation.

Example:

To distinguish UIP from Fibrotic HP:

Please evaluate:

- air trapping
- centrilobular nodules
- mosaic attenuation

---

# No Percentages

The engine must never display:

78%
64%
31%

Use:

Primary Candidate

Alternative Candidate

Less Likely Candidate

instead.