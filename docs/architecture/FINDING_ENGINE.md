# FINDING ENGINE

## Purpose

Finding Engine converts user interaction into structured medical data.

It is the first clinical data layer of the system.

---

# Input

User action:

1. Click on anatomical map
2. System detects anatomical zone
3. User selects visual pattern
4. System asks one question at a time
5. Answers are stored as characteristics

---

# Core Object: Finding

```json
{
  "id": "finding_001",
  "anatomical_zone_id": "RLL_S6_subpleural",
  "pattern": "reticulation",
  "laterality": "right",
  "lobe": "lower_lobe",
  "segment": "S6",
  "axial_location": "subpleural",
  "craniocaudal_level": "lower_lung",
  "characteristics": {
    "severity": "moderate",
    "traction_bronchiectasis": true,
    "honeycombing": false
  },
  "status": "active"
}