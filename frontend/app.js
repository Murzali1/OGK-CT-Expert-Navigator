// ===================================
// Configuration
// ===================================

const DEV_MODE = false;  // Set to true to enable old pattern-first workflow in debug mode

// ===================================
// Guided Workflow State
// ===================================

const state = {
    selectedFindings: new Set(),
    isLoading: false,
    lastResponse: null,
    theme: localStorage.getItem('theme') || 'dark-mode',
    workflowActive: false,
    currentQuestion: null,  // Track current question for characteristic handling
    registryState: null,    // Clinical Facts Registry from API
    locationState: null,    // Location Context state from API
    locationResponse: null,  // Current location answer being sent

    // Location-first workflow (MANDATORY)
    selectedLocation: null,  // Selected lung zone
    selectedPattern: null,   // Selected pattern/finding
    locationContext: null,   // Derived location context
    structuredFinding: null,  // Complete structured finding with location + pattern
    structuredFindings: [],   // Array of structured findings

    // SPRINT 4: Multi-finding navigation
    activeFindingId: null,   // Currently active finding (for multi-track workflow)
    findingCounter: 0,       // Counter for generating finding IDs

    // SPRINT 7: Completion tracking
    completionOffered: false,  // Is completion card currently shown?
    completionData: null,      // Data for completion card display
    completedFindings: new Set(), // Set of completed finding IDs
    completionSkipNextDisplay: false, // Skip completion card on next display (e.g., after Continue click)
};

const API_BASE_URL = 'http://localhost:8000';

// ===================================
// DOM Elements
// ===================================

const themeToggle = document.getElementById('themeToggle');
const statusText = document.getElementById('status');
const statusIndicator = document.getElementById('statusIndicator');

// Findings log and controls
const findingsLog = document.getElementById('findingsLog');
const resetBtn = document.getElementById('resetBtn');
const debugAnalyzeBtn = document.getElementById('debugAnalyzeBtn');
const startingPatternSection = document.getElementById('startingPatternSection');

// NEW: Location-first workflow elements
const lungMapSection = document.getElementById('lungMapSection');
const lungMapContainer = document.getElementById('lungMapContainer');
const locationChipSection = document.getElementById('locationChipSection');
const locationChip = document.getElementById('locationChip');
const locationChipText = document.getElementById('locationChipText');
const changeLocationBtn = document.getElementById('changeLocationBtn');
const patternSelectionSection = document.getElementById('patternSelectionSection');
const patternSelectionGrid = document.getElementById('patternSelectionGrid');

// Quick start buttons and pattern option buttons will be queried in init()
let quickStartBtns = null;
let patternOptionBtns = null;

// Result containers
const resultsElements = {
    nextQuestion: document.getElementById('nextQuestion'),
    syndromes: document.getElementById('syndromes'),
    differential: document.getElementById('differential')
};

// Analysis complete UI elements
const analysisCompleteSection = document.getElementById('analysisCompleteSection');
const questionSection = document.getElementById('questionSection');
const resultsSummary = document.getElementById('resultsSummary');
const findingsSummary = document.getElementById('findingsSummary');
const syndromesSummary = document.getElementById('syndromesSummary');
const differentialSummary = document.getElementById('differentialSummary');
const generateReportBtn = document.getElementById('generateReportBtn');
const generateReportFromCompleteBtn = document.getElementById('generateReportFromCompleteBtn');
const reportModal = document.getElementById('reportModal');
const reportContent = document.getElementById('reportContent');
const closeReportBtn = document.getElementById('closeReportBtn');

// SPRINT 6: Multi-track controls
const addAnotherFindingBtn = document.getElementById('addAnotherFindingBtn');
const markCompleteBtn = document.getElementById('markCompleteBtn');

console.log('=== DOM ELEMENTS INITIALIZED ===');
console.log('Findings log:', findingsLog ? 'YES' : 'NO');
console.log('Quick start buttons: will be queried in init()');
console.log('Results elements:', Object.keys(resultsElements).length);

// ===================================
// Theme Toggle
// ===================================

function initializeTheme() {
    document.body.className = state.theme;
    updateThemeToggle();
}

function toggleTheme() {
    const newTheme = state.theme === 'dark-mode' ? 'light-mode' : 'dark-mode';
    state.theme = newTheme;
    document.body.className = newTheme;
    localStorage.setItem('theme', newTheme);
    updateThemeToggle();
}

function updateThemeToggle() {
    const icon = state.theme === 'dark-mode' ? '🌙 Dark' : '☀️ Light';
    themeToggle.textContent = icon;
}

themeToggle.addEventListener('click', toggleTheme);

// ===================================
// Location-First Workflow: Lung Map
// ===================================

let lungMap = null;

// SPRINT 7: Completion Card
let completionCard = null;
let graphResultsPanel = null;  // TASK 44: Graph Results Panel

function initializeLungMap() {
    lungMap = new LungMapComponent('lungMapContainer', onLocationSelected);
    console.log('Lung map initialized');

    // SPRINT 7: Initialize completion card
    completionCard = new CompletionCard('completionCardContainer');
    console.log('Completion card initialized');

    // TASK 44: Initialize Graph Results Panel (AYRA Alpha)
    graphResultsPanel = new GraphResultsPanel('graphResultsPanel');
    window.graphResultsPanel = graphResultsPanel;  // Make globally available
    console.log('Graph Results Panel initialized');
}

function onLocationSelected(selection) {
    console.log('\n[ON LOCATION SELECTED] Called with:', selection);
    const { zoneId, label, locationContext } = selection;

    state.selectedLocation = zoneId;
    state.locationContext = locationContext;

    console.log('[ON LOCATION SELECTED] Updated state:');
    console.log('  state.selectedLocation:', state.selectedLocation);
    console.log('  state.locationContext:', state.locationContext);

    // Show location chip
    locationChipText.textContent = label;
    locationChipSection.style.display = 'block';

    // Show pattern selection
    patternSelectionSection.style.display = 'block';

    // HARD RESET: Enable pattern buttons now that location is selected
    updatePatternButtonState();
    console.log('[ON LOCATION SELECTED] Pattern buttons enabled');

    updateStatus(`📍 Location selected: ${label} — Choose pattern`, 'success');
    console.log('[LOCATION-FIRST] Location selected:', { zoneId, locationContext });
}

