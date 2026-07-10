/**
 * Graph Results Panel
 *
 * Displays graph reasoning state (diagnoses and next questions)
 * Pure graph readout - no medical interpretation
 */

class GraphResultsPanel {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.html = '';
        this.state = null;
        this.devMode = false;

        if (!this.container) {
            console.error(`GraphResultsPanel: Container ${containerId} not found`);
            return;
        }

        this.render();
    }

    setState(state, devMode = false) {
        this.state = state;
        this.devMode = devMode;
        this.render();
    }

    render() {
        if (!this.state) {
            this.container.innerHTML = '<p class="empty-state">Waiting for graph analysis...</p>';
            return;
        }

        const diagnoses = this.state.diagnoses || [];
        const questions = this.state.next_questions || [];

        let html = '<div class="graph-results">';

        // ===== DIAGNOSES SECTION =====
        html += '<section class="diagnoses-section">';
        html += '<h3>Active Hypotheses</h3>';

        if (diagnoses.length > 0) {
            html += '<div class="diagnoses-list">';

            // Show top 3 diagnoses
            for (let i = 0; i < Math.min(3, diagnoses.length); i++) {
                const diag = diagnoses[i];
                const barWidth = (diag.activation * 100).toFixed(1);
                const activationColor = this.getActivationColor(diag.activation);

                html += `
                    <div class="diagnosis-item" data-testid="diagnosis-${diag.diagnosis_id}">
                        <div class="diagnosis-header">
                            <span class="diagnosis-rank">${diag.rank}</span>
                            <span class="diagnosis-name">${this.formatDiagnosisName(diag.diagnosis_id)}</span>
                            <span class="diagnosis-value" style="color: ${activationColor}">
                                ${diag.activation.toFixed(3)}
                            </span>
                        </div>
                        <div class="diagnosis-bar">
                            <div class="diagnosis-bar-fill"
                                 style="width: ${barWidth}%; background-color: ${activationColor};"
                                 title="Activation: ${diag.activation.toFixed(3)}"></div>
                        </div>
                        <div class="diagnosis-details">
                            <span class="path-count">
                                ✓ ${diag.supporting_paths} supporting
                            </span>
                            <span class="path-count">
                                ⊣ ${diag.opposing_paths} opposing
                            </span>
                        </div>
                    </div>
                `;
            }

            html += '</div>';
        } else {
            html += '<p class="empty-state">No diagnoses yet</p>';
        }

        html += '</section>';

        // ===== NEXT QUESTION SECTION =====
        html += '<section class="questions-section">';
        html += '<h3>Next Question</h3>';

        if (questions.length > 0) {
            const q = questions[0];
            html += `
                <div class="question-card" data-testid="next-question">
                    <p class="question-text">${this.formatQuestionText(q.question_id)}</p>
                    <div class="question-buttons">
                        <button class="answer-btn yes-btn"
                                data-question="${q.question_id}"
                                data-answer="YES"
                                onclick="handleAnswerClick(this)">
                            YES
                        </button>
                        <button class="answer-btn no-btn"
                                data-question="${q.question_id}"
                                data-answer="NO"
                                onclick="handleAnswerClick(this)">
                            NO
                        </button>
                        <button class="answer-btn uncertain-btn"
                                data-question="${q.question_id}"
                                data-answer="UNCERTAIN"
                                onclick="handleAnswerClick(this)">
                            UNCERTAIN
                        </button>
                    </div>
                    <button class="why-btn"
                            data-question="${q.question_id}"
                            onclick="handleWhyClick(this)"
                            title="Show why this question was selected">
                        Why?
                    </button>
                </div>
            `;
        } else {
            html += '<p class="empty-state">No unanswered questions</p>';
        }

        html += '</section>';

        // ===== DEV MODE DEBUG INFO =====
        if (this.devMode) {
            html += '<section class="dev-debug-section">';
            html += '<h4>🔧 Debug Info</h4>';
            html += `
                <div class="debug-grid">
                    <div>Ticks: ${this.state.tick_count}</div>
                    <div>Diagnoses: ${diagnoses.length}</div>
                    <div>Questions: ${questions.length}</div>
                </div>
            `;
            html += '</section>';
        }

        html += '</div>';

        this.container.innerHTML = html;
    }

    formatDiagnosisName(id) {
        // Convert snake_case to Title Case
        return id.split('_')
            .map(word => word.charAt(0).toUpperCase() + word.slice(1))
            .join(' ');
    }

    formatQuestionText(id) {
        // Map discriminator IDs to clinical questions
        const questionMap = {
            'air_bronchogram': 'Is air bronchogram present?',
            'reverse_halo': 'Is there a reverse halo sign?',
            'cavitation': 'Is there cavitation?',
            'pleural_effusion': 'Is pleural effusion present?',
            'volume_loss': 'Is there volume loss?',
            'wedge_shaped_distribution': 'Is the distribution wedge-shaped?',
            'crazy_paving': 'Is there crazy paving pattern?',
            'air_trapping': 'Is air trapping present?',
            'mosaic_attenuation': 'Is mosaic attenuation visible?',
            'centrilobular_nodules': 'Are there centrilobular nodules?',
            'subpleural_sparing': 'Is there subpleural sparing?',
            'cardiomegaly': 'Is there cardiomegaly?',
            'peripheral_distribution': 'Is the distribution peripheral?'
        };

        return questionMap[id] || `Is ${this.formatDiagnosisName(id)} present?`;
    }

    getActivationColor(activation) {
        // Green (high) to red (low)
        if (activation < 0.2) return '#999';      // Gray (inactive)
        if (activation < 0.4) return '#ff9999';   // Red
        if (activation < 0.6) return '#ffcc99';   // Orange
        if (activation < 0.8) return '#99cc99';   // Yellow-green
        return '#66cc66';                          // Green
    }

    clear() {
        this.state = null;
        this.container.innerHTML = '';
    }
}


