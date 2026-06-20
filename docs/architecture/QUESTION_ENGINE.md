# QUESTION ENGINE

## Purpose

Question Engine is the central intelligence layer of the system.

Its responsibility is not diagnosis.

Its responsibility is selecting the next most useful question.

The engine maximizes diagnostic information gain per question.

---

# Core Principle

The system must never ask random questions.

Every question must reduce diagnostic uncertainty.

Questions are selected to:
1. Resolve competing diagnostic hypotheses
2. Evaluate critical missing findings
3. Confirm or exclude syndromic patterns
4. Activate additional reasoning pathways

---

# Main Task

At any moment the engine knows:

1. What findings are confirmed (and their characteristics)
2. What findings are negative (explicitly ruled out)
3. What findings are unknown
4. Current active syndromes
5. Current diagnostic hypotheses (ranked)
6. Clinical context (optional)

The next question must maximize diagnostic information gain.

---

# Question Selection Algorithm

## Step 1: Generate Candidate Questions

Source candidate questions from:
1. PATTERN_LIBRARY.md Guidance Rule for each confirmed pattern
2. RULE_ENGINE unknown discriminating features
3. SYNDROME_ENGINE active syndrome requirements
4. Related findings from confirmed patterns

Example:

Current confirmed patterns:
- reticulation
- traction_bronchiectasis
- subpleural_distribution
- basal_predominance

Candidate questions (from PATTERN_LIBRARY.md Guidance Rules):
- Honeycombing? (from reticulation guidance)
- Air Trapping? (from traction_bronchiectasis guidance)
- Mosaic Attenuation? (from related findings)
- Centrilobular Nodules? (from related findings)

---

## Step 2: Calculate Clinical Impact

For each candidate question, estimate impact on differential diagnosis.

### Information Gain Calculation

```
clinical_impact(question) = 
  Σ |rank_differential_if_YES - rank_differential_if_NO|
    for each diagnosis in current differential
```

Higher impact = question more useful for ranking diagnoses.

### Impact Categories

**Critical Impact:**
- If YES/NO would reverse top 2 diagnoses
- Example: Air trapping (UIP vs. fibrotic HP)
- Example: Honeycombing (confirms UIP, downgrades NSIP)

**High Impact:**
- If YES/NO would move primary candidate significantly
- Example: Centrilobular nodules (supports HP, not UIP)
- Example: Consolidation distribution (infection vs. organizing pneumonia)

**Moderate Impact:**
- If YES/NO would improve confidence but not change rank
- Example: Severity details (mild vs. moderate)
- Example: Architectural distortion confirmation

**Low Impact:**
- If YES/NO would have minimal effect on differential
- Example: Specific anatomical detail already covered
- Example: Rare patterns when common patterns already clear

---

## Step 3: Evaluate Unknown Discriminating Features

Identify which unknown findings most strongly discriminate between competing diagnoses.

### Algorithm

```
discriminating_value(unknown_feature) = 
  Σ |support_for_diagnosis_A - support_for_diagnosis_B|
    for each competing hypothesis pair
```

Features with high discriminating value should be prioritized.

### Example

Current differential:
1. UIP (primary)
2. Fibrotic HP (alternative)

Discriminating features:
- air_trapping: (UIP = low support, HP = high support) → HIGH value
- centrilobular_nodules: (UIP = low support, HP = high support) → HIGH value
- honeycombing: (UIP = very high support, HP = moderate support) → HIGH value
- architectural_distortion: (UIP = high support, HP = low support) → HIGH value

Highest discriminating: air_trapping or honeycombing

---

## Step 4: Filter by Negative Findings

Negative findings already recorded should not be asked again.

Example:
- If air_trapping = NO (already negative), skip asking "air trapping?"
- If honeycombing = NO (already negative), skip asking "honeycombing?"

BUT:

If negative finding CONFLICTS with current diagnosis:
- Example: "no honeycombing" BUT UIP diagnosis suspected
- Action: Reconsider UIP downgrade or ask for confirmation

---

## Step 5: Rank Candidate Questions

Rank candidates by:
1. Clinical impact (primary)
2. Discriminating value (secondary)
3. Syndrome requirements (tertiary)
4. Active guidance rules (quaternary)

