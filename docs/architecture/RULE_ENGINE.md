# RULE ENGINE

## Purpose

Rule Engine is the reasoning core that evaluates findings and produces diagnostic hypotheses.

It must use a hybrid model.

Not pure score.

Not pure checklist.

The engine transforms findings into diagnostic compatibility assessments.

---

# Hybrid Reasoning Model

The engine combines:

1. Required features (mandatory for diagnosis)
2. Supporting features (weight and context-dependent)
3. Negative features (absence is clinically significant)
4. Syndrome triggers (pattern constellations)
5. Conflicting features (shift differential away)
6. Active guidance rules (recommend next evaluation)

---

# Why Hybrid Model

Radiological diagnosis cannot be reduced to simple scoring.

Example:

Honeycombing has high value for UIP.

But if there is marked air trapping and centrilobular nodules, fibrotic HP must rise.

Therefore the engine must evaluate:

- presence vs. absence
- pattern combinations
- anatomical distribution
- contradictions between features
- clinical context modification

---

# 1. REQUIRED FEATURES

Required features are mandatory for a diagnosis to be considered.

If a required feature is absent, the diagnosis is ruled out or downgraded to "insufficient data."

## Example: Definite UIP

```
Required features (ALL must be present):
  - reticulation
  - subpleural_distribution
  - basal_predominance

AND one of:
  - honeycombing
  - traction_bronchiectasis
```

If reticulation is absent → UIP ruled out.

If traction_bronchiectasis AND honeycombing both absent → UIP downgraded to "Probable UIP" or "Insufficient Data."

## How to Use

- Load pattern from PATTERN_LIBRARY.md Diagnostic Impact section
- Parse "Required:" bullets
- Check presence of required findings
- If all required present → continue to supporting features
- If any required absent → downgrade diagnosis or stop evaluation

---

# 2. SUPPORTING FEATURES

Supporting features increase confidence in diagnosis.

Multiple supporting features increase weight.

Weighting is relative (not absolute scores).

## Feature Weight Categories

### Very High Weight (prefer over alternatives)
- Example: honeycombing for UIP
- Example: traction_bronchiectasis for fibrosis
- These features strongly shift differential toward one diagnosis

### High Weight
- Example: reticulation for UIP
- These features support but are not definitive alone

### Moderate Weight
- Example: limited ground glass opacity for UIP
- These features provide incremental support

## Accumulation Logic

```
Supporting_Confidence = 
  (count_very_high_weight × 3) + 
  (count_high_weight × 2) + 
  (count_moderate_weight × 1)
```

Higher accumulation = higher confidence in diagnosis.

Example:
- If both honeycombing AND traction_bronchiectasis present → very high confidence
- If only reticulation present → moderate confidence

---

# 3. NEGATIVE FEATURES

Negative findings (absence of expected findings) are clinically significant.

Absence of a typical feature may:
- Reduce confidence in diagnosis
- Shift differential toward alternative
- Trigger active guidance to evaluate missing finding

## Example: Negative Features for UIP

```
Very Strong Negative (rules out or downgrades):
  - diffuse_centrilobular_nodules (suggests HP, not UIP)
  - marked_air_trapping (suggests HP, not UIP)
  - upper_lung_predominance (suggests HP or sarcoidosis, not UIP)

Strong Negative:
  - diffuse_ground_glass_without_fibrosis (suggests infection/edema, not classic fibrosis)
  - extensive_consolidation (suggests pneumonia, not UIP)
```

## How to Use

- Load pattern from PATTERN_LIBRARY.md "Negative Findings That Matter" section
- Check for each listed negative finding
- If negative finding present → reduce confidence OR shift alternative up
- If expected finding absent (negative) AND unknown → flag for active guidance

---

# 4. SYNDROME TRIGGERS

Syndromes are intermediate diagnostic patterns (e.g., "Fibrotic UIP-like Syndrome").

Syndromes are detected from constellation of findings, not individual findings.

Multiple syndromes can be active simultaneously.

## Syndrome Activation Logic

```
IF (finding_set ⊆ syndrome_features) THEN syndrome_active = true
```

Syndromes are not exclusive:
- Same findings may activate multiple syndromes
- System ranks syndromes by degree of feature match
- All active syndromes are preserved (no premature closure)

## Example: Multiple Active Syndromes

Known findings:
- reticulation
- honeycombing
- subpleural distribution
- basal predominance
- air trapping

Active syndromes:
1. Fibrotic UIP-like Syndrome (90% feature match)
2. Fibrotic HP-like Syndrome (60% feature match)

