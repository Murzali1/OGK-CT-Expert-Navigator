# Guided Workflow UI — From Batch Analyzer to Interactive Guide

**Date:** 2026-06-21  
**Status:** Complete  
**Backend Changes:** None  
**Core Engine Changes:** None  

---

## Summary

Transformed the Clinical Test UI from a **batch-based finding collector** to an **interactive guided diagnostic workflow**. The new UI leads doctors through a chain of questions, automatically progressing based on their answers, without requiring manual finding selection.

---

## Before vs After

### BEFORE: Batch Analyzer
```
┌──────────────────────────────────────────────────┐
│ LEFT PANEL (35%): Manual Selection               │
│ - Interstitial group (5 buttons)                 │
│ - Infection group (5 buttons)                    │
│ - Pleura group (4 buttons)                       │
│ - Lymph Nodes (2 buttons)                        │
│ - Oncology (4 buttons)                           │
│ → Total: 20 finding buttons                      │
│ → Selected list of choices                       │
│ → [ANALYZE] button                               │
├──────────────────────────────────────────────────┤
│ RIGHT PANEL (65%): 4-card grid                   │
│ - Next Question (top-left)                       │
│ - Detected Syndromes (top-right)                 │
│ - Differential (bottom-left)                     │
│ - Report (bottom-right)                          │
└──────────────────────────────────────────────────┘

WORKFLOW:
Doctor → Manually select 2-5 findings → Click ANALYZE → Get results
```

**Problems:**
- Doctor has to know which findings to select upfront
- 20 buttons all visible initially (overwhelming)
- Batch mode (select all, then analyze)
- No guided path

### AFTER: Guided Workflow
```
┌──────────────────────────────────────────────────┐
│ LEFT PANEL (22%): Findings Log + Quick Start     │
│ - Quick start buttons (6 common patterns)        │
│ - Findings log (running log of answers)          │
│   ✓ Reticulation                                 │
│   ◆ Traction_bronchiectasis_moderate             │
│   ? Uncertain_honeycombing                       │
│ - Reset & Debug buttons                          │
├──────────────────────────────────────────────────┤
│ RIGHT PANEL (78%): Large Question + Results      │
│                                                  │
│ ┌────────── LARGE QUESTION CARD ───────────┐     │
│ │ Q: Is сотовое лёгкое present?            │     │
│ │ Reason: Clinically important for UIP     │     │
│ │                                          │     │
│ │ [Нет] [Есть] [Limited] [Typical]        │     │
│ │       [Advanced] [Сомневаюсь]            │     │
│ └──────────────────────────────────────────┘     │
│                                                  │
│ ┌─── COMPACT RESULTS (below question) ────┐     │
│ │ Syndromes: [...]     Differential: [...] │     │
│ └──────────────────────────────────────────┘     │
│                                                  │
│ ┌─── FULL REPORT (when complete) ────────┐     │
│ │ Detailed radiological report            │     │
│ └──────────────────────────────────────────┘     │
└──────────────────────────────────────────────────┘

WORKFLOW:
Doctor → Click "Reticulation" → Auto /analyze → Question 1
       → Click "Умеренные" → Auto /analyze → Question 2
       → Click "Limited" → Auto /analyze → Question 3
       → ... → Results
```

**Improvements:**
- Doctor selects ONE starting pattern
- System automatically asks next question
- Chain of questions progresses naturally
- Large question card is the focus
- Results appear as findings accumulate

---

## UI Changes

### 1. HTML Structure (`frontend/index.html`)

#### Left Panel (Before)
```html
<section class="findings-panel">
  <h2>Available Findings</h2>
  <div class="findings-group">
    <h3>Interstitial</h3>
    <div class="findings-buttons">
      <button class="finding-btn" data-finding="reticulation">Reticulation</button>
      ...
    </div>
  </div>
  <!-- 5 groups × 4-5 buttons each = 20 buttons total -->
  <div class="selected-findings">
    <h3>Selected Findings</h3>
    <div id="selectedList" class="selected-list">...</div>
    <button id="clearBtn" class="clear-btn">Clear All</button>
  </div>
  <button id="analyzeBtn" class="analyze-btn">ANALYZE</button>
</section>
```

#### Left Panel (After)
```html
<section class="findings-panel findings-log-panel">
  <h3>Findings Log</h3>
  <div id="findingsLog" class="findings-log">
    <p class="empty-state">Select a starting pattern to begin</p>
  </div>

  <div id="startingPatternSection" class="starting-pattern-section">
    <h4>Quick Start</h4>
    <div class="quick-start-buttons">
      <button class="quick-start-btn" data-finding="reticulation">Reticulation</button>
      <button class="quick-start-btn" data-finding="ground_glass">Ground Glass</button>
      <!-- 6 most common patterns only -->
    </div>
  </div>

  <div class="findings-actions">
    <button id="resetBtn" class="reset-btn">Reset</button>
    <button id="debugAnalyzeBtn" class="debug-btn">Debug Analyze</button>
  </div>
</section>
```