Select top-ranked question.

---

## Step 6: One Question At A Time

Deliver single question to user.

Question format:
```
[Pattern-Specific Question from PATTERN_LIBRARY.md Core Questions]

Examples:
- Есть ли сотовое лёгкое?
- Есть ли воздушная ловушка?
- Есть ли ретикуляция?
- Есть ли центрилобулярные узелки?
```

User response:
- Binary (yes/no)
- Multi-option (multiple choices for single dimension)
- Unknown ("I'm not sure")

System updates findings and reruns algorithm.

---

# One Question At A Time (Clarification)

**What this means:**

One question on the screen at a time.

Questions may have multiple answer options (e.g., Severity: Mild / Moderate / Severe).

**What this does NOT mean:**

- Questions are restricted to yes/no only
- All characteristic dimensions must be asked separately
- System cannot ask compound questions

**What this enables:**

- User focus on single diagnostic dimension
- Clean UI (not form-like)
- Expert consultation feel

**Example:**

CORRECT (One question at a time):
```
Screen 1: Есть ли воздушная ловушка?
          - Да
          - Нет
          - Неясно

Screen 2: Есть ли мозаичность в поле воздушной ловушки?
          - Диффузная
          - Локальная
          - Отсутствует
          - Неясно
```

INCORRECT (Multiple questions):
```
Screen: Please answer all of the following:
  1. Air trapping?
  2. Mosaic attenuation?
  3. Centrilobular nodules?
  4. Traction bronchiectasis?
  5. Reticulation?
  [Form with 5 questions]
```

---

# Syndrome Competition

Multiple syndromes may be active simultaneously.

Question Engine must discriminate between competing syndromes.

### Example

Current state:
- Fibrotic UIP-like Syndrome: 90% feature match
- Fibrotic NSIP-like Syndrome: 70% feature match
- Fibrotic HP-like Syndrome: 60% feature match

All syndromes active. Ranking by evidence.

Next question should:
1. Test features distinguishing UIP from NSIP (honeycombing vs. GGO)
2. Test features distinguishing UIP from HP (air trapping)

Priority: Test honeycombing (UIP-specific)
Then: Test air trapping (HP-specific)
Then: Test GGO (NSIP-specific)

---

# Negative Findings Impact

Negative findings (explicit absence) influence question selection.

### Algorithm

If diagnosis D expects feature F:
```
IF finding_F = NO
THEN:
  - Reduce confidence in diagnosis D
  - Consider alternative diagnosis D'
  - OR ask for confirmation ("Are you sure F is absent?")
```

### Example

Scenario: UIP diagnosis suspected, but honeycombing = NO

UIP typically requires honeycombing (definite) or traction_bronchiectasis (probable).

Actions:
1. Downgrade to "Probable UIP" or "Indeterminate UIP"
2. Ask for confirmation: "Есть ли сотовое лёгкое? Пожалуйста переоценить регионы."
3. OR shift to "Fibrotic NSIP" (which explicitly excludes honeycombing)

---

# Guidance Categories

## Critical Question

Can dramatically change diagnosis.

Triggers: Required feature for top diagnosis is unknown.

Example:
- Honeycombing for UIP (moves UIP from "probable" to "definite")
- Air trapping for HP (distinguishes UIP vs. HP)

Metadata:
```
{
  "priority": "critical",
  "impact": "reverses_differential",
  "related_diagnoses": ["UIP", "Fibrotic HP"]
}
```

---

## High Value Question

Can significantly change differential diagnosis.

Triggers: Discriminating feature between top 2-3 candidates.

Example:
- Centrilobular nodules (supports HP over UIP)
- Consolidation distribution (supports OP over UIP)

Metadata:
```
{
  "priority": "high",
  "impact": "moves_primary_candidate",
  "related_diagnoses": ["Fibrotic NSIP", "Fibrotic HP"]
}
```

---

## Supporting Question

Improves confidence in current diagnosis.

Triggers: Secondary features or confirmation details.

Example:
- Architectural distortion (supports fibrosis)
- Volume loss (supports chronic disease)

