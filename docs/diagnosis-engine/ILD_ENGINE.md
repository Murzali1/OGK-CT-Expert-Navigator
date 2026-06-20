# ILD ENGINE

# Purpose

Core reasoning engine for interstitial lung disease.

This engine is responsible for:

- UIP
- Probable UIP
- Indeterminate UIP
- Fibrotic NSIP
- Cellular NSIP
- Fibrotic HP
- COP
- DIP
- RB-ILD
- LIP
- CTD-ILD
- Sarcoidosis

---

# Diagnostic Philosophy

The engine never reasons from diagnosis.

Wrong:

Ground Glass
→ UIP

Correct:

Findings
→ Syndrome
→ Diagnostic Hypotheses
→ Differential Diagnosis

---

# Reasoning Levels

Level 1
Finding Recognition

Level 2
Pattern Aggregation

Level 3
Syndrome Formation

Level 4
Differential Diagnosis

Level 5
Report Generation

---

# Level 1

Finding Recognition

Input:

- Ground Glass
- Reticulation
- Honeycombing
- Traction Bronchiectasis
- Air Trapping
- Mosaic Attenuation
- Centrilobular Nodules

Output:

Structured Findings

---

# Level 2

Pattern Aggregation

Example

Input:

Reticulation
Reticulation
Reticulation
Reticulation

Output:

Reticulation:
- bilateral
- subpleural
- lower lung predominant

---

# Level 3

Syndrome Formation

The engine must create syndromes.

Example:

Reticulation
+
Traction Bronchiectasis
+
Honeycombing
+
Subpleural
+
Basal

↓

Fibrotic UIP-like Syndrome

---

Example:

Ground Glass
+
Reticulation
+
No Honeycombing

↓

Fibrotic NSIP-like Syndrome

---

Example:

Ground Glass
+
Air Trapping
+
Mosaic Attenuation
+
Centrilobular Nodules

↓

Fibrotic HP-like Syndrome

---

# Level 4

Differential Diagnosis

The engine ranks diagnoses.

No percentages.

Only:

Primary Diagnosis

Alternative Diagnoses

---

# Level 5

Report Generation

Generate:

1 Description

2 Differential Diagnosis

3 Impression

4 Diagnostic Justification

---

# Active Diagnostic Guidance

At all times the engine must know:

What is already known?

What is still unknown?

What question would reduce uncertainty most?

---

# Key Rule

One Question At A Time

The system must never display:

20 questions

Instead:

Display the single most informative question.