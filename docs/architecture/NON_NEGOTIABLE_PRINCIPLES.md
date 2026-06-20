# NON NEGOTIABLE PRINCIPLES

## Purpose

These principles must never be violated.

Any proposed architecture, feature, workflow, UI change or AI enhancement must be evaluated against these principles.

If a proposal violates these principles, it must be rejected.

---

# Principle 1

The system is a Radiology Copilot.

Not a PACS.

Not a report generator.

Not a chatbot.

Not an AI detector.

---

# Principle 2

The physician identifies findings.

The system interprets findings.

The system does not discover findings automatically.

---

# Principle 3

The anatomical map is the primary object of interaction.

The workflow starts with:

Location
→ Finding
→ Characteristics
→ Reasoning

Never:

Diagnosis
→ Findings

---

# Principle 4

Location must be determined automatically.

The physician should not manually enter:

- lung
- lobe
- segment
- subpleural location
- centrilobular location
- peribronchovascular location

The system derives anatomy from the selected map region.

---

# Principle 5

One Question At A Time.

The system must never display:

- long forms
- large questionnaires
- checklists with dozens of options

The system behaves like an expert consultant.

---

# Principle 6

The system must ask the most useful next question.

Not the next question in a predefined sequence.

Question selection must reduce diagnostic uncertainty.

---

# Principle 7

The system reasons from findings.

Never from diagnosis.

Correct:

Findings
→ Syndrome
→ Differential Diagnosis
→ Impression

Wrong:

Finding
→ Diagnosis

---

# Principle 8

Negative findings are clinical knowledge.

Examples:

- no honeycombing
- no air trapping
- no centrilobular nodules

These findings must influence reasoning.

---

# Principle 9

The system must preserve ambiguity.

If several diagnoses remain possible, all must remain visible.

The system must not force premature closure.

---

# Principle 10

No percentages.

Forbidden:

- 83%
- 71%
- 42%

Allowed:

- Primary Candidate
- Alternative Diagnosis
- Less Likely Diagnosis

---

# Principle 11

The final diagnosis belongs to the physician.

The system recommends.

The physician decides.

---

# Principle 12

Every diagnostic hypothesis must explain itself.

The system must show:

Supporting Findings

Conflicting Findings

Recommended Additional Evaluation

No black-box reasoning.

---

# Principle 13

The system must actively prevent missed findings.

If important discriminating findings are unknown, the system should suggest evaluating them.

---

# Principle 14

The system must generate a complete report.

Output includes:

1. Description

2. Differential Diagnosis

3. Impression

4. Diagnostic Justification

---

# Principle 15

Everything not marked as abnormal is considered normal.

Normal structures must be automatically described.

---

# Principle 16

The system should teach while working.

The physician should gradually learn expert thoracic CT reasoning through interaction.

---

# Principle 17

UI must remain clean.

Preferred:

- Apple
- Linear
- Arc
- Raycast

Avoid:

- PACS-like interfaces
- Bootstrap dashboards
- ERP-style screens
- crowded layouts

---

# Principle 18

The product is designed to become the radiologist's second screen.

Every feature should strengthen this role.

---

# Principle 19

Clinical reasoning has higher priority than UI.

If a trade-off exists:

Clinical reasoning wins.

---

# Principle 20

The project's main intellectual property is the reasoning engine.

Not the interface.

Not report generation.

Not visual design.

The reasoning model is the core asset.