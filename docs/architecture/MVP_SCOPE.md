# MVP SCOPE

## Purpose

Define what is included in MVP v1 and what is explicitly excluded.

The goal is to prevent scope creep and maintain focus.

---

# Product Goal

Create an intelligent thoracic CT companion that helps radiologists:

- structure findings
- avoid missing important signs
- build differential diagnosis
- generate complete reports
- learn expert reasoning

The system is a second-screen assistant.

The system is NOT a PACS.

The system is NOT an automatic AI detector.

---

# MVP v1 Included

## Anatomy

- lungs
- lobes
- segments
- subpleural zones
- centrilobular zones
- peribronchovascular zones

Automatic location detection from map.

---

## Pattern Library

### Fibrosis Core

- ground_glass
- reticulation
- traction_bronchiectasis
- honeycombing

### Small Airway Core

- air_trapping
- mosaic_attenuation
- centrilobular_nodules
- tree_in_bud

### Infection Core

- consolidation
- cavity

### Pleural Core

- pleural_effusion
- pleural_thickening

### Lymph Node Core

- mediastinal_lymphadenopathy
- hilar_lymphadenopathy

### Nodule Core

- nodule
- mass

---

## Clinical Engines

- Finding Engine
- Question Engine
- Syndrome Engine
- Differential Engine
- Rule Engine
- Report Engine

---

## ILD Reasoning

Supported:

- UIP
- Probable UIP
- Indeterminate UIP
- Fibrotic NSIP
- Fibrotic HP

---

## Report Generation

Generate:

1. Description

2. Differential Diagnosis

3. Impression

4. Diagnostic Justification

---

## Active Guidance

The system must:

- identify missing information
- recommend next findings to evaluate
- suggest the most informative next question

---

# Explicitly Excluded From MVP

## AI Detection

Not included.

The physician identifies findings.

The system guides interpretation.

---

## DICOM Analysis

Not included.

No image analysis.

No segmentation.

No computer vision.

---

## PACS Integration

Not included.

---

## RIS Integration

Not included.

---

## EMR Integration

Not included.

---

## Quantitative Analysis

Not included.

Examples:

- fibrosis percentage
- emphysema quantification
- vessel measurements

---

## Oncology Workflow

Only basic nodule workflow.

Not included:

- TNM staging
- RECIST
- treatment response

---

## Pulmonary Embolism

Not included.

---

## Cardiac CT

Not included.

---

## Contrast Studies

Not included.

MVP focuses on non-contrast thoracic CT.

---

# Success Criteria

MVP is successful if:

- physician can mark findings on map
- system asks useful questions
- system builds differential diagnosis
- system explains reasoning
- system generates complete report
- physician finds it useful during real reporting

---

# Golden Rule

Every feature added to MVP must improve:

- diagnostic reasoning
- finding completeness
- report quality

If it does not improve these goals, it should not be included in MVP.