**Changes:**
- Removed 20-button finding selector
- Added quick-start with 6 common patterns
- Added findings log (running log of answers)
- Removed "ANALYZE" button (now auto-triggered)
- Panel narrowed from 35% to 22% width

#### Right Panel (Before)
```html
<section class="results-panel">
  <div class="results-container">
    <!-- 4 cards in 2x2 grid -->
    <div class="result-card">Next Question...</div>
    <div class="result-card">Detected Syndromes...</div>
    <div class="result-card">Differential Diagnosis...</div>
    <div class="result-card">Report...</div>
  </div>
</section>
```

#### Right Panel (After)
```html
<section class="results-panel guided-workflow">
  <!-- Large question card (full width, 300px minimum height) -->
  <div class="guided-question-card result-card">
    <h3 class="card-title">Next Question</h3>
    <div id="nextQuestion" class="card-content guided-question-content">
      <p class="empty-state">Select a starting pattern to begin</p>
    </div>
  </div>

  <!-- Compact results below -->
  <div class="results-summary">
    <div class="result-card compact-card">Syndromes...</div>
    <div class="result-card compact-card">Differential...</div>
  </div>

  <!-- Full report (hidden until complete) -->
  <div id="reportSection" class="report-section" style="display: none;">
    <div class="result-card">Report...</div>
  </div>
</section>
```

**Changes:**
- Question card now full-width and 300px+ minimum
- Results moved to compact 2-column grid below question
- Report hidden by default (show when workflow complete)
- Panel widened from 65% to 78% width

---

### 2. CSS Changes (`frontend/styles.css`)

#### Panel Sizing
```css
.findings-panel {
    width: 22%;        /* Was 35% */
}

.results-panel {
    flex: 1;           /* Now takes 78% instead of 65% */
}
```

#### Guided Question Card
```css
.guided-question-card {
    flex-shrink: 0;
    min-height: 300px;  /* Large, prominent */
}

.guided-question-content {
    min-height: 250px;  /* Plenty of space for question + answers */
}
```

#### Findings Log
```css
.findings-log {
    flex: 1;
    background-color: var(--bg-tertiary);
    border: 1px solid var(--border-color);
    padding: 12px;
    margin-bottom: 12px;
    overflow-y: auto;
    font-size: 12px;
}

.findings-log-entry {
    padding: 6px 8px;
    margin-bottom: 4px;
    background-color: var(--bg-secondary);
    border-left: 3px solid var(--border-color);
}

.findings-log-entry.positive::before {
    content: "✓ ";
    color: var(--success);
}

.findings-log-entry.negative::before {
    content: "✗ ";
    color: var(--error);
}

.findings-log-entry.uncertain::before {
    content: "? ";
    color: var(--warning);
}

.findings-log-entry.characteristic::before {
    content: "◆ ";
    color: var(--accent-primary);
}
```

#### Quick Start Buttons
```css
.quick-start-buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
}

.quick-start-btn {
    flex: 1;
    min-width: calc(50% - 3px);
    padding: 6px 10px;
    font-size: 11px;
    background-color: var(--bg-tertiary);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    cursor: pointer;
}

.quick-start-btn:hover {
    background-color: var(--accent-primary);
    color: #ffffff;
    transform: translateY(-1px);
}
```

#### Compact Results
```css
.results-summary {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    flex-shrink: 0;
}

.compact-card {
    max-height: 250px;
}

.compact-card .card-content {
    max-height: 200px;
    font-size: 12px;
}
```

---

### 3. JavaScript Changes (`frontend/app.js`)

#### State Management
```javascript
// OLD:
const state = {
    selectedFindings: new Set(),  // Could have many findings
    isLoading: false,
    lastResponse: null,
    theme: localStorage.getItem('theme') || 'dark-mode'
};

// NEW:
const state = {
    selectedFindings: new Set(),
    isLoading: false,
    lastResponse: null,
    theme: localStorage.getItem('theme') || 'dark-mode',
    workflowActive: false  // Track if guided workflow is running
};
```