function onPatternSelected(patternId) {
    // HARD RESET: Validate location exists before proceeding
    if (!state.locationContext) {
        console.error('[HARD RESET VIOLATION] Pattern selected without location_context');
        updateStatus('❌ ERROR: Location context missing. This should not happen.', 'error');
        return;
    }

    state.selectedPattern = patternId;

    // HARD RESET: Create structured finding as primary source (WITHOUT axial_distribution yet)
    // This replaces the old pattern-first workflow
    state.structuredFinding = {
        id: `finding_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
        region_id: state.selectedLocation,
        pattern: patternId,
        location_context: { ...state.locationContext },  // Copy location context
        derived_location_features: [],
        characteristics: {},
        source: "map_click"
    };

    // SPRINT 4: APPEND to structured findings array (instead of replacing)
    // This preserves existing findings for multi-track workflow
    state.structuredFindings.push(state.structuredFinding);
    state.activeFindingId = state.structuredFinding.id;
    updateDebugInfo();  // Update debug info for E2E tests

    // DEBUG: Log structured finding creation
    console.log('\n========== LOCATION-FIRST: STRUCTURED FINDING CREATED ==========');
    console.log('selected_pattern:', patternId);
    console.log('selected_region:', state.selectedLocation);
    console.log('selected_location_context:', state.locationContext);
    console.log('structured_finding_created:', state.structuredFinding);
    console.log('[SPRINT 4] structuredFindings.length:', state.structuredFindings.length);
    console.log('[SPRINT 4] All findings:', state.structuredFindings);
    console.log('================================================================\n');

    // Keep legacy findings array for debug purposes only
    state.selectedFindings.clear();
    state.selectedFindings.add(patternId);
    state.workflowActive = true;

    updateFindingsLog();

    // NEW: Show distribution selection card instead of analyzing immediately
    console.log('[LOCATION-FIRST] Pattern selected. Now showing distribution selection...');
    showDistributionSelectionCard();
    updateStatus('📍 Select pattern distribution', 'success');
}

// Distribution Selection (NEW)
function showDistributionSelectionCard() {
    const distributionSection = document.getElementById('distributionSelectionSection');
    if (distributionSection) {
        distributionSection.style.display = 'block';
        console.log('[DISTRIBUTION] Card shown');
    }
}

function hideDistributionSelectionCard() {
    const distributionSection = document.getElementById('distributionSelectionSection');
    if (distributionSection) {
        distributionSection.style.display = 'none';
    }
}

function setupDistributionButtonHandlers() {
    const distributionBtns = document.querySelectorAll('.distribution-option-btn');
    console.log(`[DISTRIBUTION] Setting up ${distributionBtns.length} distribution button handlers`);

    distributionBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const distribution = btn.dataset.distribution;
            console.log(`[DISTRIBUTION] Selected: ${distribution}`);

            // Update visual feedback
            distributionBtns.forEach(b => b.classList.remove('selected'));
            btn.classList.add('selected');

            // Update structured finding with selected distribution
            if (state.structuredFinding && state.structuredFinding.location_context) {
                state.structuredFinding.location_context.axial_distribution = distribution === 'uncertain' ? null : distribution;
                console.log(`[DISTRIBUTION] Updated location_context.axial_distribution: ${state.structuredFinding.location_context.axial_distribution}`);
            }

            // After short delay, send to graph engine
            setTimeout(() => {
                hideDistributionSelectionCard();
                updateStatus('📊 Loading graph analysis...', 'loading');
                sendFindingToGraphEngine();
            }, 200);
        });
    });
}

// Pattern selection event handlers - will be set up in init()
function setupPatternButtonHandlers() {
    if (!patternOptionBtns || patternOptionBtns.length === 0) {
        console.warn('[INITIALIZATION] No pattern option buttons found');
        return;
    }

    console.log(`[INITIALIZATION] Setting up ${patternOptionBtns.length} pattern button handlers`);

    // HARD RESET: Pattern selection now REQUIRES location to be selected first
    patternOptionBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            console.log(`[PATTERN BUTTON CLICKED] Button clicked: ${btn.dataset.pattern}`);
            console.log(`[PATTERN BUTTON CLICKED] selectedLocation: ${state.selectedLocation}, locationContext: ${state.locationContext}`);

            // MANDATORY: Must select location first
            if (!state.selectedLocation || !state.locationContext) {
                updateStatus('❌ Сначала выберите область на карте лёгких.', 'error');
                console.warn('[LOCATION-FIRST ENFORCEMENT] Pattern selected without location context');
                return;
            }

            const patternId = btn.dataset.pattern;
            console.log(`[PATTERN BUTTON CLICKED] Pattern ID: ${patternId}`);

            // Visual feedback
            patternOptionBtns.forEach(b => b.classList.remove('selected'));
            btn.classList.add('selected');

            console.log('[PATTERN BUTTON CLICKED] Calling onPatternSelected()');
            onPatternSelected(patternId);
        });
    });
}

// Initialize pattern buttons as disabled (will be enabled when location is selected)
function updatePatternButtonState() {
    const locationSelected = state.selectedLocation && state.locationContext;
    console.log(`[UPDATE PATTERN BUTTON STATE] Location selected: ${locationSelected}`);
    console.log(`[UPDATE PATTERN BUTTON STATE] Total buttons: ${patternOptionBtns ? patternOptionBtns.length : 0}`);

    if (!patternOptionBtns || patternOptionBtns.length === 0) {
        console.warn('[UPDATE PATTERN BUTTON STATE] No pattern buttons found!');
        return;
    }

    patternOptionBtns.forEach(btn => {
        btn.disabled = !locationSelected;
        btn.style.opacity = locationSelected ? '1' : '0.5';
        btn.style.cursor = locationSelected ? 'pointer' : 'not-allowed';
    });

    console.log(`[UPDATE PATTERN BUTTON STATE] Buttons ${locationSelected ? 'ENABLED' : 'DISABLED'}`);
}

// Change location button
if (changeLocationBtn) {
    changeLocationBtn.addEventListener('click', () => {
        state.selectedLocation = null;
        state.locationContext = null;
        state.selectedPattern = null;
        state.structuredFinding = null;

        locationChipSection.style.display = 'none';
        patternSelectionSection.style.display = 'none';

        if (lungMap) {
            lungMap.clearSelection();
        }

        patternOptionBtns.forEach(btn => btn.classList.remove('selected'));

        updateStatus('Location cleared', 'success');
        console.log('Location changed');
    });
}

// Initialize workflow on page load
if (lungMapContainer) {
    initializeLungMap();

    // HARD RESET: Initialize pattern buttons as disabled
    updatePatternButtonState();

    // Log mode
    console.log(`[INITIALIZATION] Mode: ${DEV_MODE ? 'DEV_MODE' : 'PRODUCTION'}`);
    console.log('[LOCATION-FIRST] Workflow initialized - location selection required to begin');
}

// ===================================
// Guided Workflow: Starting Pattern
// ===================================

function setupQuickStartButtonHandlers() {
    if (!quickStartBtns || quickStartBtns.length === 0) {
        console.log('[INITIALIZATION] No quick-start buttons found (expected in production)');
        return;
    }

    console.log(`[INITIALIZATION] Setting up ${quickStartBtns.length} quick-start button handlers`);

    quickStartBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            // HARD RESET: Quick-start disabled in production
            if (!DEV_MODE) {
                updateStatus('❌ Quick Start disabled. Use location map to begin.', 'error');
                console.warn('[HARD RESET] Quick-start attempted in production mode');
                return;
            }

            // DEV_MODE: Allow old pattern-first workflow for testing only
            const finding = btn.dataset.finding;
            console.warn(`[DEV_MODE] Starting pattern-first workflow with: ${finding}`);

            state.selectedFindings.clear();
            state.selectedFindings.add(finding);
            state.workflowActive = true;

            // DEV MODE: Create minimal structured finding for backward compat testing
            state.structuredFindings = [];  // Empty - triggers location_context_required validation
            state.structuredFinding = null;

            updateFindingsLog();
            updateStatus('⚠️ DEV MODE: Analyzing without location...', 'warning');

            analyzeFindings();
        });
    });
}

// HARD RESET: Hide quick-start section in production
if (!DEV_MODE && startingPatternSection) {
    startingPatternSection.style.display = 'none';
    console.log('[LOCATION-FIRST] Quick-start section hidden in production mode');
}

resetBtn.addEventListener('click', () => {
    state.selectedFindings.clear();
    state.workflowActive = false;
    state.currentQuestion = null;
    state.registryState = null;
    state.locationState = null;
    state.locationResponse = null;

    // HARD RESET: Clear location-first state
    state.selectedLocation = null;
    state.selectedPattern = null;
    state.locationContext = null;
    state.structuredFinding = null;
    state.structuredFindings = [];

    updateFindingsLog();
    clearResults();
    hideAnalysisComplete();
    hideDistributionSelectionCard();  // NEW: Hide distribution card on reset

    // Hide location and pattern sections
    locationChipSection.style.display = 'none';
    patternSelectionSection.style.display = 'none';

    // Clear pattern button selection
    patternOptionBtns.forEach(btn => btn.classList.remove('selected'));

    // HARD RESET: Disable pattern buttons until location is selected again
    updatePatternButtonState();

    // Reset lung map
    if (lungMap) {
        lungMap.clearSelection();
    }

    updateStatus('🔄 Reset complete. Select location to begin.', 'success');
    generateReportBtn.disabled = true;
    console.log('[LOCATION-FIRST] Workflow reset');
});

debugAnalyzeBtn.addEventListener('click', () => {
    analyzeFindings();
});

function handleGenerateReportClick() {
    console.log('[Report Handler] Generate Report clicked');
    console.log('[Report Handler] state.lastResponse exists:', !!state.lastResponse);
    if (state.lastResponse) {
        console.log('[Report Handler] Calling showReportModal');
        showReportModal(state.lastResponse);
    } else {
        console.error('[Report Handler] ERROR: lastResponse undefined');
    }
}

if (generateReportBtn) {
    console.log('[LIFECYCLE] Setting up Generate Report button handlers');
    // Primary handler via addEventListener (works with native clicks)
    generateReportBtn.addEventListener('click', handleGenerateReportClick);
    // Fallback via onclick (ensures compatibility with automated testing like Playwright)
    generateReportBtn.onclick = handleGenerateReportClick;
} else {
    console.log('[LIFECYCLE] ERROR: generateReportBtn NOT FOUND in DOM');
}

if (generateReportFromCompleteBtn) {
    console.log('[LIFECYCLE] Setting up Generate Report From Complete button handlers');
    generateReportFromCompleteBtn.addEventListener('click', handleGenerateReportClick);
    generateReportFromCompleteBtn.onclick = handleGenerateReportClick;
}

if (closeReportBtn) {
    closeReportBtn.addEventListener('click', () => {
        hideElement('reportModal');
    });
}

if (reportModal) {
    reportModal.addEventListener('click', (e) => {
        if (e.target === reportModal) {
            hideElement('reportModal');
        }
    });
}

// SPRINT 6: Multi-track button handlers
if (addAnotherFindingBtn) {
    addAnotherFindingBtn.addEventListener('click', () => {
        addAnotherFinding();
    });
}

if (markCompleteBtn) {
    markCompleteBtn.addEventListener('click', () => {
        markFindingComplete();
    });
}

// SPRINT 7: Completion card button handlers
function onCompletionComplete() {
    console.log('[SPRINT 7] onCompletionComplete() called');
    state.completionOffered = false;
    state.completionData = null;
    if (state.activeFindingId) {
        state.completedFindings.add(state.activeFindingId);
    }
    const unfinishedFinding = state.structuredFindings.find(f => !state.completedFindings.has(f.id));
    if (unfinishedFinding) {
        state.activeFindingId = unfinishedFinding.id;
        updateDebugInfo();
        analyzeFindings();
    } else {
        showAnalysisComplete(state.lastResponse);
    }
}

function onCompletionAddAnother() {
    console.log('[SPRINT 7] onCompletionAddAnother() called');
    state.completionOffered = false;
    state.completionData = null;
    state.selectedLocation = null;
    state.selectedPattern = null;
    state.locationContext = null;
    state.structuredFinding = null;
    state.findingCounter++;
    state.activeFindingId = `finding_${state.findingCounter}`;
    updateDebugInfo();
    hideAnalysisComplete();
    clearResults();
    lungMapSection.style.display = 'block';
    locationChipSection.style.display = 'none';
    patternSelectionSection.style.display = 'none';
    updateStatus('➕ Add another finding — Select location', 'success');
}

function onCompletionContinue() {
    console.log('[SPRINT 7] onCompletionContinue() called');
    state.completionOffered = false;
    state.completionData = null;
    // SPRINT 7: Flag to skip completion card on next response (user explicitly chose to continue)
    state.completionSkipNextDisplay = true;
    analyzeFindings();
    updateStatus('▶ Continuing clarification...', 'success');
}

// ===================================
// Findings Log Display
// ===================================

function updateFindingsLog() {
    if (state.selectedFindings.size === 0) {
        findingsLog.innerHTML = '<p class="empty-state">👈 Select a starting pattern to begin</p>';
        return;
    }

    const findings = Array.from(state.selectedFindings).sort();
    const entries = findings.map(finding => {
        // Determine type based on finding name
        let type = 'positive';
        if (finding.startsWith('no_')) {
            type = 'negative';
        } else if (finding.startsWith('uncertain_')) {
            type = 'uncertain';
        } else if (finding.includes('_')) {
            type = 'characteristic';
        }

        const displayName = formatFindingName(finding);
        return `<div class="findings-log-entry ${type}">${displayName}</div>`;
    }).join('');

    findingsLog.innerHTML = entries;
}

function formatFindingName(finding) {
    const clinicalMap = {
        'honeycombing': 'Сотовое лёгкое',
        'reticulation': 'Ретикулярные изменения',
        'traction_bronchiectasis': 'Тракционные бронхоэктазы',
        'consolidation': 'Консолидация',
        'ground_glass_predominance': 'Матовое стекло',
        'air_trapping': 'Воздушная ловушка',
        'mosaic_attenuation': 'Мозаичная атenuация',
        'centrilobular_nodules': 'Центрилобулярные узелки',
        'architectural_distortion': 'Деформация архитектоники',
        'basal_predominance': 'Базальное преобладание',
        'bilateral_distribution': 'Двусторонняя локализация',
        'bilateral_symmetric': 'Двусторонняя симметричная',
        'subpleural_distribution': 'Субплевральное распределение',
        'upper_mid_predominance': 'Преобладание в верхних отделах',
        'upper_lobe': 'Верхние доли',
        'lower_lobe': 'Нижние доли',
        'focal_distribution': 'Очаговая локализация',
        'unilateral': 'Односторонняя',
        'peribronchovascular': 'Перибронхиальное распределение',
        'scar_like_opacity': 'Рубцовое затемнение',
        'pleural_thickening': 'Утолщение плевры',
        'lobar_segmental': 'Долевое/сегментарное',
        'symmetric_distribution': 'Симметричное распределение',
        'subpleural_sparing': 'Сохранность субплевральной зоны',
        'diffuse': 'Диффузное распределение',
        'extensive_ground_glass': 'Обширное матовое стекло',
        'cavitation': 'Кавитация',
        'no_honeycombing': 'Отсутствие сотового лёгкого',
        'no_reticulation': 'Отсутствие ретикуляции',
        'no_traction_bronchiectasis': 'Отсутствие тракционных бронхоэктазов',
    };

    if (clinicalMap[finding]) {
        return clinicalMap[finding];
    }

    return finding
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

// ===================================
// API Communication
// ===================================

// TASK 44: Send finding to graph engine and display graph results
async function sendFindingToGraphEngine() {
    if (!state.selectedPattern) {
        console.warn('[GRAPH ENGINE] No pattern selected');
        return;
    }

    try {
        console.log('[GRAPH ENGINE] Initializing graph engine...');

        // Step 1: Initialize graph engine (idempotent)
        const initResponse = await fetch(`${API_BASE_URL}/api/graph/initialize`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        if (!initResponse.ok) {
            throw new Error(`Graph init failed: ${initResponse.status}`);
        }

        console.log('[GRAPH ENGINE] Graph initialized');

        // Step 2: Inject finding into graph engine
        console.log(`[GRAPH ENGINE] Injecting finding: ${state.selectedPattern}`);

        const injectResponse = await fetch(`${API_BASE_URL}/api/graph/inject-finding`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                finding_id: state.selectedPattern,
                is_present: true
            })
        });

        if (!injectResponse.ok) {
            throw new Error(`Graph inject failed: ${injectResponse.status}`);
        }

        const data = await injectResponse.json();

        if (data.status === 'success') {
            console.log(`[GRAPH ENGINE] Finding injected, converged in ${data.ticks} ticks`);

            // Step 3: Update Graph Results Panel with state
            if (window.graphResultsPanel) {
                const devMode = DEV_MODE || window.devMode;
                window.graphResultsPanel.setState(data.state.state, devMode);
            }

            // Step 4: Show graph results panel
            const panel = document.getElementById('graphResultsPanel');
            if (panel) {
                panel.style.display = 'block';
                console.log('[GRAPH ENGINE] Graph results panel displayed');
            }

            updateStatus(`✓ Graph ready (${data.ticks} ticks)`, 'success');
        } else {
            console.error('[GRAPH ENGINE] Unexpected response:', data);
            updateStatus('❌ Graph engine error', 'error');
        }
    } catch (error) {
        console.error('[GRAPH ENGINE] Error:', error);
        updateStatus(`❌ Graph error: ${error.message}`, 'error');
    }
}

async function analyzeFindings() {
    console.log('\n[ANALYZE FINDINGS] Function called');
    console.log('[ANALYZE FINDINGS] state.selectedFindings.size:', state.selectedFindings.size);
    console.log('[ANALYZE FINDINGS] state.isLoading:', state.isLoading);

    if (state.selectedFindings.size === 0 || state.isLoading) {
        console.warn('[DEBUG] analyzeFindings blocked: findings empty or already loading');
        return;
    }

    state.isLoading = true;
    updateStatus('Analyzing...', 'loading');

    try {
        const findings = Array.from(state.selectedFindings).sort();
        console.log('[ANALYZE FINDINGS] Findings array:', findings);

        // CRITICAL DEBUG: Log EXACT state at analysis time
        console.log('\n' + '='*100);
        console.log('CRITICAL: STATE AT ANALYSIS TIME');
        console.log('='*100);
        console.log('state.selectedLocation:', state.selectedLocation);
        console.log('state.selectedPattern:', state.selectedPattern);
        console.log('state.locationContext:', state.locationContext);
        console.log('state.structuredFinding:', state.structuredFinding);
        console.log('state.structuredFindings:', state.structuredFindings);
        console.log('state.structuredFindings.length:', state.structuredFindings ? state.structuredFindings.length : 'UNDEFINED');
        console.log('DEV_MODE:', DEV_MODE);
        console.log('='*100 + '\n');

        // DEBUG: Log findings and structured finding before sending to API
        console.log('\n========== LOCATION-FIRST: PREPARING API REQUEST ==========');
        console.log('Structured findings (PRIMARY):', state.structuredFindings);
        console.log('Legacy findings (DEBUG ONLY):', findings);
        console.log('Location state:', state.locationState);
        console.log('============================================================\n');

        // HARD RESET: structured_findings is now the PRIMARY source
        // Legacy findings array is only for debug/backward compatibility
        // CRITICAL: ALWAYS include findings field (even if empty) - API requires it
        // SPRINT 5: Include active_finding_id for per-finding question isolation
        const requestPayload = {
            findings: findings,  // REQUIRED by API (even if empty array)
            structured_findings: state.structuredFindings && state.structuredFindings.length > 0 ? state.structuredFindings : null,
            active_finding_id: state.activeFindingId  // SPRINT 5: Active finding for question isolation
        };

        // SPRINT 5: Log multi-finding state
        console.log('[SPRINT 5] REQUEST PAYLOAD:');
        console.log('  structuredFindings.length:', state.structuredFindings?.length || 0);
        console.log('  activeFindingId:', state.activeFindingId);
        if (state.structuredFindings && state.structuredFindings.length > 0) {
            state.structuredFindings.forEach((sf, idx) => {
                console.log(`  Finding ${idx}: id=${sf.id}, pattern=${sf.pattern}, characteristics=${Object.keys(sf.characteristics || {}).length}`);
            });
        }

        // HARD RESET: Validate structured_findings in production - DO NOT SILENTLY FAIL
        if (!DEV_MODE && (!requestPayload.structured_findings || requestPayload.structured_findings.length === 0)) {
            const errorMsg = 'location_context_required: Structured findings not available. Please select location first, then pattern.';
            console.error('[HARD RESET VIOLATION]', errorMsg);
            console.error('[HARD RESET DEBUG] Full state:', {
                selectedLocation: state.selectedLocation,
                selectedPattern: state.selectedPattern,
                locationContext: state.locationContext,
                structuredFinding: state.structuredFinding,
                structuredFindings: state.structuredFindings
            });
            throw new Error(errorMsg);
        }

        console.log('[LOCATION-FIRST] Request payload:', JSON.stringify(requestPayload, null, 2));

        // Add registry state if available
        if (state.registryState) {
            requestPayload.registry_state = state.registryState;
        }

        // Add location state if available
        if (state.locationState) {
            // CRITICAL: For multitrack, update location_state to match ACTIVE finding's location
            if (state.structuredFindings && state.structuredFindings.length > 1 && state.activeFindingId) {
                console.log('[MULTITRACK] BEFORE: location_state =', state.locationState.location_context);
                console.log('[MULTITRACK] Finding active finding...');
                const activeFinding = state.structuredFindings.find(sf => sf && sf.id === state.activeFindingId);
                console.log('[MULTITRACK] Active finding:', activeFinding);
                if (activeFinding && activeFinding.location_context) {
                    // Update location_state with active finding's location context
                    state.locationState.location_context = activeFinding.location_context;
                    console.log('[MULTITRACK] AFTER: location_state =', state.locationState.location_context);
                }
            }
            requestPayload.location_state = state.locationState;
        }

        // Add location response if available
        if (state.locationResponse) {
            requestPayload.location_response = state.locationResponse;
            // Clear location response after sending
            state.locationResponse = null;
        }

        // CRITICAL: Log REQUEST BODY before sending to API
        console.log('\n' + '='.repeat(100));
        console.log('REQUEST BODY SENT TO API:');
        console.log('='.repeat(100));
        console.log(JSON.stringify(requestPayload, null, 2));
        console.log('='.repeat(100) + '\n');

        // Check what we're actually sending
        if (!requestPayload.structured_findings || requestPayload.structured_findings.length === 0) {
            console.error('[CRITICAL] structured_findings is MISSING or EMPTY in request body!');
            console.error('This will cause API to reject the request with 400 error');
        } else {
            console.log(`[SUCCESS] structured_findings present: ${requestPayload.structured_findings.length} finding(s)`);
        }

        const response = await fetch(`${API_BASE_URL}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestPayload)
        });

        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }

        const data = await response.json();
        console.log('[LIFECYCLE] API response received, assigning to state.lastResponse');
        console.log('[LIFECYCLE] Response keys:', Object.keys(data).join(', '));
        state.lastResponse = data;
        console.log('[LIFECYCLE] state.lastResponse assigned:', !!state.lastResponse);

        // Update registry and location state from response
        if (data.registry_state) {
            state.registryState = data.registry_state.facts;
        }
        if (data.location_state) {
            state.locationState = data.location_state;
        }

        // DEBUG: Log structured finding from response
        console.log('\n========== BACKEND RESPONSE: DEBUG INFO ==========');
        if (data.debug_structured_finding) {
            console.log('✓ Structured findings received by backend:');
            console.log(JSON.stringify(data.debug_structured_finding, null, 2));
        } else {
            console.log('⚠ No debug_structured_finding in response');
        }
        console.log('==================================================\n');

        console.log('=== API RESPONSE ===');
        console.log('Full Response:', data);
        console.log('Next Question:', data.next_question);
        console.log('Syndromes:', data.syndromes);
        console.log('Location State:', data.location_state);
        console.log('===================');

        displayResults(data);
        updateStatus('Analysis complete', 'success');

    } catch (error) {
        console.error('Error:', error);
        displayError(error.message);
        updateStatus('Error analyzing findings', 'error');
    } finally {
        state.isLoading = false;
    }
}

