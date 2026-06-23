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
    locationResponse: null  // Current location answer being sent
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

// Quick start buttons
const quickStartBtns = document.querySelectorAll('.quick-start-btn');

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

console.log('=== DOM ELEMENTS INITIALIZED ===');
console.log('Findings log:', findingsLog ? 'YES' : 'NO');
console.log('Quick start buttons:', quickStartBtns.length);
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
// Guided Workflow: Starting Pattern
// ===================================

quickStartBtns.forEach(btn => {
    btn.addEventListener('click', () => {
        const finding = btn.dataset.finding;
        console.log(`Starting workflow with: ${finding}`);

        state.selectedFindings.clear();
        state.selectedFindings.add(finding);
        state.workflowActive = true;

        updateFindingsLog();
        updateStatus('Analyzing...', 'loading');

        analyzeFindings();
    });
});

resetBtn.addEventListener('click', () => {
    state.selectedFindings.clear();
    state.workflowActive = false;
    state.currentQuestion = null;
    state.registryState = null;
    state.locationState = null;
    state.locationResponse = null;
    updateFindingsLog();
    clearResults();
    hideAnalysisComplete();
    updateStatus('Workflow reset', 'success');
    generateReportBtn.disabled = true;
    console.log('Workflow reset');
});

debugAnalyzeBtn.addEventListener('click', () => {
    analyzeFindings();
});

if (generateReportBtn) {
    generateReportBtn.addEventListener('click', () => {
        if (state.lastResponse) {
            showReportModal(state.lastResponse);
        }
    });
}

if (generateReportFromCompleteBtn) {
    generateReportFromCompleteBtn.addEventListener('click', () => {
        if (state.lastResponse) {
            showReportModal(state.lastResponse);
        }
    });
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
    return finding
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
}

// ===================================
// API Communication
// ===================================

async function analyzeFindings() {
    if (state.selectedFindings.size === 0 || state.isLoading) {
        return;
    }

    state.isLoading = true;
    updateStatus('Analyzing...', 'loading');

    try {
        const findings = Array.from(state.selectedFindings).sort();

        // Log findings before sending to API
        console.log('Selected findings sent to API:', findings);
        console.log('Location state:', state.locationState);
        console.log('Location response:', state.locationResponse);

        // Build request payload
        const requestPayload = {
            findings: findings
        };

        // Add registry state if available
        if (state.registryState) {
            requestPayload.registry_state = state.registryState;
        }

        // Add location state if available
        if (state.locationState) {
            requestPayload.location_state = state.locationState;
        }

        // Add location response if available
        if (state.locationResponse) {
            requestPayload.location_response = state.locationResponse;
            // Clear location response after sending
            state.locationResponse = null;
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
        state.lastResponse = data;

        // Update registry and location state from response
        if (data.registry_state) {
            state.registryState = data.registry_state.facts;
        }
        if (data.location_state) {
            state.locationState = data.location_state;
        }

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
    console.log('displayResults called with:', data);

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
                               (data.next_question && !data.next_question.question);

    if (isWorkflowComplete) {
        hideAnalysisComplete();
        showAnalysisComplete(data);
        updateStatus('✓ Анализ завершён. Можно сформировать протокол.', 'success');
        console.log('Workflow complete - showing analysis complete section');
        // Display minimal results below
        displayMinimalResults(data);
        return;
    }

    // NEXT QUESTION
    try {
        let questionHtml = '';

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
                        questionHtml += `
                            <button class="answer-btn ${typeClass}" data-answer-value="${escapeHtml(answer.value)}" data-answer-type="${escapeHtml(answer.type)}">
                                ${escapeHtml(answer.label)}
                            </button>
                        `;
                    }
                });
                questionHtml += '</div>';
            }
        }

        if (questionHtml) {
            resultsElements.nextQuestion.innerHTML = questionHtml;
            attachAnswerButtonListeners();
            console.log('Next Question displayed');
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
}

function showReportModal(data) {
    const report = data.report || {};
    const findings = Array.from(state.selectedFindings).sort();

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

    setHTML('reportContent', reportHtml);
    setElementDisplay('reportModal', 'flex');
}

// ===================================
// Answer Button Handler
// ===================================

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

            // Handle non-location answers (original logic)
            if (answerType === 'positive') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'negative') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'uncertain') {
                state.selectedFindings.add(answerValue);
            } else if (answerType === 'characteristic') {
                // For characteristic answers, only add the answer value (characteristic feature)
                // Do NOT add target_feature - those are internal question IDs only
                // The backend handles pattern state tracking
                state.selectedFindings.add(answerValue);
                console.log(`  Added characteristic finding: ${answerValue}`);
            } else if (answerType === 'discriminating') {
                // Discriminating findings are answers to differential diagnosis questions
                // Add to findings so they're tracked and won't be asked again
                state.selectedFindings.add(answerValue);
                console.log(`  Added discriminating finding: ${answerValue}`);
            } else {
                console.warn(`Unknown answer type: ${answerType}`);
                return;
            }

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
