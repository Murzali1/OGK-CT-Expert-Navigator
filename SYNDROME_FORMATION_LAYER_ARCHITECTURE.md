# Syndrome Formation Layer Architecture

## Clinical Problem Statement

**Current (Wrong):**
```
Ground glass detected
  ↓
Launch UIP vs HP vs NSIP differential discrimination
  ↓
Ask: air_trapping? centrilobular_nodules? basal_predominance?
```

**Clinical Reality:**
A radiologist seeing ground glass does NOT immediately think "is this UIP or HP?"

Instead asks:
1. What is this ground glass ASSOCIATED with?
2. What pattern does it form?
3. What SYNDROME is this?
4. THEN: given this syndrome, what diagnosis?

---

## Proposed Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ TIER 0: Semantic Detection (EXISTS)                         │
│ Input: findings (honeycombing, ground_glass, etc.)          │
│ Output: Primary pattern + location context                  │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ TIER 1: SYNDROME FORMATION LAYER (NEW - REQUIRED)           │
│                                                              │
│ Input: Primary pattern (ground_glass, reticulation, etc.)   │
│ Process: Ask mandatory contextual questions                 │
│ Output: Syndrome classification + characteristic features   │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ TIER 2: Evidence Scoring Engine (EXISTS)                    │
│ Input: Syndrome classification + characteristics            │
│ Output: Differential diagnosis with evidence weights        │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│ TIER 3: Differential Diagnosis Engine (EXISTS)              │
│ Input: Evidence scores                                      │
│ Output: Ranked diagnosis list with reasoning                │
└─────────────────────────────────────────────────────────────┘
```

---

## TIER 1: Syndrome Formation Layer Design

### 3.1 Pattern-Specific Syndrome Pathways

Each detected pattern has a SYNDROME FORMATION PATHWAY.

#### Example: Ground Glass Opacity

**TIER 1 Mandatory Questions (in order):**

```
1. CONSOLIDATION CHECK
   Q: "Is there associated consolidation?"
   → Presence suggests lobar pneumonia, OP, aspiration
   
2. RETICULATION CHECK
   Q: "Is reticulation visible?"
   → Presence suggests fibrotic component
   
3. FIBROSIS SIGNS CHECK
   Q: "Are there traction bronchiectasis or honeycombing?"
   → Presence confirms fibrotic disease
   
4. CENTRILOBULAR NODULES CHECK
   Q: "Are centrilobular nodules present?"
   → Presence suggests bronchiolocentric disease (HP, bronchiolitis)
```

**Mandatory Context (from location layer):**
- Laterality (unilateral vs bilateral)
- Distribution (upper vs lower, central vs subpleural)
- Extent (focal vs diffuse, patchy vs uniform)
- Symmetry (symmetric vs asymmetric)

---

### 3.2 Syndrome Classification Tree

After TIER 1 questions answered, classify into syndrome:

```
Ground Glass Opacity Classification:

├─ ISOLATED GGO (no other features)
│  └─ Symptoms: Acute/subacute inflammation
│     Differential: Viral pneumonia, acute hypersensitivity, AIP
│
├─ GGO + CONSOLIDATION (lobar/segmental pattern)
│  └─ Syndrome: ORGANIZING PNEUMONIA PATTERN
│     Differential: COP, PCP, infection, aspiration
│
├─ GGO + RETICULATION + FIBROSIS (subpleural/basal)
│  └─ Syndrome: FIBROTIC ILD PATTERN
│     Differential: UIP, NSIP, fibrotic HP
│
├─ GGO + CENTRILOBULAR NODULES (upper-mid)
│  └─ Syndrome: BRONCHIOLOCENTRIC PATTERN
│     Differential: Fibrotic HP, respiratory bronchiolitis, DIP
│
├─ GGO + CONSOLIDATION + FIBROSIS
│  └─ Syndrome: MIXED INFLAMMATORY-FIBROTIC PATTERN
│     Differential: OP with fibrotic components, NSIP with consolidation
│
└─ UNILATERAL GGO (focal)
   └─ Syndrome: LOCALIZED INFLAMMATORY PROCESS
      Differential: Pneumonia, atypical infection, localized aspiration
