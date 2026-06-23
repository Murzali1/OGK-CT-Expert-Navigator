"""
Diagnostic Discriminators Map

Определяет, какие признаки различают диагнозы.

Структура:
(diagnosis_a, diagnosis_b) → [discriminating_features]

Пример:
("probable_uip", "fibrotic_hp") → [
  "air_trapping",
  "mosaic_attenuation",
  "centrilobular_nodules",
  "upper_mid_predominance",
  "basal_predominance",
  "subpleural_sparing"
]
"""

# Пары диагнозов и их различающие признаки
DIAGNOSIS_PAIR_DISCRIMINATORS = {
    # ========================================================================
    # UIP vs HP
    # ========================================================================
    ("probable_uip", "fibrotic_hp"): [
        # HP indicators (support HP, oppose UIP)
        "air_trapping",
        "mosaic_attenuation",
        "centrilobular_nodules",
        "upper_mid_predominance",
        "subpleural_sparing",  # Strong HP marker

        # UIP indicators (oppose HP)
        "basal_predominance",
        "lower_lobe_predominance",
        "honeycombing",
        "traction_bronchiectasis",
    ],

    # ========================================================================
    # UIP vs NSIP
    # ========================================================================
    ("probable_uip", "fibrotic_nsip"): [
        # NSIP indicators
        "subpleural_sparing",  # Key NSIP marker
        "ground_glass_predominance",
        "symmetric_distribution",
        "fine_reticulation",

        # UIP indicators (oppose NSIP)
        "honeycombing",
        "traction_bronchiectasis",
        "basal_predominance",
        "architectural_distortion",
        "advanced_honeycombing",
    ],

    # ========================================================================
    # HP vs NSIP
    # ========================================================================
    ("fibrotic_hp", "fibrotic_nsip"): [
        # HP specific
        "air_trapping",
        "mosaic_attenuation",
        "centrilobular_nodules",
        "upper_mid_predominance",

        # NSIP specific
        "ground_glass_predominance",
        "symmetric_distribution",
        "subpleural_sparing",
    ],

    # ========================================================================
    # UIP vs OP (Organizing Pneumonia)
    # ========================================================================
    ("probable_uip", "organizing_pneumonia"): [
        # OP indicators
        "consolidation_lobar_or_segmental",
        "bronchocentric_pattern",
        "air_bronchogram",
        "peribronchovascular_distribution",

        # UIP indicators
        "honeycombing",
        "traction_bronchiectasis",
        "architectural_distortion",
        "reticulation",
    ],

    # ========================================================================
    # UIP vs Localized Scar
    # ========================================================================
    ("probable_uip", "localized_fibrotic_scar_pattern"): [
        # Localization markers
        "unilateral_or_focal",
        "upper_lobe_predominance",
        "mid_lobe_location",

        # Distributed pattern (UIP)
        "bilateral_symmetric",
        "widespread_distribution",
        "basal_predominance",
    ],
}


def get_discriminators_for_pair(diagnosis_a: str, diagnosis_b: str) -> list:
    """
    Get list of discriminating features for a diagnosis pair.

    Works regardless of order: (A, B) or (B, A) returns same result.

    Args:
        diagnosis_a: First diagnosis
        diagnosis_b: Second diagnosis

    Returns:
        List of discriminating features, or empty list if pair not mapped
    """
    # Try exact order
    if (diagnosis_a, diagnosis_b) in DIAGNOSIS_PAIR_DISCRIMINATORS:
        return DIAGNOSIS_PAIR_DISCRIMINATORS[(diagnosis_a, diagnosis_b)]

    # Try reversed order
    if (diagnosis_b, diagnosis_a) in DIAGNOSIS_PAIR_DISCRIMINATORS:
        return DIAGNOSIS_PAIR_DISCRIMINATORS[(diagnosis_b, diagnosis_a)]

    # Not found
    return []


def get_discriminators_for_differential(primary: str, alternatives: list) -> dict:
    """
    Get all discriminators needed to distinguish primary from alternatives.

    Returns:
    {
        (primary, alt1): [discriminators],
        (primary, alt2): [discriminators],
        ...
    }
    """
    discriminators = {}

    for alt in alternatives:
        pair_discs = get_discriminators_for_pair(primary, alt)
        if pair_discs:
            discriminators[(primary, alt)] = pair_discs

    return discriminators


def get_all_discriminators_needed(primary: str, alternatives: list) -> list:
    """
    Get flattened list of all discriminators (without duplicates).

    Useful for filtering: which features MUST we ask to complete differential.
    """
    all_discs = set()

    for alt in alternatives:
        pair_discs = get_discriminators_for_pair(primary, alt)
        all_discs.update(pair_discs)

    return sorted(list(all_discs))