// ===================================
// Display Results
// ===================================

function displayResults(data) {
    if (!data) {
        console.warn('No data provided to displayResults');
        displayError('No data received from API');
        return;
    }

    // Store current question for characteristic answer handling
    state.currentQuestion = data.next_question;

    // Enable Generate Report button if there are findings
    if (state.selectedFindings.size > 0) {
        generateReportBtn.disabled = false;
    }

    // Check if workflow is complete
    const isWorkflowComplete = !data.next_question ||
                               data.next_question.type === 'complete' ||
                               (data.next_question && (!data.next_question.question ||
                                                       data.next_question.question.includes('Unable to determine')));

    // SPRINT 7: Check if completion is offered during active questioning
    if (data.completion_offered && completionCard && !isWorkflowComplete) {
        // Hide completion card during active questioning to prevent UI blocking
        if (completionCard.hide) {
            completionCard.hide();
        }
    }

    if (isWorkflowComplete) {
        hideAnalysisComplete();
        showAnalysisComplete(data);
        updateStatus('✓ Анализ завершён. Можно сформировать протокол.', 'success');
        console.log('Workflow complete - showing analysis complete section with Add Another Finding');
        // Display minimal results below
        displayMinimalResults(data);
        return;
    }

    // NEXT QUESTION
    try {
        let questionHtml = '';
        let hasAnswerButtons = false;

        if (data.next_question) {
            const nq = data.next_question;

            if (nq.question) {
                questionHtml += `<p class="report-text"><strong>${escapeHtml(nq.question)}</strong></p>`;
            }

            if (nq.reason) {
                questionHtml += `<p class="report-text" style="opacity: 0.8; font-size: 13px;"><em>${escapeHtml(nq.reason)}</em></p>`;
            }

            // Display allowed answers as interactive buttons
            if (nq.allowed_answers && Array.isArray(nq.allowed_answers) && nq.allowed_answers.length > 0) {
                questionHtml += '<div class="answer-buttons-container">';
                nq.allowed_answers.forEach(answer => {
                    if (answer && answer.label && answer.value) {
                        const typeClass = `answer-btn-${answer.type || 'default'}`;
                        const testId = answer.value === 'true' ? 'answer-yes' : answer.value === 'false' ? 'answer-no' : `answer-${answer.value}`;
                        questionHtml += `
                            <button class="answer-btn ${typeClass}" data-answer-value="${escapeHtml(answer.value)}" data-answer-type="${escapeHtml(answer.type)}" data-testid="${testId}">
                                ${escapeHtml(answer.label)}
                            </button>
                        `;
                        hasAnswerButtons = true;
                    }
                });
                questionHtml += '</div>';
            } else {
                // DEFENSIVE: Log warning if next_question exists but has no answer options
                console.warn('[DEFENSIVE] Question returned without answer options');
                console.warn('[DEFENSIVE] next_question object:', nq);
                questionHtml += '<p class="report-text" style="color: var(--error-color); font-weight: 500;">⚠ Question returned without answer options. This is a backend issue.</p>';
            }
        }

        if (questionHtml && hasAnswerButtons) {
            // Only attach handlers if we actually created button elements
            resultsElements.nextQuestion.innerHTML = questionHtml;
            attachAnswerButtonListeners();
            console.log('✓ Next Question displayed with answer buttons');
        } else if (questionHtml) {
            // Display warning message without trying to attach handlers
            resultsElements.nextQuestion.innerHTML = questionHtml;
            console.log('⚠ Next Question displayed but no answer buttons found');
        } else {
            resultsElements.nextQuestion.innerHTML = '<p class="empty-state">Workflow complete. Review results below.</p>';
        }
    } catch (e) {
        console.error('Error displaying next question:', e);
        resultsElements.nextQuestion.innerHTML = '<p class="empty-state">Error displaying question</p>';
    }

    // SYNDROMES
    try {
        let syndromesHtml = '';

        if (data.syndromes && Array.isArray(data.syndromes) && data.syndromes.length > 0) {
            syndromesHtml = data.syndromes
                .map(syndrome => {
                    if (!syndrome) return '';
                    if (typeof syndrome === 'string') {
                        return `<div class="syndrome-item"><div class="syndrome-name">✓ ${escapeHtml(syndrome)}</div></div>`;
                    } else if (typeof syndrome === 'object') {
                        const name = syndrome.name || String(syndrome);
                        return `<div class="syndrome-item"><div class="syndrome-name">✓ ${escapeHtml(name)}</div></div>`;
                    }
                    return '';
                })
                .filter(html => html)
                .join('');
        }

        if (syndromesHtml) {
            resultsElements.syndromes.innerHTML = syndromesHtml;
            console.log('Syndromes displayed');
        } else {
            resultsElements.syndromes.innerHTML = '<p class="empty-state">No syndromes yet</p>';
        }
    } catch (e) {
        console.error('Error displaying syndromes:', e);
        resultsElements.syndromes.innerHTML = '<p class="empty-state">Error</p>';
    }

    // DIFFERENTIAL DIAGNOSIS
    try {
        let differentialHtml = '';

        if (data.differential && typeof data.differential === 'object') {
            const diff = data.differential;

            if (diff.primary_candidate) {
                differentialHtml += `
                    <div class="differential-item" style="border-left-color: var(--success); background-color: rgba(95, 223, 100, 0.1);">
                        <strong style="color: var(--success);">🎯 ${escapeHtml(diff.primary_candidate)}</strong>
                    </div>
                `;
            }

            if (diff.alternative_candidates && Array.isArray(diff.alternative_candidates)) {
                diff.alternative_candidates.forEach(alt => {
                    if (alt) {
                        differentialHtml += `
                            <div class="differential-item">
                                <strong>• ${escapeHtml(alt)}</strong>
                            </div>
                        `;
                    }
                });
            }
        }

        if (differentialHtml) {
            resultsElements.differential.innerHTML = differentialHtml;
            console.log('Differential displayed');
        } else {
            resultsElements.differential.innerHTML = '<p class="empty-state">No differential yet</p>';
        }
    } catch (e) {
        console.error('Error displaying differential:', e);
        resultsElements.differential.innerHTML = '<p class="empty-state">Error</p>';
    }

    console.log('[LIFECYCLE] displayResults END');
    console.log('[LIFECYCLE] state.lastResponse AFTER display:', !!state.lastResponse);
    console.log('displayResults completed');
}

