/**
 * Lung Map Component
 *
 * Interactive SVG lung diagram for location selection.
 * Doctor clicks a zone, system derives location context automatically.
 */

class LungMapComponent {
    constructor(containerId, onLocationSelected) {
        this.container = document.getElementById(containerId);
        this.onLocationSelected = onLocationSelected;
        this.selectedZone = null;
        this.initializeLungMap();
    }

    initializeLungMap() {
        const svg = this.createLungSVG();
        this.container.innerHTML = '';
        this.container.appendChild(svg);
    }

    createLungSVG() {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 800 600');
        svg.setAttribute('class', 'lung-map-svg');

        // Define styles
        const style = document.createElement('style');
        style.textContent = `
            .lung-map-svg {
                width: 100%;
                height: 100%;
                max-height: 500px;
            }

            .lung-zone {
                cursor: pointer;
                transition: opacity 0.2s ease;
                stroke: var(--border-color);
                stroke-width: 2;
            }

            .lung-zone:hover {
                opacity: 0.8;
                filter: brightness(1.2);
            }

            .lung-zone.selected {
                stroke: var(--accent-primary);
                stroke-width: 3;
                filter: brightness(1.3);
            }

            .lung-label {
                font-size: 12px;
                font-weight: 500;
                pointer-events: none;
                fill: var(--text-primary);
            }

            .lung-diagram-background {
                fill: var(--bg-tertiary);
                stroke: var(--border-color);
                stroke-width: 2;
            }
        `;
        svg.appendChild(style);

        // Left lung (3 lobes)
        this.addLeftLung(svg);

        // Right lung (2 lobes + middle lobe)
        this.addRightLung(svg);

        return svg;
    }

    addLeftLung(svg) {
        // RADIOLOGICAL ORIENTATION FIX: LEFT side of image = PATIENT'S RIGHT LUNG
        const leftX = 80;
        const topY = 80;

        // Upper lobe (LEFT screen side = RIGHT patient lung)
        const upperRect = this.createZoneRect(
            leftX, topY, 120, 150,
            'right_upper',
            'Right Upper (Screen Left)'
        );
        svg.appendChild(upperRect);

        // Lower lobe (LEFT screen side = RIGHT patient lung)
        const lowerRect = this.createZoneRect(
            leftX, topY + 160, 120, 150,
            'right_lower',
            'Right Lower (Screen Left)'
        );
        svg.appendChild(lowerRect);
    }

    addRightLung(svg) {
        // RADIOLOGICAL ORIENTATION FIX: RIGHT side of image = PATIENT'S LEFT LUNG
        const rightX = 350;
        const topY = 80;

        // Upper lobe (RIGHT screen side = LEFT patient lung)
        const upperRect = this.createZoneRect(
            rightX, topY, 120, 130,
            'left_upper',
            'Left Upper (Screen Right)'
        );
        svg.appendChild(upperRect);

        // Middle lobe (RIGHT screen side = LEFT patient lung)
        const middleRect = this.createZoneRect(
            rightX, topY + 140, 120, 80,
            'left_middle',
            'Left Middle (Screen Right)'
        );
        svg.appendChild(middleRect);

        // Lower lobe (RIGHT screen side = LEFT patient lung)
        const lowerRect = this.createZoneRect(
            rightX, topY + 220, 120, 140,
            'left_lower',
            'Left Lower (Screen Right)'
        );
        svg.appendChild(lowerRect);
    }

    createZoneRect(x, y, width, height, zoneId, label) {
        const group = document.createElementNS('http://www.w3.org/2000/svg', 'g');

        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', width);
        rect.setAttribute('height', height);
        rect.setAttribute('class', 'lung-zone');
        rect.setAttribute('data-zone-id', zoneId);
        // E2E testing: data-testid on SVG rect for Playwright selector (convert underscores to dashes)
        const testid = `region-${zoneId.replace(/_/g, '-')}`;
        rect.setAttribute('data-testid', testid);
        rect.setAttribute('fill', 'var(--bg-secondary)');

        const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        text.setAttribute('x', x + width / 2);
        text.setAttribute('y', y + height / 2);
        text.setAttribute('text-anchor', 'middle');
        text.setAttribute('dy', '0.3em');
        text.setAttribute('class', 'lung-label');
        text.textContent = label;

        group.appendChild(rect);
        group.appendChild(text);

        // Add click handler
        rect.addEventListener('click', (e) => {
            e.stopPropagation();
            this.selectZone(zoneId, label);
        });

        return group;
    }

    selectZone(zoneId, label) {
        // Remove previous selection
        if (this.selectedZone) {
            const prevZone = this.container.querySelector(
                `[data-zone-id="${this.selectedZone}"]`
            );
            if (prevZone) {
                prevZone.classList.remove('selected');
            }
        }

        // Mark new selection
        this.selectedZone = zoneId;
        const newZone = this.container.querySelector(
            `[data-zone-id="${zoneId}"]`
        );
        if (newZone) {
            newZone.classList.add('selected');
        }

        // Convert zone ID to location context
        const locationContext = this.zoneToLocationContext(zoneId);

        // Notify parent
        if (this.onLocationSelected) {
            this.onLocationSelected({
                zoneId,
                label,
                locationContext
            });
        }
    }

    zoneToLocationContext(zoneId) {
        const mapping = {
            // RADIOLOGICAL ORIENTATION FIX:
            // LEFT screen side = PATIENT'S RIGHT LUNG
            'right_upper': {
                laterality: 'right',
                cranio_caudal: 'upper',
                axial_distribution: null,
                extent: 'focal',
                symmetry: 'asymmetric'
            },
            'right_lower': {
                laterality: 'right',
                cranio_caudal: 'lower',
                axial_distribution: null,
                extent: 'focal',
                symmetry: 'asymmetric'
            },
            // RIGHT screen side = PATIENT'S LEFT LUNG
            'left_upper': {
                laterality: 'left',
                cranio_caudal: 'upper',
                axial_distribution: null,
                extent: 'focal',
                symmetry: 'asymmetric'
            },
            'left_middle': {
                laterality: 'left',
                cranio_caudal: 'middle',
                axial_distribution: null,
                extent: 'focal',
                symmetry: 'asymmetric'
            },
            'left_lower': {
                laterality: 'left',
                cranio_caudal: 'lower',
                axial_distribution: null,
                extent: 'focal',
                symmetry: 'asymmetric'
            }
        };

        return mapping[zoneId] || {};
    }

    getSelectedZone() {
        return this.selectedZone;
    }

    clearSelection() {
        if (this.selectedZone) {
            const zone = this.container.querySelector(
                `[data-zone-id="${this.selectedZone}"]`
            );
            if (zone) {
                zone.classList.remove('selected');
            }
        }
        this.selectedZone = null;
    }
}

// Export for use in app.js
if (typeof module !== 'undefined' && module.exports) {
    module.exports = LungMapComponent;
}