#### Workflow Initialization
```javascript
// OLD: Finding buttons grouped by category
findingButtons.forEach(button => {
    button.addEventListener('click', () => {
        const finding = button.dataset.finding;
        if (state.selectedFindings.has(finding)) {
            state.selectedFindings.delete(finding);
            button.classList.remove('active');
        } else {
            state.selectedFindings.add(finding);
            button.classList.add('active');
        }
        updateSelectedList();
        updateAnalyzeButton();
    });
});

// NEW: Quick start buttons
quickStartBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        const finding = btn.dataset.finding;
        
        // Clear previous findings, start fresh
        state.selectedFindings.clear();
        state.selectedFindings.add(finding);
        state.workflowActive = true;

        updateFindingsLog();
        updateStatus('Analyzing...', 'loading');

        // Auto-call /analyze immediately
        analyzeFindings();
    });
});
```

#### Findings Display
```javascript
// OLD: Selected list with individual items and remove buttons
updateSelectedList() {
    if (state.selectedFindings.size === 0) {
        selectedList.innerHTML = '<p class="empty-state">No findings selected</p>';
        return;
    }
    const items = Array.from(state.selectedFindings)
        .sort()
        .map(finding => `<span class="selected-item">
            ${formatFindingName(finding)}
            <span class="remove" data-finding="${finding}">✕</span>
        </span>`)
        .join('');
    selectedList.innerHTML = items;
}

// NEW: Log with color-coded entries by type
updateFindingsLog() {
    if (state.selectedFindings.size === 0) {
        findingsLog.innerHTML = '<p class="empty-state">👈 Select starting pattern</p>';
        return;
    }
    const findings = Array.from(state.selectedFindings).sort();
    const entries = findings.map(finding => {
        let type = 'positive';
        if (finding.startsWith('no_')) type = 'negative';
        else if (finding.startsWith('uncertain_')) type = 'uncertain';
        else if (finding.includes('_')) type = 'characteristic';
        
        const displayName = formatFindingName(finding);
        return `<div class="findings-log-entry ${type}">${displayName}</div>`;
    }).join('');
    findingsLog.innerHTML = entries;
}
```

#### Answer Handling
```javascript
// OLD: Manual ANALYZE button
analyzeBtn.addEventListener('click', analyzeFindings);

// NEW: Auto-triggered on answer selection
function attachAnswerButtonListeners() {
    const answerButtons = document.querySelectorAll('.answer-btn');
    answerButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const answerValue = btn.dataset.answerValue;
            const answerType = btn.dataset.answerType;

            // Add answer to findings (based on type)
            state.selectedFindings.add(answerValue);
            updateFindingsLog();

            // Auto-trigger next analysis
            setTimeout(() => analyzeFindings(), 100);
        });
    });
}
```

#### Workflow Control
```javascript
// Reset button (clears findings and restarts)
resetBtn.addEventListener('click', () => {
    state.selectedFindings.clear();
    state.workflowActive = false;
    updateFindingsLog();
    clearResults();
    updateStatus('Workflow reset', 'success');
});

// Debug button (manual analyze for testing)
debugAnalyzeBtn.addEventListener('click', () => {
    analyzeFindings();
});
```

#### Status Display
```javascript
// OLD:
function updateStatus(message, type = 'success') {
    statusText.textContent = message;
    statusIndicator.className = 'status-indicator';
    // ... handle type
}

// NEW:
function updateStatus(message, type = 'success') {
    statusText.textContent = message;
    if (state.workflowActive) {
        statusText.textContent += ' (Guided mode active)';  // ← Shows status
    }
    statusIndicator.className = 'status-indicator';
    // ... handle type
}
```

---

## Workflow Behavior

### Scenario: Doctor evaluates patient with interstitial lung disease