function displayError(message) {
    const errorHtml = `<p style="color: var(--error);">❌ Error: ${escapeHtml(message)}</p>`;
    resultsElements.nextQuestion.innerHTML = errorHtml;
}

function clearResults() {
    setHTML('nextQuestion', '<p class="empty-state">👈 Select a starting pattern to begin</p>');
    setHTML('syndromes', '<p class="empty-state">No syndromes detected</p>');
    setHTML('differential', '<p class="empty-state">No alternatives suggested</p>');
    setHTML('findingsSummary', '<p class="empty-state">No findings</p>');
    setHTML('syndromesSummary', '<p class="empty-state">No syndromes</p>');
    setHTML('differentialSummary', '<p class="empty-state">No differential</p>');
}

function hideAnalysisComplete() {
    hideElement('analysisCompleteSection');
    showElement('questionSection');
    if (resultsSummary) resultsSummary.style.display = 'grid';
}

function displayMinimalResults(data) {
    // Display syndromes and differential below the analysis complete section
    const syndromes = data.syndromes || [];
    const diff = data.differential || {};

    // Syndromes
    if (Array.isArray(syndromes) && syndromes.length > 0) {
        resultsElements.syndromes.innerHTML = syndromes
            .map(s => {
                if (typeof s === 'string') {
                    return `<div class="syndrome-item"><div class="syndrome-name">✓ ${escapeHtml(s)}</div></div>`;
                } else if (typeof s === 'object') {
                    const name = s.name || String(s);
                    return `<div class="syndrome-item"><div class="syndrome-name">✓ ${escapeHtml(name)}</div></div>`;
                }
                return '';
            })
            .filter(html => html)
            .join('');
    } else {
        resultsElements.syndromes.innerHTML = '<p class="empty-state">No syndromes detected</p>';
    }

    // Differential
    if (diff.primary_candidate) {
        let diffHtml = `
            <div class="differential-item" style="border-left-color: var(--success); background-color: rgba(95, 223, 100, 0.1);">
                <strong style="color: var(--success);">🎯 ${escapeHtml(diff.primary_candidate)}</strong>
            </div>
        `;
        if (diff.alternative_candidates && Array.isArray(diff.alternative_candidates)) {
            diff.alternative_candidates.forEach(alt => {
                if (alt) {
                    diffHtml += `
                        <div class="differential-item">
                            <strong>• ${escapeHtml(alt)}</strong>
                        </div>
                    `;
                }
            });
        }
        resultsElements.differential.innerHTML = diffHtml;
    } else {
        resultsElements.differential.innerHTML = '<p class="empty-state">Insufficient data for differential</p>';
    }
}

