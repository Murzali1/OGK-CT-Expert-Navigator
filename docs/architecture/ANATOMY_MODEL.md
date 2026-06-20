# ANATOMY MODEL

## Purpose

Defines anatomical map structure used by the OGK CT Expert Navigator.

The anatomy model is responsible for converting a user click into structured anatomical information.

The physician should never manually enter:

- lung
- lobe
- segment
- subpleural location
- centrilobular location
- peribronchovascular location

These must be derived automatically.

---

# Hierarchy

Thorax
    ↓
Lung
    ↓
Lobe
    ↓
Segment
    ↓
Zone

---

# Lungs

## Right Lung

- Right Upper Lobe (RUL)
- Right Middle Lobe (RML)
- Right Lower Lobe (RLL)

---

## Left Lung

- Left Upper Lobe (LUL)
- Left Lower Lobe (LLL)

---

# Segments

## Right Upper Lobe

- S1 Apical
- S2 Posterior
- S3 Anterior

---

## Right Middle Lobe

- S4 Lateral
- S5 Medial

---

## Right Lower Lobe

- S6 Superior
- S7 Medial Basal
- S8 Anterior Basal
- S9 Lateral Basal
- S10 Posterior Basal

---

## Left Upper Lobe

- S1+2 Apicoposterior
- S3 Anterior
- S4 Superior Lingular
- S5 Inferior Lingular

---

## Left Lower Lobe

- S6 Superior
- S8 Anterior Basal
- S9 Lateral Basal
- S10 Posterior Basal

---

# Internal Zones

Each segment contains:

## Subpleural Zone

Closest to pleura.

Used for:

- UIP
- NSIP
- OP
- pleural processes

---

## Centrilobular Zone

Used for:

- HP
- bronchiolitis
- tree-in-bud
- small airway disease

---

## Peribronchovascular Zone

Used for:

- sarcoidosis
- lymphangitic spread
- OP

---

## Diffuse Segment Zone

Entire segment involved.

---

# Automatic Metadata

Each click must automatically generate:

{
  "lung": "",
  "lobe": "",
  "segment": "",
  "zone": "",
  "upper_middle_lower": "",
  "basal_apical": ""
}

---

# Example

Click:

Right Lung
→ S10
→ Subpleural

Output:

{
  "lung": "right",
  "lobe": "RLL",
  "segment": "S10",
  "zone": "subpleural",
  "predominance": "basal"
}

---

# Design Principle

The physician selects findings.

The system determines anatomy.

Never the opposite.