```

---

### 3.3 Syndrome-to-Evidence-Weights Mapping

**Key insight:** Different syndromes activate DIFFERENT evidence maps.

```
Isolated GGO
  → Use acute inflammation evidence weights
  → Diagnoses: viral, acute hypersensitivity, AIP

GGO + Consolidation
  → Use organizing pneumonia evidence weights
  → Diagnoses: COP, PCP

GGO + Reticulation + Fibrosis
  → Use fibrotic ILD evidence weights (UIP/NSIP/HP)
  → Diagnoses: probable_uip, fibrotic_nsip, fibrotic_hp

GGO + Centrilobular Nodules
  → Use bronchiolocentric evidence weights
  → Diagnoses: fibrotic_hp, respiratory_bronchiolitis, DIP
```

---

## TIER 1 Implementation Framework

### 4.1 SyndromeFormationEngine Interface

```python
class SyndromeFormationEngine:
    """
    Classifies pattern into syndrome before differential diagnosis.
    
    Ensures radiologist-aligned clinical reasoning:
    Pattern → Syndrome Formation → Evidence Scoring → Differential
    """
    
    def get_mandatory_questions(self, primary_pattern: str) -> List[Question]:
        """
        Get TIER 1 mandatory questions for a pattern.
        
        Args:
            primary_pattern: e.g., "ground_glass", "honeycombing", "consolidation"
        
        Returns:
            Ordered list of questions that MUST be answered before
            differential diagnosis can be meaningful
        """
        pass
    
    def classify_syndrome(
        self,
        primary_pattern: str,
        tier1_answers: Dict[str, bool],
        location_context: Dict
    ) -> SyndromeClassification:
        """
        Classify into syndrome based on pattern and contextual features.
        
        Returns:
            SyndromeClassification with:
            - syndrome_name: "isolated_ggo", "organizing_pneumonia_pattern", etc.
            - syndrome_category: "inflammatory", "fibrotic", "mixed", etc.
            - confidence: 0.0-1.0 (how certain are we of this syndrome?)
            - characteristic_features: List of defining features
            - differential_candidates: Pre-filtered list of likely diagnoses
        """
        pass
    
    def get_evidence_weights_for_syndrome(
        self,
        syndrome_name: str
    ) -> Dict[str, Dict[str, float]]:
        """
        Get syndrome-specific evidence weights.
        
        Different syndromes use different diagnostic criteria.
        """
        pass
```

---

### 4.2 Data Structures

```python
@dataclass
class SyndromeQuestion:
    """TIER 1 mandatory question for syndrome formation."""
    
    feature_id: str                    # e.g., "consolidation"
    question_text: str                 # Clinical question
    clinical_importance: str           # "critical" | "important" | "contextual"
    expected_answers: List[str]        # "present" | "absent" | "uncertain"
    interpretation_guide: str          # Why this question matters

@dataclass
class SyndromeClassification:
    """Result of syndrome formation process."""
    
    syndrome_name: str                 # e.g., "organizing_pneumonia_pattern"
    syndrome_category: str             # "inflammatory" | "fibrotic" | "mixed"
    confidence: float                  # 0.0-1.0
    
    # Features that define THIS syndrome
    characteristic_features: List[str]
    
    # Features that argue AGAINST this syndrome
    exclusion_features: List[str]
    
    # Pre-filtered differential (not all diagnoses fit this syndrome)
    differential_candidates: List[str]
    
    # Clinical reasoning explanation
    reasoning: str
    
    # Whether to proceed to differential diagnosis
    ready_for_differential: bool