function showAnalysisComplete(data) {
    showElement('analysisCompleteSection');
    hideElement('questionSection');
    if (resultsSummary) resultsSummary.style.display = 'grid';

    // Build findings summary
    const findings = Array.from(state.selectedFindings).sort();
    if (findings.length > 0) {
        setHTML('findingsSummary', findings
            .map(f => `<div class="summary-item">• ${formatFindingName(f)}</div>`)
            .join(''));
    } else {
        setHTML('findingsSummary', '<p class="empty-state">No findings selected</p>');
    }

    // Build syndromes summary
    const syndromes = data.syndromes || [];
    if (Array.isArray(syndromes) && syndromes.length > 0) {
        setHTML('syndromesSummary', syndromes
            .map(s => `<div class="summary-item">• ${typeof s === 'string' ? s : s.name || 'Unknown'}</div>`)
            .join(''));
    } else {
        setHTML('syndromesSummary', '<p class="empty-state">No syndromes detected</p>');
    }

    // Build differential summary
    const diff = data.differential || {};
    if (diff.primary_candidate) {
        setHTML('differentialSummary', `
            <div class="summary-item"><strong>🎯 Primary: ${diff.primary_candidate}</strong></div>
            ${diff.alternative_candidates && diff.alternative_candidates.length > 0
                ? diff.alternative_candidates
                    .map(a => `<div class="summary-item">• ${a}</div>`)
                    .join('')
                : ''}
        `);
    } else if (syndromes.length > 0) {
        setHTML('differentialSummary', '<p class="empty-state">Insufficient data for differential, but syndromes identified</p>');
    } else {
        setHTML('differentialSummary', '<p class="empty-state">Insufficient data for differential diagnosis</p>');
    }

    // SPRINT 4: Add multi-finding navigation buttons
    console.log('[SPRINT 4] showAnalysisComplete: Adding multi-finding navigation');

    // Ensure the Add Another Finding button in HTML is visible and clickable
    const existingAddAnotherBtn = document.getElementById('addAnotherFindingBtn');
    if (existingAddAnotherBtn) {
        existingAddAnotherBtn.style.display = 'block';
        existingAddAnotherBtn.style.opacity = '1';
        existingAddAnotherBtn.style.pointerEvents = 'auto';
        existingAddAnotherBtn.disabled = false;
        existingAddAnotherBtn.style.zIndex = '10';

        // Ensure click handler is attached
        existingAddAnotherBtn.removeEventListener('click', addAnotherFinding);
        existingAddAnotherBtn.addEventListener('click', addAnotherFinding);

        console.log('[SPRINT 4] ✓ Add Another Finding button enabled');
    }

    // Also ensure Mark Complete button is visible
    const existingMarkCompleteBtn = document.getElementById('markCompleteBtn');
    if (existingMarkCompleteBtn) {
        existingMarkCompleteBtn.style.display = 'block';
        existingMarkCompleteBtn.style.opacity = '1';
        existingMarkCompleteBtn.style.pointerEvents = 'auto';
        existingMarkCompleteBtn.disabled = false;
        existingMarkCompleteBtn.style.zIndex = '10';

        // Ensure click handler is attached
        existingMarkCompleteBtn.removeEventListener('click', () => {});
        existingMarkCompleteBtn.addEventListener('click', () => {
            console.log('[SPRINT 4] Mark Complete: Workflow finished');
            updateStatus('✓ Workflow complete. Report ready.', 'success');
        });

        console.log('[SPRINT 4] ✓ Mark Complete button enabled');
    }

    // Create action buttons container as backup (if they don't exist in HTML)
    const actionButtonsHtml = `
        <div style="margin-top: 20px; padding-top: 20px; border-top: 1px solid var(--border-color); display: flex; gap: 10px; flex-wrap: wrap; justify-content: center;">
            <button id="addAnotherFindingBtn" class="btn" style="background-color: var(--primary); color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: 500; display: block; opacity: 1; z-index: 10;">
                + Add Another Finding
            </button>
            <button id="markCompleteBtn" class="btn" style="background-color: var(--success); color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: 500; display: block; opacity: 1; z-index: 10;">
                ✓ Mark Complete
            </button>
        </div>
    `;

    // Append to results summary if not already present
    if (resultsSummary && !existingAddAnotherBtn) {
        resultsSummary.innerHTML += actionButtonsHtml;

        // Attach event listeners to backup buttons
        const addAnotherBtn = document.getElementById('addAnotherFindingBtn');
        const markCompleteBtn = document.getElementById('markCompleteBtn');

        if (addAnotherBtn) {
            addAnotherBtn.addEventListener('click', addAnotherFinding);
        }

        if (markCompleteBtn) {
            markCompleteBtn.addEventListener('click', () => {
                console.log('[SPRINT 4] Mark Complete: Workflow finished');
                updateStatus('✓ Workflow complete. Report ready.', 'success');
            });
        }
    }
}

