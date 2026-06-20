# REPORT ENGINE

## Purpose

Transform structured findings into a complete thoracic CT report.

The report engine is the final layer of the system.

Input:

- findings
- aggregated findings
- syndromes
- differential diagnosis
- selected final diagnosis

Output:

- description
- differential diagnosis
- impression
- justification

---

# Report Structure

1 Description

2 Differential Diagnosis

3 Impression

4 Diagnostic Justification

---

# Description Generation

Principle:

Everything not marked as abnormal is considered normal.

Example:

If physician does not mark:

- pleural effusion
- lymphadenopathy
- tracheal abnormality

System generates:

Trachea and major bronchi are patent.

No pleural effusion.

No pathologically enlarged mediastinal lymph nodes.

---

# Abnormal Findings

Marked findings replace normal text.

Example:

Finding:

reticulation

Generated description:

Reticular interstitial changes are present within bilateral lower lobes.

---

# Differential Diagnosis Section

Structure:

Diagnosis

Supporting Findings

Conflicting Findings

---

Example

UIP

Supporting Findings:

- honeycombing
- traction bronchiectasis
- reticulation
- basal predominance

Conflicting Findings:

none

---

Fibrotic HP

Supporting Findings:

- fibrosis

Conflicting Findings:

- no air trapping
- no centrilobular nodules

---

# Impression Section

Contains selected primary diagnosis.

Example:

CT findings are most compatible with UIP pattern interstitial lung disease.

---

# Diagnostic Justification

Required section.

The system must explain why the diagnosis was suggested.

Example:

The conclusion is based on:

- subpleural distribution
- basal predominance
- reticulation
- traction bronchiectasis
- honeycombing

---

# Safety Rule

If no findings are present:

Display warning:

No abnormal findings have been recorded.

Please confirm that the study is normal.

The physician may continue.

No hard stop allowed.

---

# Report Language

Output language:

Russian

Future:

English
Kazakh

---

# Important Rule

The report engine must never invent findings.

Only findings confirmed by physician may appear in report.