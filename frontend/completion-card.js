/**
 * CompletionCard Component
 *
 * Displays when a finding is clinically sufficient.
 * Offers radiologist options: Complete, Continue, or Add Another Finding.
 *
 * UX Principle: "I already described this sufficiently" not "answer more questions"
 */

class CompletionCard {
  constructor(containerId = 'completionCardContainer') {
    this.containerId = containerId;
    this.isVisible = false;
  }

  /**
   * Show completion card with finding summary and confidence.
   *
   * @param {Object} data - Completion data
   *   - pattern: Finding pattern (honeycombing, ground_glass, etc)
   *   - location: {laterality, cranio_caudal, distribution} location context
   *   - confidence: 0.0-1.0 confidence score
   *   - questions_asked: number of questions asked
   *   - budget: maximum questions allowed
   *   - characteristics: {char_id: {status, value}} answered characteristics
   * @param {Function} onComplete - Callback when Complete clicked
   * @param {Function} onAddAnother - Callback when Add Another clicked
   * @param {Function} onContinue - Callback when Continue clicked
   */
  show(data, onComplete, onAddAnother, onContinue) {
    const container = document.getElementById(this.containerId);
    if (!container) {
      console.warn(`[CompletionCard] Container #${this.containerId} not found`);
      return;
    }

    const confidencePercent = Math.round((data.confidence || 0) * 100);
    const locationText = this.formatLocation(data.location);
    const characteristicsList = this.formatCharacteristics(data.characteristics);

    const html = `
      <div class="completion-card-overlay">
        <div class="completion-card" data-testid="completion-card">
          <!-- Header -->
          <div class="completion-card-header">
            <h2 class="completion-card-title" data-testid="completion-title">
              ✓ Finding Sufficiently Characterized
            </h2>
            <p class="completion-card-subtitle">Ready to complete or continue clarification</p>
          </div>

          <!-- Content -->
          <div class="completion-card-content">
            <!-- Finding Summary -->
            <div class="completion-summary" data-testid="completion-summary">
              <div class="summary-section">
                <span class="summary-label">Pattern:</span>
                <span class="summary-value" data-testid="completion-pattern">
                  ${this.formatPatternName(data.pattern)}
                </span>
              </div>

              <div class="summary-section">
                <span class="summary-label">Location:</span>
                <span class="summary-value" data-testid="completion-location">
                  ${locationText}
                </span>
              </div>

              <!-- Collected Characteristics -->
              <div class="summary-section">
                <span class="summary-label">Collected Features:</span>
                <div class="characteristics-list" data-testid="completion-features">
                  ${characteristicsList}
                </div>
              </div>
            </div>

            <!-- Confidence & Stats -->
            <div class="completion-stats">
              <div class="stat-item">
                <span class="stat-label">Confidence:</span>
                <span class="stat-value" data-testid="completion-confidence">
                  ${confidencePercent}%
                </span>
              </div>
              <div class="stat-item">
                <span class="stat-label">Questions Asked:</span>
                <span class="stat-value" data-testid="completion-questions">
                  ${data.questions_asked} / ${data.budget}
                </span>
              </div>
            </div>
          </div>

          <!-- Actions -->
          <div class="completion-actions">
            <button
              class="completion-btn completion-btn-primary"
              data-testid="completion-btn-complete"
              title="Mark this finding complete and move to next">
              ✓ Complete Finding
            </button>

            <button
              class="completion-btn completion-btn-secondary"
              data-testid="completion-btn-add"
              title="Add another finding without losing this one">
              + Add Another Finding
            </button>

            <button
              class="completion-btn completion-btn-tertiary"
              data-testid="completion-btn-continue"
              title="Continue asking questions about this finding">
              Continue Clarification
            </button>
          </div>
        </div>
      </div>
    `;

    container.innerHTML = html;
    this.isVisible = true;

    // Attach event listeners
    container.querySelector('[data-testid="completion-btn-complete"]').addEventListener('click', () => {
      this.hide();
      if (onComplete) onComplete();
    });

    container.querySelector('[data-testid="completion-btn-add"]').addEventListener('click', () => {
      this.hide();
      if (onAddAnother) onAddAnother();
    });

    container.querySelector('[data-testid="completion-btn-continue"]').addEventListener('click', () => {
      this.hide();
      if (onContinue) onContinue();
    });

    console.log('[CompletionCard] Displayed for pattern:', data.pattern);
  }