// Mark current finding as complete and ready for report generation
function markFindingComplete() {
    console.log('[LIFECYCLE] markFindingComplete CALLED');
    console.log('[LIFECYCLE] state.lastResponse at mark complete:', !!state.lastResponse);
    console.log('[Complete] User marked finding as complete');

    // CRITICAL: Hide the completion card overlay that blocks clicks
    const overlay = document.querySelector('.completion-card-overlay');
    if (overlay) {
        overlay.style.display = 'none';
        console.log('[Complete] Completion card overlay hidden');
    }

    // Hide the completion card itself
    const completionCard = document.querySelector('[data-testid="completion-card"]');
    if (completionCard) {
        completionCard.style.display = 'none';
        console.log('[Complete] Completion card hidden');
    }

    // Hide the results summary to clean up UI
    hideElement('resultsSummary');

    // Ensure Generate Report button is visible and enabled
    if (generateReportBtn) {
        generateReportBtn.disabled = false;
        generateReportBtn.style.display = 'block';
        generateReportBtn.style.zIndex = '1000';  // Ensure it's clickable
        console.log('[Complete] Generate Report button enabled');
    }

    // Show a completion message
    const analysisSection = document.getElementById('analysisCompleteSection');
    if (analysisSection) {
        const messageDiv = document.createElement('div');
        messageDiv.style.textAlign = 'center';
        messageDiv.style.padding = '20px';
        messageDiv.style.backgroundColor = 'rgba(76, 175, 80, 0.1)';
        messageDiv.style.borderRadius = '4px';
        messageDiv.style.marginBottom = '20px';
        messageDiv.innerHTML = '<p style="margin: 0; color: var(--success); font-weight: 500;">✓ Finding marked complete. Ready to generate report.</p>';
        analysisSection.insertBefore(messageDiv, analysisSection.firstChild);
    }
}

