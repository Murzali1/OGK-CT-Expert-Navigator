# QUESTION ENGINE

## Purpose

Question Engine is the central intelligence layer of the system.

Its responsibility is not diagnosis.

Its responsibility is selecting the next most useful question.

---

# Core Principle

The system must never ask random questions.

Every question must reduce diagnostic uncertainty.

---

# Main Task

At any moment the engine knows:

1. What findings are confirmed.
2. What findings are excluded.
3. What findings are unknown.
4. Current diagnostic hypotheses.
5. Current differential diagnosis.

The next question must maximize diagnostic information gain.

---

# Example

Known:

- Ground Glass
- Reticulation
- Subpleural Distribution
- Basal Predominance

Unknown:

- Traction Bronchiectasis
- Honeycombing
- Air Trapping

Current Differential:

1. UIP
2. Fibrotic NSIP
3. Fibrotic HP

Next Question:

Есть ли тракционные бронхоэктазы?

Reason:

This question has highest diagnostic value.

---

# Question Selection Algorithm

Step 1

Generate candidate questions.

Example:

- Honeycombing?
- Traction Bronchiectasis?
- Air Trapping?
- Mosaic Attenuation?

---

Step 2

Estimate impact on differential diagnosis.

---

Step 3

Select highest impact question.

---

Step 4

Ask only one question.

---

# Forbidden Behavior

Never ask:

- all questions at once
- complete forms
- long checklists

---

# Guidance Categories

## Critical Question

Can dramatically change diagnosis.

Example:

Есть ли сотовое лёгкое?

---

## High Value Question

Can significantly change differential diagnosis.

Example:

Есть ли воздушная ловушка?

---

## Supporting Question

Improves confidence.

Example:

Есть ли умеренная деформация архитектоники?

---

# Active Diagnostic Guidance

The engine can proactively recommend:

Recommended To Check:

- Honeycombing
- Air Trapping
- Centrilobular Nodules

without forcing user interaction.

---

# Learning Principle

The engine should behave like an expert thoracic radiologist.

Not like a checklist.

Not like a form.

Not like a chatbot.

Every question must feel intentional.