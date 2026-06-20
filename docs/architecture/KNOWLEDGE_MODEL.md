# KNOWLEDGE MODEL

## Purpose

This document defines the core knowledge structure of the OGK CT Expert Navigator.

All engines must operate using this model.

No engine may invent its own data structure.

---

# Knowledge Hierarchy

Anatomy
    ↓
Finding
    ↓
Pattern
    ↓
Characteristics
    ↓
Aggregated Findings
    ↓
Syndrome
    ↓
Differential Diagnosis
    ↓
Report

---

# Anatomy

Represents location.

Examples:

- Right Lung
- Left Lung
- Right Upper Lobe
- Right Lower Lobe
- Segment S6
- Subpleural Region
- Peribronchovascular Region
- Centrilobular Region

Anatomy never contains diagnosis.

Only location.

---

# Finding

Smallest clinical observation.

Example:

Reticulation

Ground Glass

Traction Bronchiectasis

Nodule

Pleural Effusion

---

# Pattern

Defines radiological phenotype.

Pattern contains:

- definition
- questions
- related findings
- report phrases
- diagnostic relationships

Examples:

- ground_glass
- reticulation
- honeycombing
- consolidation
- cavity
- emphysema

---

# Characteristics

Additional descriptors.

Examples:

Distribution:

- focal
- multifocal
- diffuse

Severity:

- mild
- moderate
- severe

Location:

- subpleural
- centrilobular
- peribronchovascular

Predominance:

- upper
- middle
- lower
- basal

---

# Aggregated Findings

Multiple findings become one summarized observation.

Example:

Reticulation

Observed in:

- RLL
- LLL
- bilateral

Output:

Reticulation:
- bilateral
- basal
- subpleural

---

# Syndrome

Intermediate layer.

Examples:

Fibrotic UIP-like Syndrome

Fibrotic NSIP-like Syndrome

Fibrotic HP-like Syndrome

Organizing Pneumonia-like Syndrome

Sarcoid-like Syndrome

Infection-like Syndrome

---

# Differential Diagnosis

Generated from syndromes.

Structure:

Primary Candidate

Alternative Diagnoses

Less Likely Diagnoses

---

# Report

Final layer.

Contains:

1 Description

2 Differential Diagnosis

3 Impression

4 Diagnostic Justification

---

# Negative Findings

Negative findings are first-class knowledge.

Example:

Honeycombing = no

Air Trapping = no

Traction Bronchiectasis = no

These findings participate in reasoning.

---

# Clinical Context

Optional.

Examples:

- age
- smoking
- bird exposure
- autoimmune disease
- immunosuppression
- fever

Clinical context modifies diagnosis ranking.

---

# Active Guidance

Knowledge model must support:

Known Findings

Unknown Findings

Recommended Findings To Evaluate

The system should always know:

What should be checked next?

---

# Golden Rule

The system reasons from findings.

Never from diagnosis.