// SPRINT 4: Add another finding WITHOUT resetting workflow
function addAnotherFinding() {
    console.log('\n[SPRINT 4] addAnotherFinding: START');
    console.log('[SPRINT 4] structuredFindings.length BEFORE:', state.structuredFindings.length);
    console.log('[SPRINT 4] structuredFindings:', state.structuredFindings);

    // CRITICAL: Do NOT call resetWorkflow() - that would destroy existing findings
    // Instead: preserve structuredFindings, clear only selection for new finding

    // Step 1: Preserve current structuredFindings array
    console.log('[SPRINT 4] ✓ Preserving structuredFindings array (NOT calling resetWorkflow)');

    // Step 2: Clear selections for NEW finding (not for existing ones)
    state.selectedLocation = null;
    state.selectedPattern = null;
    state.locationContext = null;
    state.structuredFinding = null;
    state.selectedFindings.clear();
    state.currentQuestion = null;
    state.locationResponse = null;

    // Step 3: Generate new finding ID
    state.findingCounter++;
    state.activeFindingId = `finding_${state.findingCounter}`;
    console.log('[SPRINT 4] ✓ New finding ID:', state.activeFindingId);
    updateDebugInfo();  // Update debug info for E2E tests

    // Step 4: Update UI - hide analysis complete, show location selection
    hideAnalysisComplete();
    clearResults();
    updateFindingsLog();

    // Step 5: Show location selection and pattern sections
    locationChipSection.style.display = 'none';
    patternSelectionSection.style.display = 'none';

    // Clear pattern button selection
    patternOptionBtns.forEach(btn => btn.classList.remove('selected'));

    // Enable pattern buttons
    updatePatternButtonState();

    // Reset lung map for new selection
    if (lungMap) {
        lungMap.clearSelection();
    }

    // Step 6: Log verification (this proves no reset occurred)
    console.log('[SPRINT 4] ✓ NEW FINDING ADDED - NO WORKFLOW RESET');
    console.log('[SPRINT 4] structuredFindings.length AFTER:', state.structuredFindings.length);
    console.log('[SPRINT 4] Existing findings preserved:', state.structuredFindings);
    console.log('[SPRINT 4] Ready to select location for new finding...\n');

    updateStatus('✓ Ready to add another finding. Select location.', 'success');
}

function showReportModal(data) {
    const report = data.report || {};

    // CRITICAL FIX: Build findings from ALL structured_findings, not just state.selectedFindings
    // state.selectedFindings only contains LAST track because it gets cleared when "Add Another Finding" is clicked
    const allFindings = new Set();

    if (state.structuredFindings && state.structuredFindings.length > 0) {
        // Collect findings from all structured findings (all tracks)
        for (const sf of state.structuredFindings) {
            if (sf.pattern) {
                allFindings.add(sf.pattern);
            }
            // Also add characteristics that are marked as 'present'
            if (sf.characteristics) {
                for (const [feature, charData] of Object.entries(sf.characteristics)) {
                    if (typeof charData === 'object' && charData.status === 'present') {
                        allFindings.add(feature);
                    }
                }
            }
        }
    } else {
        // Fallback to state.selectedFindings if no structured findings
        state.selectedFindings.forEach(f => allFindings.add(f));
    }

    const findings = Array.from(allFindings).sort();

    console.log('[MULTITRACK FIX] Report modal findings from structured_findings:', findings);

    let reportHtml = '';

    // Title with findings count
    reportHtml += `<div style="text-align: center; margin-bottom: 20px; padding-bottom: 12px; border-bottom: 2px solid var(--border-color);">
        <h3 style="margin: 0 0 8px 0; color: var(--text-primary);">КТ-Протокол ОГК</h3>
        <p style="margin: 0; font-size: 12px; color: var(--text-secondary);">Дата: ${new Date().toLocaleDateString('ru-RU')}</p>
    </div>`;

    // Findings summary
    if (findings.length > 0) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">Выявленные находки</div>
                <p class="report-text">${findings.map(f => formatFindingName(f)).join(', ')}</p>
            </div>
        `;
    }

    // Description
    if (report.description) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">📋 Описание</div>
                <p class="report-text">${escapeHtml(report.description)}</p>
            </div>
        `;
    } else {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">📋 Описание</div>
                <p class="report-text">[Структура КТ в пределах нормы]</p>
            </div>
        `;
    }

    // Differential diagnosis
    if (report.differential_diagnosis) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">🔄 Дифференциальный ряд</div>
                <p class="report-text">${escapeHtml(report.differential_diagnosis)}</p>
            </div>
        `;
    } else if (data.differential && data.differential.primary_candidate) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">🔄 Дифференциальный ряд</div>
                <p class="report-text">Первичный кандидат: ${escapeHtml(data.differential.primary_candidate)}</p>
            </div>
        `;
    }

    // Impression
    if (report.impression) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">💡 Заключение</div>
                <p class="report-text">${escapeHtml(report.impression)}</p>
            </div>
        `;
    }

    // Justification
    if (report.diagnostic_justification) {
        reportHtml += `
            <div class="report-section">
                <div class="report-section-title">📝 Обоснование</div>
                <p class="report-text" style="font-size: 12px; opacity: 0.9;">${escapeHtml(report.diagnostic_justification)}</p>
            </div>
        `;
    }

    // Multi-track independence statement (if applicable)
    if (report.multi_track_statement) {
        reportHtml += `
            <div class="report-section" style="border-left: 3px solid #4a90e2;">
                <div class="report-section-title">🔀 Многоочаговые процессы</div>
                <p class="report-text" style="font-size: 12px; font-style: italic;">${escapeHtml(report.multi_track_statement)}</p>
            </div>
        `;
    }

    // Clear any existing placeholder and set new content
    const reportContentEl = document.getElementById('reportContent');
    if (reportContentEl) {
        reportContentEl.innerHTML = '';  // Clear first
        reportContentEl.innerHTML = reportHtml;  // Then populate
        console.log('[Report Modal] Content populated:', reportHtml.length, 'chars');
    }

    setElementDisplay('reportModal', 'flex');

    // Ensure placeholder is removed
    const placeholders = document.querySelectorAll('.empty-state');
    placeholders.forEach(p => p.style.display = 'none');
}

// ===================================
// Answer Button Handler
// ===================================