Metadata:
```
{
  "priority": "supporting",
  "impact": "increases_confidence",
  "related_diagnoses": ["UIP"]
}
```

---

# Active Diagnostic Guidance

The engine can proactively recommend findings to evaluate.

Does NOT force interaction. Appears as optional suggestion.

### Guidance Rules

```
IF (current_syndrome = Fibrotic UIP-like)
  AND (honeycombing = unknown)
  AND (air_trapping = unknown)
THEN recommend:
  "To confirm UIP pattern:
    - Evaluate for honeycombing
    - Evaluate for air trapping presence/absence"
```

### UI Pattern

Display recommendation as:
```
Recommended To Check:
  → Honeycombing
  → Air trapping
  → Centrilobular nodules
```

Without forcing user to answer. User may click through for question or continue.

---

# Example Walkthrough

## Scenario

Current state:
- Confirmed: ground glass opacity, reticulation, subpleural, basal
- Negative: none
- Unknown: honeycombing, air trapping, centrilobular nodules, consolidation
- Differential: UIP (primary), NSIP (alternative), HP (alternative)

## Algorithm Execution

### Step 1: Generate Candidates
From PATTERN_LIBRARY.md Guidance Rules:
- Ground Glass: "Есть ли ретикуляция?" → already confirmed, skip
- Reticulation: "Есть ли тракционные бронхоэктазы?" → unknown, add
- But subpleural + basal → focus on fibrosis pathway

Candidates:
- Honeycombing?
- Air trapping?
- Traction bronchiectasis?
- Architectural distortion?

### Step 2: Calculate Impact

```
air_trapping:
  IF yes → HP up (0.60 → 0.80), UIP down (0.90 → 0.70)
  IF no → HP down (0.60 → 0.40), UIP stable (0.90 → 0.85)
  Impact = |0.80-0.70| + |0.40-0.60| = 0.10 + 0.20 = 0.30 (HIGH)

honeycombing:
  IF yes → UIP up (0.90 → 0.95), NSIP down (0.70 → 0.50)
  IF no → UIP down (0.90 → 0.75), NSIP up (0.70 → 0.80)
  Impact = |0.95-0.75| + |0.50-0.80| = 0.20 + 0.30 = 0.50 (VERY HIGH)

traction_bronchiectasis:
  IF yes → UIP up, NSIP stable
  IF no → UIP down, NSIP down
  Impact = 0.20 (MODERATE)
```

### Step 3: Evaluate Discriminating Features

UIP vs. NSIP: honeycombing (UIP-specific)
UIP vs. HP: air trapping (HP-specific)

Ranking:
1. Honeycombing (0.50 impact, required for definite UIP)
2. Air trapping (0.30 impact, distinguishes UIP from HP)
3. Traction bronchiectasis (0.20 impact)

### Step 4: No Negatives to Filter

All unknowns are eligible.

### Step 5: Select Top Question

**Winner: Honeycombing**

Reasoning:
- Highest clinical impact
- Required feature for UIP definition
- Directly discriminates UIP from NSIP
- Critical for moving UIP to "definite" status

### Step 6: Present Question

```
Screen presents:

Есть ли сотовое лёгкое?

[Yes] [No] [Unsure]
```

User answers.

System reruns algorithm with new finding:
- If yes: UIP elevated to "definite", move to confirming HP vs. UIP
- If no: UIP downgraded to "probable", NSIP elevated
- If unsure: Keep question for later, move to next discriminator (air trapping)

---

# Learning Principle

The engine should behave like an expert thoracic radiologist.

Not like a checklist.

Not like a form.

Not like a chatbot.

Every question must feel intentional.

Intentionality comes from:
- Clinical reasoning (findings activate differential)
- Information gain (question resolves uncertainty)
- Sequence (most discriminating first)
- Timing (ask when answer matters)

---

# Technical Constraints

1. **Single question delivery** — one screen, one question
2. **Multi-option answers allowed** — for single dimension (severity, distribution, etc.)
3. **Response time** — question selected within 200ms
4. **No predetermined sequences** — dynamic based on answers
5. **Feedback loop** — each answer triggers recomputation
6. **Graceful degradation** — if uncertainty, move to next question rather than hang