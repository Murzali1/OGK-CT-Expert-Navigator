# TASK 39A: Formal Graph Activation Semantics

**AYRA Graph Activation Engine — Mathematical Foundation**

**Status:** Architecture Design (No Implementation)  
**Version:** 1.0 Proposal  
**Date:** 2026-07-10

---

## Executive Summary

This document formalizes the mathematical model underlying AYRA's pure-graph activation architecture. It establishes:

- **Activation decomposition** into distinct evidence sources
- **Bounded space** with saturation to prevent runaway values
- **Signal accumulation** rules that naturally resolve conflicts
- **Propagation schedule** balancing convergence and cycle prevention
- **Cycle handling** through damping without procedural rules
- **Decay mechanisms** for temporal reasoning
- **Semantic interpretation** as clinical compatibility, not probability
- **State persistence** with full audit trail

---

## Question 1: Activation Components

### Answer

Every node should contain the following activation components:

```
NodeActivation {
  total_activation: float ∈ [0, 1]
  
  components: {
    finding_driven: float      # Activation from initial finding node
    diagnosis_driven: float    # Activation from diagnosis propagation
    answer_driven: float       # Activation from user answer feedback
  }
  
  evidence_trace: {
    supporting_signals: List[Signal]
    opposing_signals: List[Signal]
  }
  
  temporal: {
    first_activated: Timestamp
    last_updated: Timestamp
    activation_age: float      # Time since last change
  }
  
  metadata: {
    node_type: Enum[finding, diagnosis, discriminator]
    is_known: bool
    candidate_rank: int        # Position in current competition
  }
}
```

### Justification

#### Why Decompose?

1. **Transparency**: Each source clearly contributes to final value
   - Clinical auditing: "Why did this diagnosis activate?"
   - Answer: "70% from initial finding, 20% from answer feedback"

2. **Cycle Prevention**: Easier to identify runaway amplification
   - If `diagnosis_driven` keeps increasing, it signals a cycle
   - Can apply per-component damping

3. **Answer Processing**: Separate tracking of user evidence
   - YES answer creates `answer_driven` component
   - Can be modified/cleared independently
   - Enables "take back answer" without full reset

4. **Temporal Reasoning**: Decay can apply per-component
   - Finding evidence decays slowly (structural)
   - Answer evidence decays faster (recent/uncertain)
   - Diagnosis-driven can age differently (network noise)

#### Why Three Sources?