Both syndromes remain in differential.

System next asks: "Есть ли центрилобулярные узелки?" to discriminate.

---

# 5. CONFLICTING FEATURES

Conflicting features are findings that argue AGAINST a diagnosis.

When conflicting features are present, diagnosis remains possible but with lower confidence.

## Conflict Resolution

If diagnosis A has:
- All required features: present
- Supporting features: present
- Conflicting features: present

Output:
```
Diagnosis A: Compatible
Supporting: [list]
Conflicting: [list]
Confidence: Lower
Next Question: Evaluate conflicting feature
```

Physician sees both support AND conflict. No forced closure.

## Example

Diagnosis: UIP
Supporting: honeycombing, traction_bronchiectasis, reticulation, subpleural, basal
Conflicting: marked_air_trapping, centrilobular_nodules

Output to physician:
```
Primary Candidate: UIP
Supporting Findings:
  - honeycombing
  - traction bronchiectasis
  - reticulation

Conflicting Findings:
  - marked air trapping (suggests alternative: fibrotic HP)
  - centrilobular nodules (suggests alternative: fibrotic HP)

Recommendation:
To distinguish UIP from Fibrotic HP, please evaluate:
  - presence/extent of centrilobular nodules
  - mosaic attenuation pattern
```

---

# 6. ACTIVE GUIDANCE RULES

Active guidance rules generate "next best question" or "recommend checking."

Rules are triggered by specific finding patterns.

## Rule Structure

```
IF condition THEN action

Example:
  IF (reticulation = yes AND traction_bronchiectasis = unknown)
  THEN ask "Есть ли тракционные бронхоэктазы?"
  PRIORITY = Critical
```

## Rule Categories

### Critical Guidance
- If evaluation of this feature would resolve primary differential
- Example: Air trapping distinguishes UIP vs. fibrotic HP
- Trigger: Immediate next question

### High Value Guidance
- If evaluation would significantly modify diagnosis ranking
- Example: Honeycombing confirms vs. downgrades diagnosis
- Trigger: Recommend in active guidance UI element

### Supporting Guidance
- If evaluation would improve confidence but not change rank
- Example: Small airway disease details
- Trigger: Show in "recommended further checks" list

## Rule Priority Algorithm

```
priority = (information_gain) × (impact_on_differential)

Where:
  - information_gain = mutual_information(unknown_feature, current_differential)
  - impact_on_differential = |rank_with_feature - rank_without_feature|

Highest priority question = max(priority)
```

---

# 7. PHYSICIAN-FACING OUTPUT (NO PERCENTAGES)

Rule Engine generates diagnostic hypotheses in clinical language.

Output structure:

```
PRIMARY CANDIDATE
  Diagnosis: [name]
  Supporting Findings: [list]
  Conflicting Findings: [list]

ALTERNATIVE DIAGNOSES
  Diagnosis: [name]
  Supporting Findings: [list]
  Conflicting Findings: [list]

LESS LIKELY DIAGNOSES
  (shown only if user requests "show all")

RECOMMENDED NEXT EVALUATION
  To distinguish between [Candidate A] and [Candidate B]:
    - Please evaluate: [specific findings]
    - Next question: [specific question]
```

## Forbidden Output

NO:
- 87% UIP
- 0.92 confidence
- Score = 84

YES:
- UIP strongly supported by findings
- UIP is primary candidate but HP remains possible given air trapping
- To confirm UIP, we recommend evaluating air trapping and centrilobular nodules

---

# Processing Pipeline

Input:

- findings (from Finding Engine)
- aggregated findings (from aggregation)
- negative findings (explicitly recorded)
- clinical context (optional: age, smoking, exposure)

Processing:

1. Normalize findings (map to KNOWLEDGE_MODEL)
2. Aggregate by pattern and anatomy
3. For each diagnosis (from PATTERN_LIBRARY):
   a. Check required features → diagnosis valid or invalid
   b. Count supporting features → compute confidence
   c. Detect negative features → adjust confidence or shift alternative
   d. Detect conflicting features → note conflicts
4. Detect active syndromes from finding constellation
5. Rank diagnoses by confidence
6. Generate supporting/conflicting feature lists per diagnosis
7. Trigger active guidance rules to identify next question
8. Generate physician-facing output

Output:

- ranked diagnostic hypotheses
- supporting features per hypothesis
- conflicting features per hypothesis
- recommended next question
- recommended additional findings to evaluate

---

# Core Principle

