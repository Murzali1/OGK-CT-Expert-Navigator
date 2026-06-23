"""
Diagnostic Evidence Weights Map

Медицинская логика отделена от движка.
Веса определяют, как каждый признак влияет на диагноз.

Структура:
{
    diagnosis: {
        supporting: {feature: score},
        opposing: {feature: score}
    }
}

Scores:
- Supporting: +1 to +10 (сильнее = выше)
- Opposing: -1 to -10 (опаснее = ниже)
"""

DIAGNOSTIC_EVIDENCE_MAP = {
    # ==================== UIP ====================
    "probable_uip": {
        "supporting": {
            # Pathognomonic and highly specific
            "honeycombing": 10,

            # Key distributional patterns
            "basal_predominance": 8,
            "subpleural_distribution": 8,
            "traction_bronchiectasis": 8,

            # Supporting architectural patterns
            "architectural_distortion": 6,
            "reticulation": 7,

            # Symmetry (UIP is typically symmetric)
            "bilateral_symmetric": 8,
        },
        "opposing": {
            # Strong against UIP
            "air_trapping": -8,
            "mosaic_attenuation": -8,
            "centrilobular_nodules": -10,
            "subpleural_sparing": -10,

            # Moderately against UIP
            "ground_glass_predominance": -6,
            "upper_lobe_predominance": -7,
        }
    },

    # ==================== Fibrotic HP ====================
    "fibrotic_hp": {
        "supporting": {
            # Pathognomonic findings for HP
            "air_trapping": 10,
            "mosaic_attenuation": 10,

            # Highly specific
            "centrilobular_nodules": 8,

            # Distribution patterns
            "upper_mid_predominance": 6,
            "subpleural_sparing": 9,

            # Supporting patterns
            "fibrosis": 5,
        },
        "opposing": {
            # Against HP
            "honeycombing": -4,  # HP can have some honeycomb but less common
            "basal_predominance": -8,
            "lower_lobe_predominance": -7,
        }
    },

    # ==================== Fibrotic NSIP ====================
    "fibrotic_nsip": {
        "supporting": {
            # Key distinguishing feature
            "subpleural_sparing": 10,

            # Distribution
            "ground_glass_predominance": 8,
            "symmetric_distribution": 8,

            # Supporting patterns
            "fine_reticulation": 6,
            "fibrosis": 5,
        },
        "opposing": {
            # Against NSIP
            "advanced_honeycombing": -8,
            "air_trapping": -6,
            "centrilobular_nodules": -7,
            "upper_lobe_predominance": -5,
        }
    },

    # ==================== Localized Fibrotic Scar ====================
    "localized_fibrotic_scar_pattern": {
        "supporting": {
            # Key localizing feature
            "unilateral_or_focal": 10,

            # Location markers
            "upper_lobe_predominance": 7,
            "mid_lobe_location": 7,

            # Pattern
            "scar_like_opacity": 8,
            "architectural_distortion": 6,
        },
        "opposing": {
            # Against localization
            "bilateral_symmetric": -10,
            "lower_lobe_predominance": -8,
            "widespread_distribution": -9,
        }
    },

    # ==================== Organizing Pneumonia ====================
    "organizing_pneumonia": {
        "supporting": {
            # Key findings
            "consolidation_lobar_or_segmental": 10,
            "consolidation": 8,
            "bronchocentric_pattern": 8,
            "air_bronchogram": 7,

            # Ground glass patterns (indicates inflammatory/organizing process)
            "ground_glass_predominance": 4,
            "ground_glass": 5,

            # Supporting distributions
            "peribronchovascular_distribution": 8,

            # Location-derived evidence (focal pattern supports organizing pneumonia)
            "focal_process": 3,
            "subpleural_distribution": 3,
        },
        "opposing": {
            # Against OP (advanced fibrosis indicates chronic disease, not organizing)
            "honeycombing": -8,
            "traction_bronchiectasis": -7,
            "advanced_fibrosis": -9,
            "diffuse_fibrotic_pattern": -8,
        }
    },
}


def get_evidence_for_diagnosis(diagnosis: str) -> dict:
    """
    Get supporting and opposing evidence for a diagnosis.

    Returns:
    {
        'supporting': {feature: score},
        'opposing': {feature: score}
    }
    """
    return DIAGNOSTIC_EVIDENCE_MAP.get(diagnosis, {"supporting": {}, "opposing": {}})


def get_all_diagnoses() -> list:
    """Get list of all diagnoses in the evidence map."""
    return list(DIAGNOSTIC_EVIDENCE_MAP.keys())


def get_evidence_weight(diagnosis: str, feature: str) -> int:
    """
    Get evidence weight for a specific feature in a diagnosis.

    Returns:
    - Positive number if supporting
    - Negative number if opposing
    - 0 if feature not in evidence map
    """
    evidence = get_evidence_for_diagnosis(diagnosis)

    # Check supporting features
    if feature in evidence.get("supporting", {}):
        return evidence["supporting"][feature]

    # Check opposing features
    if feature in evidence.get("opposing", {}):
        return evidence["opposing"][feature]

    # Not in evidence map for this diagnosis
    return 0