```

---

## Pattern-Specific Syndrome Pathways

### 5.1 Ground Glass Opacity Pathway

**Primary Pattern:** ground_glass_predominance

**TIER 1 Questions (mandatory order):**

1. **CONSOLIDATION CHECK**
   - Target: consolidation, lobar_consolidation, segmental_consolidation
   - Why: Distinguishes OP (consolidation present) from fibrotic disease
   - Clinical: "Do you see areas of frank consolidation?"
   
2. **RETICULATION CHECK**
   - Target: reticulation, fine_reticulation, coarse_reticulation
   - Why: Presence suggests fibrotic component
   - Clinical: "Is there a reticular pattern?"
   
3. **FIBROSIS SIGNS CHECK**
   - Targets: traction_bronchiectasis, honeycombing, architectural_distortion
   - Why: Confirms chronic fibrotic disease
   - Clinical: "Are there signs of traction or fibrotic distortion?"
   
4. **CENTRILOBULAR NODULES CHECK**
   - Target: centrilobular_nodules
   - Why: Distinguishes HP and bronchiolitis
   - Clinical: "Are the nodules centrilobular or random?"

**Syndrome Classification:**

| Consolidation | Reticulation | Fibrosis | Nodules | Syndrome |
|---|---|---|---|---|
| YES | NO | NO | NO | Organizing Pneumonia |
| NO | NO | NO | NO | Isolated Inflammatory GGO |
| NO | YES | YES | NO | Fibrotic ILD |
| NO | NO | NO | YES | Bronchiolocentric |
| YES | YES | YES | NO | Mixed Inflammatory-Fibrotic |
| UNILATERAL | — | — | — | Localized Process |

---

### 5.2 Honeycombing Pathway

**Primary Pattern:** honeycombing

**TIER 1 Questions:**

1. **DISTRIBUTION CHECK**
   - Basal vs upper lobe
   - Bilateral vs unilateral
   - → Already in location context
   
2. **TRACTION BRONCHIECTASIS CHECK**
   - Target: traction_bronchiectasis
   - Why: Confirms UIP pattern
   
3. **GROUND GLASS ASSESSMENT**
   - Target: ground_glass_predominance
   - Why: Distinguishes UIP (minimal GGO) from NSIP (prominent GGO)
   
4. **FIBROSIS EXTENT**
   - Targets: architectural_distortion, subpleural_distribution
   - Why: Measures severity

**Syndrome Classification:**

All honeycombing → **FIBROTIC ILD PATTERN**  
(No other classification possible)

Subtype based on distribution:
- Basal + bilateral + subpleural → UIP-likely
- Diffuse bilateral → NSIP-likely
- Upper lobe + unilateral → Scar-likely

---

### 5.3 Reticulation Pathway

**Primary Pattern:** reticulation

**TIER 1 Questions:**

1. **GROUND GLASS ASSESSMENT**
   - Is GGO present? Predominant?
   - → Fibrotic NSIP vs UIP
   
2. **HONEYCOMBING CHECK**
   - Target: honeycombing
   - → Confirms fibrotic UIP
   
3. **CONSOLIDATION CHECK**
   - → Suggests OP or acute disease
   
4. **NODULES/CENTRILOBULAR CHECK**
   - → HP or bronchiolitis

**Syndrome Classification:**

- Reticulation + GGO (no honeycombing) → NSIP-pattern
- Reticulation + honeycombing → UIP-pattern
- Reticulation + consolidation → OP-pattern
- Reticulation + centrilobular → HP-pattern

---

## Workflow Integration

### 6.1 Modified Workflow Sequence

**Before (Current - WRONG):**
```
1. Detect pattern (ground_glass)
2. Detect location
3. IMMEDIATELY → Evidence Engine (UIP/HP/NSIP scoring)
4. → Question Engine (discriminators)
```

**After (Corrected):**
```
1. Detect pattern (ground_glass)
2. Detect location
3. → SYNDROME FORMATION LAYER ← (NEW)
   ├─ Ask TIER 1 mandatory questions
   └─ Classify syndrome
4. → Evidence Engine (syndrome-specific weights)
5. → Question Engine (syndrome-relevant discriminators)
```

---

### 6.2 Question Engine Integration Point

**Before selecting next question:**

```python
def select_next_question(...):
    # NEW: Check if syndrome formation is complete
    if not self.syndrome_formation_engine.is_syndrome_complete():
        return self.syndrome_formation_engine.get_next_tier1_question()
    
    # Only AFTER syndrome is classified
    # Proceed with differential diagnosis
    differential = self.evidence_engine.calculate(findings)
    return self.question_engine.select_discriminator(differential)
```

---

### 6.3 Evidence Engine Integration Point

**Syndrome-specific evidence weights:**

```python
# NEW: Select evidence map based on syndrome
syndrome = self.syndrome_formation_engine.get_syndrome()
evidence_map = self.evidence_engine.get_evidence_weights_for_syndrome(
    syndrome.syndrome_name
)