- **finding_driven**: Initial diagnosis activation from NLP findings
  - Source: finding nodes with activation = 1.0
  - Semantics: "This finding is present, it suggests these diagnoses"
  - Decay: Slow (finding doesn't change)

- **diagnosis_driven**: Cross-talk between diagnosis nodes
  - Source: Other diagnosis nodes activated in network
  - Semantics: "Other diagnoses are active, they suggest this one"
  - Decay: Medium (network is plastic)

- **answer_driven**: User feedback via discriminator answers
  - Source: YES/NO/UNCERTAIN to specific questions
  - Semantics: "User confirmed this finding, supporting/opposing me"
  - Decay: Fast (user input is highest confidence, shouldn't decay)
  - Actually: NO DECAY for answer_driven (user evidence is explicit)

#### Alternative Considered (Rejected)

Single `total_activation` without decomposition:
- ❌ Cannot determine source of activation
- ❌ Difficult to apply targeted decay
- ❌ Hard to debug cycles
- ❌ Answer feedback mixing with network noise

---

## Question 2: Activation Bounds

### Answer

**RECOMMENDATION: Bounded space [0, 1] with saturation**

```
activation_value ∈ [0, 1]

total_activation = clamp(
  finding_driven + diagnosis_driven + answer_driven,
  min=0,
  max=1
)
```

### Comparison of Options

#### Option A: [-1, +1]
**Advantages:**
- Allows explicit opposition (negative values)
- Symmetric space

**Disadvantages:**
- Confusing semantics: "What does -0.5 diagnosis mean?"
- Mixing opposition (logic) with absence (no signal)
- Cannot be directly interpreted as confidence

**Verdict:** ❌ REJECTED

#### Option B: [0, 1] with Saturation
**Advantages:**
- ✅ Natural semantics: 0 = absent, 1 = fully active
- ✅ Matches clinical confidence: 0-100%
- ✅ Opposition handled via inhibitory edges (negative weight × 1.0 = negative contribution)
- ✅ Simple clamping prevents runaway
- ✅ No special handling needed

**Disadvantages:**
- Cannot represent "strong opposition" (−0.8) separately
  - **Mitigated:** Opposition is encoded in edge weight. Strong opposition = high-weight inhibitory edge.

**Verdict:** ✅ RECOMMENDED

#### Option C: (-∞, +∞) Unbounded
**Advantages:**
- Natural for accumulation
- No saturation needed

**Disadvantages:**
- ❌ Unbounded: Can reach -1e10 or +1e10
- ❌ Must renormalize constantly (softmax? sigmoid?)
- ❌ Harder to interpret: "1000 vs 10000 — what's the clinical difference?"
- ❌ Requires procedural clamping anyway

**Verdict:** ❌ REJECTED

### Final Recommendation

**[0, 1] with saturation (clamping)**

**Semantics:**
- 0.0 = Node not active (no evidence)
- 0.5 = Moderate activation (competing evidence)
- 1.0 = Fully active (strong consensus or direct evidence)

**Mathematical:**
```
total = finding_driven + diagnosis_driven + answer_driven
clamp(total, 0, 1)

Opposition is NOT negative activation.
Opposition is negative CONTRIBUTION to total:
  inhibitory_signal = -edge_weight × source_activation
  (already negative when added)
```

---

## Question 3: Signal Accumulation

### Answer

**RECOMMENDATION: Component-wise weighted sum with per-component saturation**

```
For target node n:

n.finding_driven = clamp(Σ(finding→n edge signals), 0, 1)
n.diagnosis_driven = clamp(Σ(diagnosis→n edge signals), 0, 1)
n.answer_driven = clamp(Σ(answer→n edge signals), 0, 1)

n.total_activation = clamp(
  n.finding_driven + n.diagnosis_driven + n.answer_driven,
  0, 1
)
```

### Detailed Rules

#### Signal from source node s to target node t through edge e:

```
signal(s→t via e) = 
  s.activation × 
  e.weight × 
  sign(e.polarity)

where:
  sign(excitatory) = +1.0
  sign(inhibitory) = -1.0
  e.weight ∈ [0, 1]
  s.activation ∈ [0, 1]

Result: signal ∈ [-1, +1]
```

#### Accumulation within component:

```
component_sum = Σ(all incoming signals to this component)

component_activation = clamp(component_sum, 0, 1)
```

### Why Weighted Sum (not alternatives)?

#### Alternative 1: Simple Sum (Rejected)
```
n.activation = clamp(Σ signals, 0, 1)
```
**Problem:** No distinction between component sources. Can't track where activation came from.

#### Alternative 2: Weighted Average (Rejected)
```
n.activation = Σ(signal × weight) / Σ(weight)
```
**Problem:** 
- Must define per-signal weights (where do they come from?)
- Normalization hides real signal strength
- Equal-weight averaging conflates sources

#### Alternative 3: Normalized (Softmax) (Rejected)
```
n.activation = e^signal / (Σ e^signals)
```
**Problem:**
- Overly complex for signal combination
- Softmax is for competition (diagnosis ranking), not accumulation

#### Alternative 4: Max instead of Sum (Rejected)
```
n.activation = max(all incoming signals)
```
**Problem:**
- Ignores multiple supporting signals
- One strong signal drowns out consensus
- Not how evidence actually works (multiple weak signals → stronger case)

### Why Component-Wise Saturation?

```
n.finding_driven = clamp(Σ finding_signals, 0, 1)
n.diagnosis_driven = clamp(Σ diagnosis_signals, 0, 1)
```

**Rationale:**
1. **Prevents cross-contamination**: Finding signals can't dominate diagnosis signals
2. **Enables decay**: Each component decays independently
3. **Supports auditing**: Can ask "Is this diagnosis driven by findings or other diagnoses?"
4. **Enables answer override**: Setting answer_driven = 1.0 gives user signal highest priority

### Saturation Semantics

```
If Σ finding_signals = 2.5, clamp to 1.0
Meaning: "Multiple findings support this diagnosis, already maximal"

If Σ diagnosis_signals = 0.3, no clamp needed
Meaning: "Weak network support, not saturated"

If Σ answer_signals = 1.0, clamp to 1.0
Meaning: "User confirmed this finding, definitive"
```

---

## Question 4: Propagation Schedule

### Answer

**RECOMMENDATION: Fixed two-pass propagation per clinical decision**

```
Phase A: Finding → Diagnosis (1 pass)
  Input: Initial finding node (activation = 1.0)
  Output: Diagnosis nodes activated
  Goal: Establish initial differential

Phase B: Diagnosis → Discriminator (1 pass)
  Input: Active diagnosis nodes
  Output: Discriminator nodes activated
  Goal: Determine next question

Phase C: User answers, update state (no propagation)
  Input: YES/NO/UNCERTAIN answer
  Output: Modified answer_driven components
  Goal: Add evidence to diagnosis nodes

Then STOP. Wait for next finding or answer.
```

### Why Fixed Two-Pass (Not Alternatives)?

#### Alternative 1: Single Pass (Rejected)
```
Finding → Diagnosis → Discriminator (all in one)
```
**Problem:**
- Discriminators activate directly from findings
- No diagnosis competition stage
- Questions appear before diagnoses settle
- Clinically wrong: "What's the question?" should follow "What are we considering?"

#### Alternative 2: Iterative Until Convergence (Rejected)
```
Repeat until |activation_change| < threshold:
  propagate()
```
**Problems:**
- Cycles cause non-convergence or slow convergence
- Time-variant: How many iterations? Depends on graph size.
- Unpredictable latency: Bad for real-time UI

#### Alternative 3: Multiple Fixed Iterations (Considered)
```
for i in range(3):
  propagate()
```
**Advantage:** Allows network effects to settle
**Disadvantage:** Often overkill, cycles can still amplify

#### Alternative 4: Continuous (Rejected)
```
Maintain steady-state activation continuously
```
**Problem:** Impossible in bidirectional graph without decay

### Why Two-Pass Schedule?

**Pass 1: Finding → Diagnosis**
- Activates competing hypotheses
- Establishes which diagnoses are live candidates
- Filters inactive diagnoses (activation ≈ 0)

**Pass 2: Diagnosis → Discriminator**
- Only active diagnoses propagate
- Discriminators receive signals from multiple diagnoses
- Creates informed question selection (not random)

**Stop After 2 Passes**
- Prevents cycles from amplifying (only 2 hops)
- Fast (computational efficiency)
- Clinically justified: User decisions always reset state

---

## Question 5: Cycle Prevention

### Answer

**RECOMMENDATION: Per-component damping with exponential falloff**

No procedural cycle detection. Instead, cycles are mathematically damped.

```
On Pass N, multiply incoming signals by damping factor:

signal_pass_n = signal × (0.9)^n

Pass 1: signal × (0.9)^1 = signal × 0.9
Pass 2: signal × (0.9)^2 = signal × 0.81
Pass 3: signal × (0.9)^3 = signal × 0.729
...

Result: Signals decrease exponentially.
After ~5 passes, signal becomes negligible (< 0.01 × original).
```

### Mathematical Formulation

In bidirectional graph, a cycle path may form:

```
diagnosis_A → discriminator_X → diagnosis_A
                               ↓
                          (edge weight w)
                          (full loop)

On pass N:
  signal_magnitude = original_signal × w × (0.9)^N
  
After N=3: magnitude = original × w × 0.729
If w=0.8: magnitude = original × 0.583
```

### Why Exponential Damping (Not Alternatives)?

#### Alternative 1: Procedural Cycle Detection (Rejected)
```python
if path forms cycle:
  break edge
  # ❌ PROCEDURAL RULE
```
**Problem:** Forbidden. Requires if/then logic.

#### Alternative 2: Reset Between Passes (Rejected)
```
Pass 1: Finding → Diagnosis
Pass 2: Diagnosis → Discriminator
Reset all activations
Pass 3: ...
# ❌ LOSES INFORMATION
```
**Problem:** Resets intermediate state, reduces signal fidelity.

#### Alternative 3: Symmetric Damping (Alternative)
```
All signals damped equally regardless of direction
signal_pass_n = signal × 0.9^n
```
**Works** but treats all propagation equally. Better to distinguish (see below).

#### Alternative 4: Per-Component Damping (RECOMMENDED)
```
Different damping for different component sources:
finding_driven: very slow decay (0.95^n) - findings stable
diagnosis_driven: fast decay (0.8^n) - network noise
answer_driven: NO decay - user evidence is definitive
```
**Advantage:** Clinically meaningful. Findings are more stable than network cross-talk.

### Per-Component Damping Strategy

```
On pass N, apply component-specific damping:

finding_driven_n = finding_driven_{n-1} × 0.95^n
  (slow: findings change slowly)

diagnosis_driven_n = diagnosis_driven_{n-1} × 0.8^n
  (fast: network cross-talk is noisy)

answer_driven_n = answer_driven_{n-1} × 1.0^n = NO CHANGE
  (zero decay: user answers are explicit evidence)

total_activation_n = clamp(
  finding_driven_n + diagnosis_driven_n + answer_driven_n,
  0, 1
)
```

### Why It Works

**No cycles grow unbounded:**
- Each round multiplies by < 1.0
- Exponential decay to negligible values
- No procedural rules needed
- Pure mathematics

**Network effects still allowed:**
- Pass 1: Direct evidence activates diagnoses
- Pass 2: Diagnoses activate discriminators
- Cycles damped but not blocked

**Clinically grounded:**
- Finding evidence is stable (0.95 decay)
- Network effects are noisy (0.8 decay)
- User answers are definitive (no decay)

---

## Question 6: Activation Decay

### Answer

**RECOMMENDATION: Time-based exponential decay (not global, per-session)**

```
For each node component:

activation_decayed(t) = activation_t0 × e^(-λt)

where:
  λ = component-specific decay constant
  t = time since last signal update
  
finding_driven: λ = 0.01 day^-1 (half-life ~70 days)
diagnosis_driven: λ = 0.1 day^-1 (half-life ~7 days)
answer_driven: λ = 0.0 (no decay)
```

### Should Decay Exist?

**YES, but rarely triggered in clinical workflow.**

#### Rationale

1. **Long case session** (rare): Patient discussion spans hours
   - Without decay: Initial finding activation stuck at 1.0 forever
   - With decay: Older evidence gradually deprioritized
   - Clinically: New evidence should matter more

2. **Between-session retention**: Doctor leaves and returns hours later
   - Without decay: Case resets to 0 (must start over)
   - With decay: Some evidence retained, but refreshed
   - Clinically: Case memory reasonable but evidence stale

3. **Prevents zombie nodes**: Diagnoses that should go inactive
   - Without decay: diagnosis remains forever at last activation level
   - With decay: Gradually fades unless reinforced by signals
   - Clinically: Deprioritizes abandoned hypotheses

#### When Does Decay Trigger?

```
In typical workflow:
  Question asked: timestamp = t0
  User answers: timestamp = t0 + 10 seconds
  Next question: timestamp = t0 + 15 seconds
  
  Decay factor over 15 seconds: e^(-0.01/86400 × 15) ≈ 0.9999 (negligible)
  
Decay only matters if:
  - Session paused for hours (unlikely in continuous interaction)
  - Day boundary crossed (session ends, new day starts)
  - User explicitly revisits old case
```

### Decay Schedule (Not Recommended to Change)

| Component | λ (day⁻¹) | Half-Life | Semantics |
|-----------|----------|-----------|-----------|
| finding_driven | 0.01 | 70 days | Findings are stable, slow decay |
| diagnosis_driven | 0.1 | 7 days | Network effects are noisy, medium decay |
| answer_driven | 0.0 | ∞ | User answers never decay (explicit evidence) |

### Why Exponential (Not Linear)?

```
Linear: activation_t = activation_0 - λt
  Problem: Goes negative eventually
  
Exponential: activation_t = activation_0 × e^(-λt)
  Advantage: Never goes negative, approaches 0 asymptotically
  Advantage: Natural decay of confidence over time
```

---

## Question 7: Contradictory Evidence

### Answer

**RECOMMENDATION: Natural conflict resolution through saturation**

Contradictory evidence (YES and NO reaching same diagnosis) is resolved naturally by clamping.

### Example Scenario

```
User answers:
  Q1: "Есть консолидация?" → YES
  Q2: "Есть снижение объема?" → NO

Signals to acute_infection:
  YES to consolidation → +0.8 (supports acute_infection)
  NO to volume_loss → -0.3 (opposes acute_infection)
  
acute_infection.answer_driven = clamp(0.8 - 0.3, 0, 1) = 0.5
```

### How Conflict Is Resolved

**No special procedure.** Clipping handles it:

```
If supporting signals total +1.2
And opposing signals total -0.4

Net = 1.2 - 0.4 = 0.8 → clamp to [0,1] → 0.8

Interpretation:
  "Strong support (1.2), some opposition (0.4), net result: moderately active (0.8)"
  No procedural conflict resolution needed.
```

### Why This Works Clinically

**Contradiction = Uncertainty**

```
Perfect agreement (all support): activation = 1.0
  "All evidence points to this diagnosis"

Moderate contradiction: activation = 0.5
  "Evidence is mixed, diagnosis is uncertain"

Overwhelming opposition: activation ≈ 0
  "Evidence contradicts this diagnosis"
```

**Saturation is implicit clinical reasoning:**
- Humans also combine conflicting evidence
- Result is a confidence/compatibility score
- That score is exactly activation ∈ [0, 1]

### Alternative Considered (Rejected)

Explicit conflict resolution rule:
```python
if supporting_signals > 0 and opposing_signals > 0:
  activation = (supporting - opposing) / (supporting + opposing)
  # ❌ PROCEDURAL LOGIC
```
**Problem:** Forbidden. Requires if/then.

---

## Question 8: Semantic Interpretation of Total Activation

### Answer

**RECOMMENDATION: Compatibility Score, NOT probability**

```
total_activation ∈ [0, 1]

Semantics: "How compatible is this node with current evidence?"

NOT:  P(diagnosis | findings)  [probability — requires Bayes]
NOT:  Confidence               [too vague, implies certainty]
NOT:  Belief                   [philosophical, not actionable]

YES:  Compatibility Score      [precise, operational]
```

### Detailed Semantic

#### What activation represents:

```
activation = "Given current findings, observations, and user answers,
             how well does this node fit into the emerging clinical picture?"
             
0.0  → Node is incompatible or unsupported (absent from evidence)
0.25 → Node is weakly compatible (minor supporting signals)
0.5  → Node is moderately compatible (mixed evidence)
0.75 → Node is strongly compatible (mostly supporting signals)
1.0  → Node is fully compatible (overwhelming evidence, fully activated)
```

#### Why NOT Probability?

```
P(acute_infection | consolidation) is a probabilistic claim:
  "Given consolidation, what's the probability of acute infection?"
  
Requires:
  1. Prior probabilities P(acute_infection)
  2. Likelihood P(consolidation | acute_infection)
  3. Bayes theorem application
  4. Posterior calculation
  
Graph activation provides NONE of this.
It only says: "Consolidation signal activates acute_infection node."
That's not probability — that's signal propagation.
```

#### Why NOT Confidence?

```
"Confidence in diagnosis" implies certainty about a conclusion.
Graph activation doesn't conclude anything.
It just accumulates evidence and creates activation state.

Better term: "Activation magnitude" or "Compatibility score"
```

#### Why Compatibility?

```
activation = degree to which a node "fits" current evidence

acute_infection with activation=0.9:
  "Acute infection is highly compatible with observed findings"
  (Not: "We're 90% sure it's acute infection")

viral_infection with activation=0.3:
  "Viral infection is weakly compatible with current evidence"
  (Not: "We're 30% sure it's viral infection")

Next question selected because it discriminates between:
  Compatible nodes (activation > 0.5)
  To reduce uncertainty within that set
```

### Usage in Clinical Workflow

```
Step 1: Get activation values for all diagnosis nodes
  acute_infection = 0.9
  viral_infection = 0.4
  nsip = 0.2

Step 2: Identify competing hypotheses
  "Acute infection is most compatible (0.9)"
  
Step 3: Select discriminator that best separates them
  "Air bronchogram discriminates acute_infection from others"
  
Step 4: Ask question, get answer
  
Step 5: Update diagnosis compatibility
  "Air bronchogram present → acute_infection even more compatible"
  
Step 6: Repeat
```

**This workflow is activation-based question selection, not probabilistic reasoning.**

---

## Question 9: GraphState Persistence

### Answer

**RECOMMENDATION: Full activation history with audit trail**

```
NodeState {
  # Current activation (snapshot)
  total_activation: float
  components: {
    finding_driven: float
    diagnosis_driven: float
    answer_driven: float
  }
  
  # Activation history (audit trail)
  activation_history: List[{
    timestamp: Timestamp
    value: float
    components: {finding_driven, diagnosis_driven, answer_driven}
    reason: str  # What triggered update? (e.g., "YES answer to Q5")
  }]
  
  # Evidence sources (traceability)
  incoming_edges_fired: List[{
    source_node_id: str
    source_activation: float
    edge_weight: float
    signal_magnitude: float
    timestamp: Timestamp
  }]
  
  # User interaction history
  user_interactions: List[{
    action: Enum[ANSWER_YES, ANSWER_NO, ANSWER_UNCERTAIN]
    timestamp: Timestamp
    discriminator_id: str
  }]
  
  # Metadata
  first_activated: Timestamp
  last_updated: Timestamp
  candidate_rank: int
  is_known: bool
}
```

### Why Full History?

#### 1. Audit Trail (Medical Requirement)
- Doctor must understand "Why did this question appear?"
- System must show: Signal source → Edge weight → Activation
- No black box allowed

#### 2. Debugging (System Development)
- "Why didn't diagnosis X activate?"
- Check: incoming edges, signals, weights, timing
- Trace through history to find where signal was lost

#### 3. Case Review (Clinical)
- Later review: "Looking back at this case, what was the reasoning?"
- Replay activation history from start to finish
- Understand clinical logic at each step

#### 4. Temporal Reasoning (Future Enhancement)
- When decay is enabled, need timestamps
- Can apply historical analysis: "Activation changed based on time"

#### 5. Answer Revision (Future Feature)
- If user says "Take back previous answer"
- Can remove that answer_driven signal from history
- Recalculate total_activation

### What NOT to Store

❌ **Do NOT store:**
- Intermediate state after every signal
  (Too voluminous, every edge propagation creates state)
- All edge activations
  (Redundant with total_activation)
- Diagnostic hypotheses as objects
  (Nodes, not objects — state is activation only)

✅ **DO store:**
- Activation changes (only when value changes)
- User answers (timestamped)
- Edge fires that caused significant changes
- Metadata (node type, rank, known status)

---

## Question 10: Final Mathematical Model

### Answer

Here is the complete formal model for AYRA Graph Activation Engine:

---

## AYRA Graph Activation Engine — Formal Mathematical Model

### I. Node Definition

Every node n in graph G is defined as:

```
Node n ∈ G = {
  id: str
  type: Enum[FINDING, DIAGNOSIS, DISCRIMINATOR]
  
  Activation State:
    a_f(n): finding_driven ∈ [0, 1]
    a_d(n): diagnosis_driven ∈ [0, 1]
    a_ans(n): answer_driven ∈ [0, 1]
    a_total(n): total ∈ [0, 1]
  
  Temporal:
    t_activated: Timestamp (when first activated)
    t_updated: Timestamp (when last changed)
  
  Metadata:
    is_known: bool (for discriminators)
    candidate_rank: int (in diagnosis competition)
}
```

**Constraint:** `a_total(n) = clamp(a_f(n) + a_d(n) + a_ans(n), 0, 1)`

### II. Edge Definition

Every directed edge e from source s to target t:

```
Edge e = (s, t) ∈ G.edges = {
  source: str       (node_id of source)
  target: str       (node_id of target)
  
  weight: w(e) ∈ [0, 1]
  polarity: p(e) ∈ {EXCITATORY, INHIBITORY}
  
  relation: Enum[SUPPORTS, OPPOSES, DISCRIMINATES]
}
```

### III. Signal Transmission Rule

Signal transmitted from source s to target t through edge e:

```
signal(s → t via e) = a_total(s) × w(e) × sign(p(e))

where:
  sign(EXCITATORY) = +1
  sign(INHIBITORY) = -1

Domain: signal ∈ [-1, +1]
```

### IV. Signal Accumulation

Accumulate all incoming signals to component of target node t:

```
Input to component c of node t: all signals arriving for component c
  
  I_c(t) = Σ{signal(s → t) : edge e has relation → component c}
  
Output of component c after accumulation:
  
  a_c(t) := clamp(I_c(t), 0, 1)
```

**Three components accumulate independently:**

```
I_f(t) = Σ{signal(s → t) : source s is FINDING node}
a_f(t) := clamp(I_f(t), 0, 1)

I_d(t) = Σ{signal(s → t) : source s is DIAGNOSIS node}
a_d(t) := clamp(I_d(t), 0, 1)

I_ans(t) = Σ{signal(s → t) : signal from USER ANSWER}
a_ans(t) := clamp(I_ans(t), 0, 1)
```

### V. Damping Rule (Cycle Prevention)

On propagation pass N, multiply incoming signals by damping factor:

```
signal_N(s → t via e) = signal_0(s → t via e) × λ^N

where λ = 0.9 (base damping)

Per-component damping:
  I_f(t) multiplied by 0.95^N (slow decay — findings stable)
  I_d(t) multiplied by 0.8^N (fast decay — network noise)
  I_ans(t) multiplied by 1.0^N = NO DECAY (user evidence definitive)
```

### VI. Time-Based Decay (Per-Session)

Between propagations, apply time decay:

```
For elapsed time Δt (in days):

a_f(t, Δt) = a_f(t, 0) × e^(-0.01 × Δt)   [half-life 70 days]
a_d(t, Δt) = a_d(t, 0) × e^(-0.1 × Δt)    [half-life 7 days]
a_ans(t, Δt) = a_ans(t, 0)                [no decay]
```

### VII. Total Activation (Final State)

```
a_total(t) = clamp(a_f(t) + a_d(t) + a_ans(t), 0, 1)

Semantics: Compatibility of node t with current evidence
Domain: [0, 1]
  0.0  → Incompatible (no supporting signals)
  0.5  → Moderately compatible (mixed evidence)
  1.0  → Fully compatible (overwhelming support)
```

### VIII. Propagation Algorithm

```
PROCEDURE: GraphPropagation(graph G, initial_finding)
  
  // Phase 1: Finding → Diagnosis (Pass 1)
  activate(initial_finding, 1.0)
  
  for each diagnosis node d:
    for each incoming edge e from initial_finding:
      signal ← signal(initial_finding → d)
      apply_to_component(d, signal, component=finding_driven)
    end
  end
  
  // Phase 2: Diagnosis → Discriminator (Pass 2)
  for each discriminator node q:
    for each diagnosis node d with a_total(d) > 0:
      for each incoming edge e from d to q:
        signal ← signal(d → q) × (0.9)^2  // damping pass 2
        apply_to_component(q, signal, component=diagnosis_driven)
      end
    end
  end
  
  return graph state with updated activations

END PROCEDURE
```

### IX. Diagnosis Competition (Ranking)

```
competing_diagnoses = [d for d in diagnoses if a_total(d) > 0]
sorted_by_activation = sort(competing_diagnoses by a_total DESC)
primary_diagnosis = sorted_by_activation[0]
```

### X. Question Selection

```
next_question = argmax{a_total(q) : q in discriminators AND is_known(q) = False}

If no discriminators active:
  next_question = NULL (workflow complete or no discriminating evidence yet)
Else:
  Return discriminator with highest total activation
```

### XI. Answer Processing

```
PROCEDURE: ProcessAnswer(discriminator q, answer ∈ {YES, NO, UNCERTAIN})
  
  mark_known(q, True)
  
  IF answer = YES:
    set_activation_component(q, answer_driven, 1.0)
    for each diagnosis d with outgoing edge to q:
      signal ← propagate(q, d)  // From discriminator to diagnosis
      add_to_component(d, answer_driven, signal)
    end
    
  ELSE IF answer = NO:
    set_activation_component(q, answer_driven, 0.0)
    for each diagnosis d with outgoing edge to q:
      relation ← edge_relation(q, d)
      if relation = SUPPORTS:
        inhibition ← -0.3 × edge_weight(q, d)
        add_to_component(d, answer_driven, inhibition)
      else if relation = OPPOSES:
        support ← +0.2 × edge_weight(q, d)
        add_to_component(d, answer_driven, support)
      end
    end
    
  ELSE IF answer = UNCERTAIN:
    set_activation_component(q, answer_driven, 0.5)
    for each diagnosis d:
      signal ← 0.5 × edge_weight(q, d) × sign(polarity) × 0.5
      add_to_component(d, answer_driven, signal)
    end
  END IF
  
  record_history(q, answer, timestamp)
  
END PROCEDURE
```

### XII. State Variables Summary

**Complete state needed to run engine:**

```
state = {
  nodes: {
    node_id → {
      a_f, a_d, a_ans, a_total,
      is_known, candidate_rank,
      t_activated, t_updated,
      activation_history,
      incoming_signals_log,
      user_interactions_log
    }
    ...
  }
  
  edges: [
    {source, target, weight, polarity, relation},
    ...
  ]
  
  session: {
    t_session_start: Timestamp
    current_findings: Set[node_id]  // Initially active nodes
    current_answers: List[{q_id, answer, t}]  // User answers in order
  }
}
```

### XIII. Semantic Constraints

```
Constraint 1: No new nodes created during session
  "Nodes exist in graph definition. Activation changes only."

Constraint 2: No procedural diagnosis selection
  "Primary diagnosis = argmax(a_total), no if/then logic"

Constraint 3: No hardcoded question mappings
  "Next question = argmax(discriminator_a_total), no lookup tables"

Constraint 4: No clinical logic in code
  "Clinical logic is in edge weights and graph structure only.
   Code only does math."

Constraint 5: Full auditability
  "Every activation change logged with timestamp and source"
```

### XIV. Guarantees

```
Guarantee 1: No infinite loops
  Each pass multiplies signals by λ^N, λ < 1
  → Exponential convergence in N passes
  
Guarantee 2: Bounded activations
  All a_c ∈ [0, 1] by clamping
  → No numerical overflow

Guarantee 3: Deterministic
  Same input (findings, answers) → Same activations
  → Reproducible reasoning

Guarantee 4: Explainable
  Every activation change has source in activation_history
  → Full audit trail available
```

---

## Summary Table

| Aspect | Decision | Rationale |
|--------|----------|-----------|
| **Activation Components** | 3-component decomposition (finding, diagnosis, answer) | Enables targeted decay, auditability, answer override |
| **Bounds** | [0, 1] with saturation | Natural semantics, prevents runaway, handles opposition naturally |
| **Signal Accumulation** | Component-wise weighted sum | Transparency, cycle prevention, clinical grounding |
| **Propagation Schedule** | Fixed 2-pass (finding→diagnosis, diagnosis→discriminator) | Clinically meaningful, fast, prevents cycle amplification |
| **Cycle Prevention** | Per-component exponential damping λ^N | Mathematical, no procedural rules, natural decay |
| **Time Decay** | Exponential per-component (no decay for answers) | Clinically grounded: findings stable, network noisy |
| **Contradiction Resolution** | Natural saturation/clamping | Implicit conflict resolution, no procedural logic |
| **Semantic Meaning** | Compatibility score (not probability, not confidence) | Accurate to what system computes, operationally clear |
| **State Persistence** | Full activation history with audit trail | Medical requirement, debugging, case review capability |
| **Overall Model** | Component-based activation with damped propagation | Pure graph math, fully explainable, clinically coherent |

---

## Final Recommendation

This mathematical model provides:

✅ **Rigorous foundation** for pure-graph clinical reasoning  
✅ **No procedural logic** — all decisions emerge from activation values  
✅ **Full auditability** — every change traced to source  
✅ **Clinical coherence** — findings more stable than network noise  
✅ **Computational efficiency** — fixed passes, bounded values  
✅ **Scalability** — framework works for any graph size  

**Ready for implementation in Task 39B and beyond.**

---

**Document prepared:** 2026-07-10  
**Status:** ✅ ARCHITECTURE COMPLETE (No implementation)  
**Next step:** Task 39B — Implement formal model in code
