# Infection Diagnostic Engine

## Overview

The Infection Engine detects and differentiates bacterial, viral, and necrotizing infections from other consolidation-driven diseases.

## Core Diagnostic Criteria

### Required Features
- `consolidation` = present OR
- `cavity` = present OR  
- `ground_glass` + `acute_presentation` = present

### Major Positive Features

**Bacterial CAP Markers:**
- consolidation (score: 10)
- air_bronchogram (score: 8)
- pleural_effusion (score: 6)
- acute_onset (score: 7)

**Necrotizing Infection Markers:**
- cavitation (score: 15) - CRITICAL
- pneumothorax (score: 12)

## Key Rules

**Rule 1**: Cavitation = CRITICAL → Necrotizing infection likely

**Rule 2**: Consolidation + air_bronchogram + acute → CAP likely

**Rule 3**: Basilar consolidation + aspiration_risk → Aspiration likely

**Rule 4**: Exclude fibrosis markers (honeycombing, traction_bronchiectasis)

## Integration

Works with existing Workflow Engine without architecture changes.