# Then calculate differential with appropriate diagnosis list
differential = self.evidence_engine.calculate(
    findings,
    evidence_weights=evidence_map,
    possible_diagnoses=syndrome.differential_candidates
)
```

---

## Benefits of This Architecture

### Clinical Alignment
✓ Matches radiologist reasoning: "What pattern is this? What syndrome? What disease?"  
✓ No premature differential discrimination  
✓ Syndrome-specific evidence weights (HP evidence ≠ UIP evidence)  

### Question Efficiency
✓ Only ask clinically relevant questions  
✓ Stop asking discriminators that don't apply to the syndrome  
✓ Example: Don't ask about honeycombing if diagnosis is organizing pneumonia  

### Diagnostic Accuracy
✓ Evidence weights calibrated for syndrome, not generic  
✓ Differential pre-filtered to possible diagnoses  
✓ Prevents "best fit" misdiagnosis (e.g., forcing OP into NSIP category)  

### Explainability
✓ System output explains: "This is a FIBROTIC ILD PATTERN, therefore differential is UIP/NSIP/HP"  
✓ Clear clinical reasoning trail  
✓ Syndrome classification can be verified independently  

---

## Implementation Requirements (For Future Phase)

### Phase 6A: Syndrome Formation Layer (BEFORE Phase 6B differential diagnosis)

**Deliverables:**
1. `syndrome_formation_engine.py` — Core engine
2. `syndrome_pathways.py` — Pattern-specific pathways
3. `syndrome_questions.py` — TIER 1 question library
4. Updated `question_engine.py` — Integration point
5. Updated `evidence_engine.py` — Syndrome-aware weights
6. Tests: 40-50 test cases for syndrome classification accuracy

**Constraints:**
- Do NOT implement differential diagnosis changes yet
- Do NOT change existing evidence weights
- Do NOT modify API response structure (yet)
- Pure clinical logic layer, no API changes

---

## Architectural Decisions

### Why TIER 1 Before Differential?

**Principle:** Syndromic classification before etiological diagnosis

**Clinical justification:**
- Two patients with "ground glass" may need completely different workups
- One has organizing pneumonia (infectious/inflammatory)
- Other has fibrotic ILD (degenerative/idiopathic)
- Can't discriminate between UIP and HP until you know if this is fibrotic disease

### Why Pattern-Specific Pathways?

**Principle:** Different patterns have different syndrome possibilities

**Example:**
- Honeycombing → Always fibrotic, syndrome is UIP-type
- Reticulation → Could be fibrotic (UIP/NSIP) or OP
- Ground glass → Could be anything (inflammatory, OP, fibrotic, infection)

### Why Syndrome-Specific Evidence Weights?

**Principle:** Same feature has different diagnostic meaning in different syndromes

**Example:**
- Centrilobular nodules in bronchiolocentric syndrome → HP likely
- Centrilobular nodules in fibrotic syndrome → HP possible but less specific
- Centrilobular nodules in isolated GGO → Bronchiolitis likely

---

## Success Criteria

When implemented, this architecture should:

1. ✓ Match radiologist's clinical reasoning pattern
2. ✓ Ask 4-6 TIER 1 questions before asking differential discriminators
3. ✓ Only ask discriminators relevant to the classified syndrome
4. ✓ Never ask HP-vs-UIP discriminators if syndrome is "organizing pneumonia pattern"
5. ✓ Explain: "Ground glass with consolidation = Organizing Pneumonia Pattern → Diagnoses: COP, PCP, infection"
6. ✓ Reduce total questions by 20-30% (eliminate non-applicable discriminators)

---

## Comparison: Current vs. Proposed

| Aspect | Current | Proposed |
|--------|---------|----------|
| Clinical reasoning | Pattern → Differential | Pattern → Syndrome → Differential |
| Question selection | Generic discriminators | Syndrome-specific |
| Evidence weights | Diagnosis-specific | Syndrome-specific |
| User experience | "What about honeycombing?" | "This is Ground Glass with Consolidation = Organizing Pneumonia Pattern" |
| Diagnostic accuracy | Best-fit (may misclassify) | Syndrome-aware (clinically aligned) |

---

**Status:** Architecture designed. Ready for implementation planning.

**Not implemented yet.** This is clinical reasoning design only.