  /**
   * Hide completion card.
   */
  hide() {
    const container = document.getElementById(this.containerId);
    if (container) {
      container.innerHTML = '';
      this.isVisible = false;
      console.log('[CompletionCard] Hidden');
    }
  }

  /**
   * Format location context as readable text.
   *
   * @private
   */
  formatLocation(location) {
    if (!location) return 'Unspecified';

    const parts = [];
    if (location.laterality) {
      parts.push(location.laterality === 'right' ? 'Right' : 'Left');
    }
    if (location.cranio_caudal) {
      const pos = location.cranio_caudal;
      parts.push(pos === 'upper' ? 'Upper' : pos === 'lower' ? 'Lower' : 'Middle');
    }
    if (location.axial_distribution) {
      parts.push(`(${location.axial_distribution})`);
    }

    return parts.join(' ') || 'Unspecified';
  }

  /**
   * Format pattern name from ID to readable text.
   *
   * @private
   */
  formatPatternName(pattern) {
    const names = {
      honeycombing: 'Honeycombing',
      reticulation: 'Reticulation',
      traction_bronchiectasis: 'Traction Bronchiectasis',
      ground_glass: 'Ground Glass',
      consolidation: 'Consolidation',
      cavity: 'Cavity',
      nodule: 'Nodule',
      tree_in_bud: 'Tree-in-Bud',
      pleural_effusion: 'Pleural Effusion',
      pleural_thickening: 'Pleural Thickening',
      lymphadenopathy: 'Lymphadenopathy',
    };

    return names[pattern] || pattern;
  }

  /**
   * Format characteristics as HTML list.
   *
   * @private
   */
  formatCharacteristics(characteristics) {
    if (!characteristics || Object.keys(characteristics).length === 0) {
      return '<div class="characteristic-item">No characteristics recorded</div>';
    }

    const items = [];
    for (const [charId, charData] of Object.entries(characteristics)) {
      if (charData && charData.status && charData.status !== 'unknown') {
        const icon = charData.status === 'present' ? '✓' : '✗';
        const displayName = this.formatCharacteristicName(charId);
        const value = charData.value ? ` (${charData.value})` : '';

        items.push(
          `<div class="characteristic-item">
             <span class="char-icon char-${charData.status}">${icon}</span>
             <span class="char-name">${displayName}${value}</span>
           </div>`
        );
      }
    }

    return items.join('') || '<div class="characteristic-item">No characteristics recorded</div>';
  }

  /**
   * Format characteristic name from ID.
   *
   * @private
   */
  formatCharacteristicName(charId) {
    const names = {
      distribution: 'Distribution',
      consolidation: 'Consolidation',
      air_bronchogram: 'Air Bronchogram',
      extent: 'Extent',
      location: 'Location',
      size: 'Size',
      basal: 'Basal',
      subpleural: 'Subpleural',
      traction_bronchiectasis: 'Traction Bronchiectasis',
      reticulation: 'Reticulation',
      superimposed_ground_glass: 'Superimposed Ground Glass',
      cavitation: 'Cavitation',
      air_level: 'Air Level',
      wall_thickness: 'Wall Thickness',
      enhancement: 'Enhancement',
      spiculation: 'Spiculation',
      bilateral_distribution: 'Bilateral',
      diffuse_distribution: 'Diffuse',
    };

    return names[charId] || charId.replace(/_/g, ' ');
  }

  /**
   * Check if completion card is currently visible.
   */
  getIsVisible() {
    return this.isVisible;
  }
}