// ===== Global Handler Functions =====

async function handleAnswerClick(button) {
    const questionId = button.getAttribute('data-question');
    const answer = button.getAttribute('data-answer');

    console.log(`[GRAPH RESULTS] Answer: ${questionId} = ${answer}`);

    // Disable all buttons while processing
    document.querySelectorAll('.answer-btn').forEach(btn => btn.disabled = true);

    try {
        const response = await fetch('http://localhost:8000/api/graph/answer-question', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                discriminator_id: questionId,
                answer: answer
            })
        });

        if (!response.ok) throw new Error(`API error: ${response.status}`);

        const data = await response.json();

        if (data.status === 'success') {
            // Update results panel
            if (window.graphResultsPanel) {
                window.graphResultsPanel.setState(data.state.state, window.devMode);
            }

            console.log(`[GRAPH RESULTS] Graph updated: ${data.ticks} ticks`);
        }
    } catch (error) {
        console.error('[GRAPH RESULTS] Error:', error);
        alert(`Error: ${error.message}`);
    } finally {
        // Re-enable buttons
        document.querySelectorAll('.answer-btn').forEach(btn => btn.disabled = false);
    }
}


async function handleWhyClick(button) {
    const questionId = button.getAttribute('data-question');

    console.log(`[GRAPH RESULTS] Why clicked for: ${questionId}`);

    try {
        const response = await fetch(`http://localhost:8000/api/graph/why/${questionId}`);

        if (!response.ok) throw new Error(`API error: ${response.status}`);

        const data = await response.json();

        if (data.status === 'success') {
            // Show explanation in alert or modal
            const explanation = data.explanation.message;
            const topDiags = data.top_active_diagnoses.join(', ');

            alert(`Why this question?

This question helps differentiate between:
${topDiags}

${explanation}`);
        }
    } catch (error) {
        console.error('[GRAPH RESULTS] Error:', error);
        alert(`Error: ${error.message}`);
    }
}


// ===== CSS Styles (add to styles.css) =====
/*

.graph-results {
    display: flex;
    flex-direction: column;
    gap: 24px;
    padding: 16px;
    background: var(--bg-secondary);
    border-radius: 8px;
}

.diagnoses-section, .questions-section, .dev-debug-section {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.diagnoses-section h3, .questions-section h3, .dev-debug-section h4 {
    margin: 0;
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.diagnoses-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
}

.diagnosis-item {
    padding: 12px;
    background: var(--bg-primary);
    border-radius: 6px;
    border-left: 3px solid #666;
}

.diagnosis-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    font-size: 13px;
}

.diagnosis-rank {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: var(--accent);
    color: white;
    font-weight: bold;
    font-size: 11px;
}

.diagnosis-name {
    flex: 1;
    margin-left: 8px;
    font-weight: 500;
}

.diagnosis-value {
    font-weight: 600;
    font-size: 14px;
}

.diagnosis-bar {
    height: 6px;
    background: var(--bg-secondary);
    border-radius: 3px;
    overflow: hidden;
    margin-bottom: 8px;
}

.diagnosis-bar-fill {
    height: 100%;
    transition: width 0.3s ease;
}

.diagnosis-details {
    display: flex;
    gap: 16px;
    font-size: 11px;
    color: var(--text-secondary);
}

.path-count {
    display: flex;
    align-items: center;
    gap: 4px;
}

.question-card {
    padding: 16px;
    background: var(--bg-primary);
    border-radius: 6px;
    border: 2px solid var(--accent);
}

.question-text {
    margin: 0 0 12px 0;
    font-size: 14px;
    font-weight: 500;
    color: var(--text-primary);
}

.question-buttons {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
    margin-bottom: 12px;
}

.answer-btn {
    padding: 10px;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: var(--bg-secondary);
    color: var(--text-primary);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
}

.answer-btn:hover {
    background: var(--accent);
    color: white;
    border-color: var(--accent);
}

.answer-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

.yes-btn:hover {
    background: #66cc66;
    border-color: #66cc66;
}

.no-btn:hover {
    background: #ff6666;
    border-color: #ff6666;
}

.uncertain-btn:hover {
    background: #ffcc66;
    border-color: #ffcc66;
}

.why-btn {
    padding: 8px 12px;
    font-size: 11px;
    background: transparent;
    border: 1px dashed var(--border);
    color: var(--text-secondary);
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.2s ease;
}

.why-btn:hover {
    border-color: var(--accent);
    color: var(--accent);
}

.empty-state {
    padding: 16px;
    text-align: center;
    color: var(--text-secondary);
    font-size: 13px;
    font-style: italic;
}

.dev-debug-section {
    padding: 12px;
    background: rgba(100, 150, 200, 0.1);
    border-radius: 4px;
    border: 1px dashed #6496c8;
}

.debug-grid {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
    font-size: 11px;
    font-family: monospace;
    color: #6496c8;
}

*/
