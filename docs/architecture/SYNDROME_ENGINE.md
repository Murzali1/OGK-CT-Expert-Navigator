# SYNDROME ENGINE

## Purpose

Transform findings into radiological syndromes.

The system should not jump directly from findings to diagnosis.

Intermediate syndrome generation is mandatory.

---

# Diagnostic Pipeline

Findings
→ Aggregated Findings
→ Syndrome
→ Differential Diagnosis
→ Impression

---

# Supported Syndromes

## Fibrotic UIP-like Syndrome

Features:

- reticulation
- traction bronchiectasis
- honeycombing
- subpleural distribution
- basal predominance

---

## Fibrotic NSIP-like Syndrome

Features:

- ground glass opacity
- reticulation
- traction bronchiectasis
- lower lobe predominance
- no honeycombing

---

## Fibrotic HP-like Syndrome

Features:

- fibrosis
- air trapping
- mosaic attenuation
- centrilobular nodules

---

## Organizing Pneumonia-like Syndrome

Features:

- consolidation
- ground glass opacity
- peripheral distribution

---

## Infection-like Syndrome

Features:

- consolidation
- ground glass opacity
- tree-in-bud
- acute pattern

---

## Sarcoid-like Syndrome

Features:

- perilymphatic nodules
- upper lobe predominance
- hilar lymphadenopathy

---

# Core Rule

One finding may belong to multiple syndromes.

Example:

Ground Glass

can support:

- NSIP
- HP
- Infection
- OP

The syndrome engine must preserve ambiguity.

---

# Output Example

Current Syndrome Ranking

1. Fibrotic UIP-like Syndrome

Supporting Features:

- honeycombing
- traction bronchiectasis
- reticulation

---

2. Fibrotic HP-like Syndrome

Supporting Features:

- air trapping

---

3. Fibrotic NSIP-like Syndrome

Supporting Features:

- ground glass opacity

---

# Explanation Requirement

Every syndrome must explain itself using findings.

No black box reasoning allowed.