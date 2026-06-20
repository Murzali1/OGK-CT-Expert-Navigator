# SYSTEM CONCEPTS CLARIFICATION

This document explicitly defines 4 critical concepts that were ambiguous in earlier architecture documentation.

These clarifications resolve tensions identified in AUDIT_ARCHITECTURE_V1.md.

---

# 1. ONE QUESTION AT A TIME

## What This Means

**One question appears on the screen at a time.**

User sees:
```
[Single Question]

[Answer Options or Input]
```

## What This Does NOT Mean

- Questions are restricted to binary (yes/no) only
- Every dimension must be asked separately
- System cannot ask for multiple-choice answers

## What This Enables

- User cognitive focus on single diagnostic dimension
- Clean UI (not form-like, not checklist-like)
- Expert radiologist consultation feel
- Sequential refinement of findings

## Examples

### CORRECT: One Question with Multiple Options

```
Screen 1:
  Есть ли воздушная ловушка?
  
  [Да] [Нет] [Неясно]
```

Then (after answer):

```
Screen 2:
  Какова выраженность воздушной ловушки?
  
  [Лёгкая] [Умеренная] [Выраженная]
```

### CORRECT: One Question with Conditional Sub-Options

```
Screen:
  Есть ли ретикуляция?
  
  [Да →] [Нет] [Неясно]
  
  If [Да →]:
    Sub-question: Где располагается ретикуляция?
    [Субплевральное] [Центральное] [Диффузное]
```

### INCORRECT: Multiple Questions on One Screen

```
Screen (BAD):
  Please answer:
  1. Air trapping? [Да] [Нет]
  2. Mosaic? [Да] [Нет]
  3. Centrilobular nodules? [Да] [Нет]
  4. Honeycombing? [Да] [Нет]
```

## Technical Implementation

- QUESTION_ENGINE selects single question at time
- Finding Engine receives single answer
- System recomputes and selects next question
- UI displays one question per screen/interaction
- Each question may have 2-N answer options

## Rationale

Expert radiologist thinking is sequential:
1. Ask about dominant pattern
2. Get answer
3. Based on answer, ask most discriminating next question
4. Continue until differential is refined

System mirrors this cognitive flow.

---

# 2. AUTOMATIC LOCATION DETECTION

## What This Means

**System automatically determines anatomical location from user's map interaction.**

Physician clicks on anatomical map region.

System derives:
```
{
  "lung": "right",
  "lobe": "RLL",
  "segment": "S6",
  "axial_location": "subpleural",
  "craniocaudal_level": "basal",
  "zone_anatomy": { ...details... }
}
```

Physician does NOT manually enter:
- Lung (right/left)
- Lobe (RUL/RML/RLL/LUL/LLL)
- Segment (S1-S10 designation)
- Axial location (subpleural/central/peribronchovascular/centrilobular)
- Craniocaudal level (upper/mid/lower/basal/apical)

## What This Does NOT Prevent

Physician may still be asked questions about anatomical specificity AFTER location is automatically detected.

Example:
```
System detects: Location = RLL subpleural

Pattern Library question might ask:
  "Ja li ova izmenjenost u bazi?"
  (Is this change in the basal region?)
  
  [Ja, samo bazalno] [Javlja se i više] [Neizvesno]
```