// SPRINT 5: Get active finding from structured findings
function getActiveFinding() {
    if (!state.activeFindingId || !state.structuredFindings || state.structuredFindings.length === 0) {
        console.warn('[SPRINT 5] No active finding available');
        return null;
    }

    const activeFinding = state.structuredFindings.find(f => f.id === state.activeFindingId);
    if (!activeFinding) {
        console.warn('[SPRINT 5] Active finding ID not found in structuredFindings:', state.activeFindingId);
    }
    return activeFinding;
}

// SPRINT 5: Store answer in active finding's characteristics
function storeAnswerInActiveFinding(targetFeature, answerValue, answerType) {
    const activeFinding = getActiveFinding();
    if (!activeFinding) {
        console.warn('[SPRINT 5] Cannot store answer: no active finding');
        return false;
    }

    // Initialize characteristics if missing
    if (!activeFinding.characteristics) {
        activeFinding.characteristics = {};
    }

    // Determine presence/absence based on answerType
    let presence = 'unknown';
    if (answerType === 'positive' || answerValue === 'yes') {
        presence = 'present';
    } else if (answerType === 'negative' || answerValue === 'no') {
        presence = 'absent';
    } else if (answerType === 'uncertain') {
        presence = 'uncertain';
    }

    // Store in characteristics
    activeFinding.characteristics[targetFeature] = {
        status: presence,
        value: answerValue,
        source: 'user_input'
    };

    console.log('[SPRINT 5] Answer stored in active finding:');
    console.log('  findingId:', activeFinding.id);
    console.log('  pattern:', activeFinding.pattern);
    console.log('  feature:', targetFeature);
    console.log('  value:', answerValue);
    console.log('  presence:', presence);
    console.log('  characteristics:', activeFinding.characteristics);

    return true;
}

function attachAnswerButtonListeners() {
    const answerButtons = document.querySelectorAll('.answer-btn');
    answerButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const answerValue = btn.dataset.answerValue;
            const answerType = btn.dataset.answerType;

            if (!answerValue) return;

            console.log(`Answer selected: ${answerValue} (type: ${answerType})`);

            // Handle location question answers
            if (answerType === 'location') {
                // Extract location field from current question's target_feature
                // Format: location_<field> e.g., location_laterality
                const currentQuestion = state.currentQuestion;
                if (!currentQuestion || !currentQuestion.target_feature) {
                    console.warn('No current question available for location answer');
                    return;
                }

                const targetFeature = currentQuestion.target_feature;
                const locationField = targetFeature.replace('location_', '');

                console.log(`Location question: field=${locationField}, value=${answerValue}`);

                // Store location response for next API call
                state.locationResponse = {
                    location_field: locationField,
                    value: answerValue
                };

                console.log('Location response stored:', state.locationResponse);

                updateFindingsLog();

                // Auto-trigger analysis with location response
                setTimeout(() => analyzeFindings(), 100);
                return;
            }

            // SPRINT 5: Get target feature from current question
            const currentQuestion = state.currentQuestion;
            const targetFeature = currentQuestion?.target_feature || answerValue;

            // SPRINT 5: DEBUG - Log active finding isolation
            const activeFinding = getActiveFinding();
            console.log('\n[SPRINT 5] ANSWER HANDLER ========== ACTIVE FINDING ISOLATION ==========');
            console.log(`activeF indingId: ${state.activeFindingId}`);
            console.log(`activeFinding.pattern: ${activeFinding?.pattern}`);
            console.log(`targetFeature: ${targetFeature}`);
            console.log(`answerValue: ${answerValue}`);
            console.log(`answerType: ${answerType}`);

            // SPRINT 5: Store answer in ACTIVE FINDING ONLY (not global)
            // This prevents cross-track contamination
            const stored = storeAnswerInActiveFinding(targetFeature, answerValue, answerType);

            if (!stored) {
                console.error('[SPRINT 5] Failed to store answer in active finding');
                return;
            }

            // BACKWARD COMPATIBILITY: Also update global selectedFindings for API payload
            // (This is only for payload structure, clinical logic uses active finding)
            if (answerType === 'positive') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'negative') {
                const parentFeature = answerValue.startsWith('no_')
                    ? answerValue.substring(3)
                    : answerValue;

                if (state.selectedFindings.has(parentFeature)) {
                    state.selectedFindings.delete(parentFeature);
                }

                const findingsToRemove = [];
                for (const finding of state.selectedFindings) {
                    if (finding.startsWith(parentFeature + '_')) {
                        findingsToRemove.push(finding);
                    }
                }
                findingsToRemove.forEach(f => state.selectedFindings.delete(f));
                state.selectedFindings.add(answerValue);

            } else if (answerType === 'uncertain') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'characteristic') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'discriminating') {
                state.selectedFindings.add(answerValue);
            }

            console.log('[SPRINT 5] ANSWER HANDLER ========== COMPLETE ==========\n');
            console.log('=============================================\n');

            updateFindingsLog();

            // Auto-trigger analysis
            setTimeout(() => analyzeFindings(), 100);
        });
    });
}

// ===================================
// Status Bar
// ===================================

function updateStatus(message, type = 'success') {
    statusText.textContent = message;
    if (state.workflowActive) {
        statusText.textContent += ' (Guided mode active)';
    }
    statusIndicator.className = 'status-indicator';

    if (type === 'loading') {
        statusIndicator.classList.add('loading');
    } else if (type === 'error') {
        statusIndicator.classList.add('error');
    }
}

// SPRINT 6: Update debug info for E2E tests
function updateDebugInfo() {
    const activeFindingEl = document.querySelector('[data-testid="active-finding-id"]');
    const structuredFindingsCountEl = document.querySelector('[data-testid="structured-findings-count"]');

    if (activeFindingEl) {
        activeFindingEl.textContent = state.activeFindingId || 'none';
    }
    if (structuredFindingsCountEl) {
        structuredFindingsCountEl.textContent = String(state.structuredFindings.length);
    }
}

// ===================================
// Utilities
// ===================================

// ===================================
// Safe DOM Helpers
// ===================================

function setHTML(id, html) {
    const el = document.getElementById(id);
    if (el) {
        el.innerHTML = html;
    } else {
        console.warn(`Missing element #${id}`);
    }
}

function setElementDisplay(id, display) {
    const el = document.getElementById(id);
    if (el) {
        el.style.display = display;
    } else {
        console.warn(`Missing element #${id}`);
    }
}

function showElement(id) {
    setElementDisplay(id, 'block');
}

function hideElement(id) {
    setElementDisplay(id, 'none');
}

function escapeHtml(text) {
    if (typeof text !== 'string') {
        text = String(text || '');
    }
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// ===================================
// Initialization
// ===================================

function init() {
    console.log('[INITIALIZATION] Starting app initialization...');

    // Query buttons NOW that DOM is ready
    quickStartBtns = document.querySelectorAll('.quick-start-btn');
    patternOptionBtns = document.querySelectorAll('.pattern-option-btn');

    console.log(`[INITIALIZATION] Found ${quickStartBtns.length} quick-start buttons`);
    console.log(`[INITIALIZATION] Found ${patternOptionBtns.length} pattern option buttons`);

    // Set up button handlers
    setupQuickStartButtonHandlers();
    setupPatternButtonHandlers();
    setupDistributionButtonHandlers();  // NEW: Setup distribution selection handlers

    initializeTheme();
    updateFindingsLog();
    clearResults();
    updateStatus('Ready - Select a starting pattern', 'success');

    console.log('OGK CT Expert Navigator - Guided Workflow loaded');
    console.log(`API Base URL: ${API_BASE_URL}`);
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