Diagnosis is never generated from one feature.

Diagnosis requires a pattern constellation.

---

# Example Walkthrough

## Scenario: Fibrotic ILD

Confirmed findings:
- reticulation: yes (bilateral, basal, subpleural)
- traction_bronchiectasis: yes
- subpleural_distribution: yes
- basal_predominance: yes
- honeycombing: unknown
- air_trapping: unknown

Processing:

**Step 1: Check UIP Required Features**
```
Required: reticulation + subpleural + basal + (honeycombing OR traction_bronchiectasis)
Status: reticulation ✓, subpleural ✓, basal ✓, traction_bronchiectasis ✓
Result: UIP has valid required features
```

**Step 2: Check NSIP Required Features**
```
Required: bilateral_GGO + reticulation + basal + no_honeycombing
Status: GGO unknown, but reticulation ✓, basal ✓
Result: NSIP possibly valid (GGO unknown)
```

**Step 3: Check Fibrotic HP Required Features**
```
Required: fibrosis + air_trapping + mosaic_attenuation + centrilobular_nodules
Status: fibrosis ✓ (traction_bronchiectasis + reticulation), but air_trapping unknown
Result: HP partially supported; critical features unknown
```

**Step 4: Count Supporting Features**
```
UIP supporting: honeycombing (unknown - wait), architectural_distortion (unknown - wait)
Confidence: Moderate (has required, awaiting high-weight supporting features)

NSIP supporting: GGO (unknown), limited_air_trapping (unknown)
Confidence: Low (missing GGO)

HP supporting: none yet (air_trapping unknown)
Confidence: Low (critical features unknown)
```

**Step 5: Detect Conflicting Features**
```
No conflicting features yet recorded.
```

**Step 6: Trigger Active Guidance**
```
Air trapping = unknown AND (air_trapping discriminates UIP vs HP)
→ CRITICAL: Ask "Есть ли воздушная ловушка?"
→ This single finding will shift differential

Honeycombing = unknown AND (honeycombing confirms UIP)
→ HIGH: Ask "Есть ли сотовое лёгкое?"
→ This finding will significantly modify confidence
```

**Step 7: Rank Diagnoses**
```
1. UIP (Primary Candidate)
   Supporting: reticulation, traction_bronchiectasis, subpleural, basal
   Awaiting: honeycombing, air_trapping

2. Fibrotic NSIP (Alternative)
   Supporting: reticulation, basal
   Missing: GGO
   Conflicting: none

3. Fibrotic HP (Alternative, less likely)
   Supporting: none yet
   Missing: air_trapping, centrilobular_nodules
```

**Step 8: Generate Output**

```
PRIMARY CANDIDATE
  Diagnosis: UIP
  Supporting Findings:
    - Reticulation (bilateral, basal, subpleural)
    - Traction bronchiectasis
    - Subpleural distribution
    - Basal predominance

  Conflicting Findings: None

ALTERNATIVE DIAGNOSES
  Diagnosis: Fibrotic NSIP
  Supporting Findings:
    - Reticulation
    - Basal predominance
  Conflicting Findings:
    - No ground glass opacity detected (typical for NSIP)

  Diagnosis: Fibrotic HP
  Supporting Findings: None yet
  Conflicting Findings:
    - No air trapping detected (expected in HP)
    - No centrilobular nodules detected (expected in HP)

RECOMMENDED NEXT EVALUATION
  To confirm UIP and exclude Fibrotic HP:
    → Please evaluate for air trapping
    → Is there honeycombing?

  Next Question: Есть ли воздушная ловушка?
  Clinical Rationale: Air trapping would significantly support fibrotic HP
```

---

# Decision Categories

The engine may output:

- **Compatible** — findings match requirements
- **Strongly Compatible** — all required features present + multiple supporting
- **Alternative Pattern Possible** — some requirements met, but alternatives also possible
- **Insufficient Data** — cannot evaluate; ask more questions
- **Conflicting Features** — required features present but conflicting features also present (both possible, lower confidence)
- **Ruled Out** — required feature absent; diagnosis incompatible

No percentages. Always clinical reasoning.

---

# Technical Constraints

1. **No raw scores to physician** — internal scores may exist; output is clinical language
2. **Preserve ambiguity** — multiple diagnoses remain ranked, not forced to single conclusion
3. **Explain reasoning** — every diagnosis must show supporting/conflicting features
4. **Query efficiency** — rules must evaluate in <500ms per diagnosis
5. **Versioning** — rules are versioned with PATTERN_LIBRARY updates