```
┌─ INITIAL STATE ─────────────────────────────────────────┐
│ Doctor sees:                                            │
│ - Left: 6 quick-start buttons                           │
│ - Right: "Select a starting pattern to begin"           │
│ - Status: "Ready - Select a starting pattern"           │
└─────────────────────────────────────────────────────────┘
         Doctor clicks "Reticulation"
                    ↓
┌─ STEP 1 ────────────────────────────────────────────────┐
│ Frontend:                                               │
│ - Clears selectedFindings                               │
│ - Adds "reticulation"                                   │
│ - Calls /analyze immediately                            │
│                                                         │
│ Backend:                                                │
│ - Processes findings = {"reticulation"}                 │
│ - Returns: next_question about traction_bronchiectasis  │
│                                                         │
│ Doctor sees:                                            │
│ - Left: Findings log shows ✓ Reticulation              │
│ - Right: Large question card with 6 answer options     │
│ - Status: "Analysis complete (Guided mode active)"      │
└─────────────────────────────────────────────────────────┘
         Doctor clicks "Есть" (moderate severity)
                    ↓
┌─ STEP 2 ────────────────────────────────────────────────┐
│ Frontend:                                               │
│ - Adds "traction_bronchiectasis_moderate" to findings   │
│ - Calls /analyze immediately                            │
│ - Updates findings log                                  │
│                                                         │
│ Backend:                                                │
│ - Processes findings = {                                │
│     "reticulation",                                     │
│     "traction_bronchiectasis_moderate"                  │
│   }                                                     │
│ - Returns: next_question about honeycombing             │
│                                                         │
│ Doctor sees:                                            │
│ - Left: Findings log shows:                             │
│   ✓ Reticulation                                        │
│   ◆ Traction_bronchiectasis_moderate                    │
│ - Right: New question card about honeycombing           │
│ - Syndromes & Differential update incrementally         │
└─────────────────────────────────────────────────────────┘
         Doctor clicks "Сомневаюсь" (uncertain)
                    ↓
┌─ STEP 3 ────────────────────────────────────────────────┐
│ Frontend:                                               │
│ - Adds "uncertain_honeycombing"                         │
│ - Calls /analyze                                        │
│                                                         │
│ Backend:                                                │
│ - Processes uncertain finding                          │
│ - May ask another question OR report final results      │
│                                                         │
│ Doctor sees:                                            │
│ - Left: Updated findings log with ? uncertain entry     │
│ - Right: Either next question OR final results          │
│ - Report section appears when workflow complete         │
└─────────────────────────────────────────────────────────┘
```

---

## Answer Type Handling

| Answer Type | Value Pattern | Handling | Example |
|---|---|---|---|
| `positive` | `{finding}` | Add to findings | `traction_bronchiectasis` |
| `negative` | `no_{finding}` | Add to findings | `no_honeycombing` |
| `uncertain` | `uncertain_{finding}` | Add to findings | `uncertain_cavity` |
| `characteristic` | `{finding}_{key}` | Add to findings | `traction_bronchiectasis_mild` |

All types added to `selectedFindings` and sent back to backend on next `/analyze` call.

---

## Key Features

✅ **Guided Workflow**
- Doctor starts with ONE pattern
- System leads through question chain
- No manual multi-selection required

✅ **Auto-Progression**
- Answer click triggers next question automatically
- No "click ANALYZE" button required
- Natural conversation flow

✅ **Real-Time Feedback**
- Findings log updates immediately
- Syndromes/Differential update as doctor answers
- No batch delay

✅ **Answer Type Feedback**
- Color-coded log entries (✓ ✗ ? ◆)
- Visual indication of positive/negative/uncertain/characteristic
- Easy to track reasoning

✅ **Knowledge Base Driven**
- All answer options from backend
- Frontend is pure UI (no medical logic)
- Fully structured (no freetext)

---

## Backward Compatibility

### What Changed
- HTML layout and panel sizing
- CSS grid/flexbox structure
- JavaScript workflow logic

### What Stayed the Same
- API endpoint `/analyze`
- API request format: `{findings: [...]}`
- API response structure (still includes next_question, syndromes, differential, report)
- Backend Question Engine
- Disease Core engines

### Migration Path
- Old UI can be restored by reverting HTML/CSS/JS
- Database/backend fully compatible
- No data migration needed

---

## Testing Checklist

- ✅ Quick-start buttons trigger auto-analyze
- ✅ Question card displays with allowed_answers
- ✅ Answer buttons properly color-coded by type
- ✅ Answer click adds finding to findings log
- ✅ Next question appears after answer
- ✅ Findings log updates real-time
- ✅ Reset button clears workflow
- ✅ Status shows "Guided mode active" during workflow
- ✅ Syndromes/Differential update incrementally
- ✅ No JavaScript errors in console
- ✅ Responsive design (mobile, tablet, desktop)

---

## Future Enhancements

1. **Question History**
   - Show breadcrumb of previous questions
   - Allow "go back" to revise answer

2. **Confidence Scoring**
   - Show how confident system is about diagnosis
   - Highlight uncertain findings

3. **Pattern Recognition**
   - Suggest starting patterns based on image features
   - Auto-detect common patterns

4. **Explanation Cards**
   - Show why system is asking each question
   - Link to clinical evidence

5. **Batch Mode Toggle**
   - Let doctors switch between guided and batch mode
   - For power users who want quick manual entry

6. **Export Workflow**
   - Save question-answer sequence
   - Export as structured report
   - For audit/review

---

## References

- [KB-Driven Answer Options](../../memory/architecture_kb_driven_answers.md)
- [Question Card Contract](./QUESTION_CARD_CONTRACT.md)
- [Question Engine](../../src/core/question_engine.py)
- [Frontend App](../../frontend/app.js)
