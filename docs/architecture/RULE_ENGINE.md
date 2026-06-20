# RULE ENGINE

## Purpose

Rule Engine is the reasoning core that evaluates findings and produces diagnostic hypotheses.

It must use a hybrid model.

Not pure score.

Not pure checklist.

---

# Hybrid Reasoning Model

The engine combines:

1. Required features
2. Supporting weighted features
3. Negative weighted features
4. Syndrome triggers
5. Excluding / alternative-pattern features
6. Active guidance rules

---

# Why Hybrid Model

Radiological diagnosis cannot be reduced to simple scoring.

Example:

Honeycombing has high value for UIP.

But if there is marked air trapping and centrilobular nodules, fibrotic HP must rise.

Therefore the engine must evaluate:

- presence
- absence
- pattern combination
- anatomical distribution
- contradictions

---

# Processing Pipeline

Input:

- findings
- aggregated findings
- negative findings
- clinical context

Processing:

1. Normalize findings
2. Aggregate by pattern and anatomy
3. Check required features
4. Detect syndromes
5. Apply weighted support
6. Apply negative features
7. Detect conflicting pattern
8. Generate differential list
9. Generate next best question

Output:

- primary candidate
- alternative candidates
- supporting features
- conflicting features
- recommended checks
- next question

---

# Core Rule

Diagnosis is never generated from one feature.

Diagnosis requires a pattern constellation.

---

# Example

Known:

- reticulation
- traction bronchiectasis
- subpleural distribution
- basal predominance

UIP:

Required features satisfied.

Supporting features present.

HP:

Incomplete because air trapping unknown.

Next question:

Есть ли воздушная ловушка?

---

# Decision Categories

The engine may output:

- compatible
- strongly compatible
- alternative pattern possible
- insufficient data
- conflicting features present

No percentages.

---

# Forbidden

The engine must not show raw numerical scores to physician.

Scores may exist internally.

Physician-facing output must be clinical reasoning.