This question is NOT about location detection (that's done).

This question is about CONFIRMING or REFINING within already-detected zone.

## Examples of Automatic Detection

User clicks on RLL subpleural region:
```
Automatically Set:
  - laterality: right
  - lobe: lower_lobe
  - segment: S6 (typical subpleural)
  - axial_location: subpleural
  - craniocaudal_level: lower_lung
```

User does NOT enter these manually.

## Examples of Permitted Questions After Detection

Once location is known, Pattern Library may ask:

```
Q: Does reticulation extend to the middle lobe?
A: [Yes] [No] [Unsure]
```

This is refinement WITHIN automatic framework, not re-entering location.

## Rationale

- Eliminates repetitive user entry
- Reduces errors in location documentation
- Maps are self-documenting
- Anatomical context improves Question Engine reasoning
- Conforms to NON_NEGOTIABLE_PRINCIPLES.md Principle 4

---

# 3. NEGATIVE FINDINGS AS FIRST-CLASS KNOWLEDGE

## What This Means

**Absence of findings is clinically significant and actively used in reasoning.**

Not just "no finding recorded."

Actively: "I looked for honeycombing, did not find it, this is important."

## How Negative Findings Participate

### In Rule Engine

```
IF diagnosis D requires feature F
AND finding_F = NO (explicitly absent)
THEN:
  - Reduce confidence in diagnosis D
  OR
  - Shift alternative diagnosis D' higher
  OR
  - Ask for confirmation
```

Example:
```
UIP typically has honeycombing.
Confirmed findings: reticulation, traction_bronchiectasis, subpleural, basal
But: honeycombing = NO

Output:
  Diagnosis: Probable UIP (not Definite UIP)
  Conflicting Findings:
    - No honeycombing (expected in definite UIP)
  Alternative Diagnoses:
    - Fibrotic NSIP (which typically excludes honeycombing)
```

### In Question Engine

```
IF finding_F = NO
AND finding_F is discriminating between diagnoses A and B
THEN:
  - Rerank diagnoses
  - May ask for confirmation of absence
  - Example: "Please reconfirm: no honeycombing in other regions?"
```

### In Syndrome Engine

```
Syndrome_UIP requires:
  - reticulation
  - subpleural_distribution
  - basal_predominance
  - (honeycombing OR traction_bronchiectasis)

IF all present except honeycombing
AND traction_bronchiectasis = YES
THEN: Syndrome_UIP = detected (probable, not definite)

IF honeycombing = NO
AND traction_bronchiectasis = NO
THEN: Syndrome_UIP = not activated
```

## Data Structure

```json
{
  "finding": "honeycombing",
  "status": "negative",
  "confidence": "high",
  "recording_time": "...",
  "region": "RLL",
  "notes": "Searched bilaterally, confirmed absent"
}
```

## Rationale

- Absence of expected finding lowers confidence
- Negative findings discriminate between diagnoses
- System should not ignore the null result
- Improves diagnostic reasoning accuracy

---

# 4. SIMULTANEOUS SYNDROME ACTIVATION

## What This Means

**Multiple syndromes can be active (detected) at the same time.**

System does NOT force premature closure to single syndrome.

All competing syndromes remain ranked and visible to physician.

## How Syndromes Are Detected

```
Syndrome_X is ACTIVE if:
  (finding_1 ∈ confirmed_findings)
  AND (finding_2 ∈ confirmed_findings)
  AND ... (all primary features present)
```

Multiple syndromes can satisfy this.

## Example: Multiple Active Syndromes

Confirmed findings:
- Reticulation: bilateral, basal, subpleural
- Traction bronchiectasis: yes
- Honeycombing: no
- Air trapping: yes (mild)
- Centrilobular nodules: yes

Syndrome Detection:

```
Fibrotic UIP-like Syndrome:
  Required: reticulation ✓, subpleural ✓, basal ✓, (honeycombing OR traction_bronchiectasis) ✓
  Status: ACTIVE (probable UIP; missing definite honeycombing)
  Feature Match: 90%

Fibrotic NSIP-like Syndrome:
  Required: GGO (unknown), reticulation ✓, basal ✓, no honeycombing ✓
  Status: ACTIVE (GGO unknown, but other features match)
  Feature Match: 70%

Fibrotic HP-like Syndrome:
  Required: fibrosis ✓, air trapping ✓, mosaic attenuation (unknown), centrilobular nodules ✓
  Status: ACTIVE (most features match; mosaic unknown)
  Feature Match: 80%
```

All three syndromes are ACTIVE.

## Ranking vs. Exclusion

Syndromes are RANKED by feature match, not EXCLUDED.

Output to physician:

```
ACTIVE SYNDROMES (by confidence):
1. Fibrotic UIP-like Syndrome (90% match)
2. Fibrotic HP-like Syndrome (80% match)
3. Fibrotic NSIP-like Syndrome (70% match)

All syndromes remain possible.
Next question should discriminate between them.
```

## Preventing Premature Closure

System preserves ambiguity per NON_NEGOTIABLE_PRINCIPLES.md Principle 9:

> "If several diagnoses remain possible, all must remain visible."

Syndromes are not "winner-take-all."

They are "rank-ordered-but-all-possible."

## Active Guidance During Multiple Syndromes

```
Current state: UIP (primary), HP (alternative), NSIP (alternative)

Recommended evaluation to discriminate:
  - Between UIP and HP: Please evaluate air trapping extent
  - Between UIP and NSIP: Please evaluate GGO
  - Between HP and NSIP: Please evaluate centrilobular pattern

Next question: Есть ли мозаичность, связанная с воздушной ловушкой?
(This question discriminates UIP/NSIP from HP)
```

## Technical Implementation

```
active_syndromes = {
  syndrome: Syndrome_Object,
  feature_match_score: float (0-1),
  ranking: int (1, 2, 3, ...),
  supporting_features: list,
  conflicting_features: list,
  confidence_level: string ("primary", "alternative", "less_likely")
}
```

All active syndromes stored and available for reasoning.

System may rank one as "primary" but does not delete others.

## Rationale

- Clinical reality: many diagnoses plausible given partial information
- Premature closure is dangerous (missed diagnosis)
- Progressive information gathering refines ranking
- Preserves diagnostic ambiguity until sufficient data present

---

# Interaction of Four Concepts

These four concepts work together in system operation:

```
1. USER CLICKS MAP
   ↓ (automatic location detection)
   Anatomy Model populated
   
2. USER SELECTS PATTERN
   ↓ (one question at a time)
   QUESTION_ENGINE asks discriminating question
   
3. USER ANSWERS
   ↓ (finding recorded, including negatives)
   Finding recorded as positive or NEGATIVE
   
4. SYSTEM RECOMPUTES
   ↓ (negative findings participate in reasoning)
   RULE_ENGINE applies negative findings
   SYNDROME_ENGINE activates multiple syndromes
   (syndromes active simultaneously, not exclusive)
   
5. SYSTEM SELECTS NEXT QUESTION
   ↓ (one question at a time, again)
   QUESTION_ENGINE ranks by impact on competing syndromes
   Asks next discriminating question
   
6. CYCLE REPEATS
   ↓
   Until differential refined or sufficient data gathered
```

---

# Resolution of Audit Tensions

These clarifications resolve three tensions from AUDIT_ARCHITECTURE_V1.md:

## Tension 1: One Question vs. 6-7 Questions in Pattern

**Resolution:**
- PATTERN_LIBRARY.md Core Questions are a MENU of possible questions
- QUESTION_ENGINE.md selects ONE per iteration from this menu
- Each question may have multiple answer options
- Questions not asked sequentially; dynamically selected by algorithm

---

## Tension 2: Location Automation vs. Location Questions

**Resolution:**
- Location automation handles lung/lobe/segment/zone (automatic)
- Pattern Library questions may ask about location REFINEMENT within zone
- These are not re-entries; they are clarifications within automatic framework

---

## Tension 3: Negative Findings as First-Class vs. Not Used

**Resolution:**
- Negative findings are explicitly recorded in FINDING_ENGINE
- RULE_ENGINE uses negatives to reduce confidence or shift alternatives
- QUESTION_ENGINE asks for confirmation if negative conflicts with diagnosis
- SYNDROME_ENGINE requires/excludes based on negative findings

---

# Document Status

This document is AUTHORITATIVE for:
- Interpreting other architecture documents
- Resolving ambiguities in system behavior
- Validating Question Engine implementations
- Validating Rule Engine implementations
- UI/UX design decisions

Version: 1.0  
Status: FINAL  
Applies To: MVP v1 and beyond
