"""
Clinical Language Map - Convert feature IDs to professional Russian radiological terminology

Maps internal feature identifiers to human-readable clinical descriptions that match
professional radiological reporting standards.
"""

# Feature ID → Clinical Description (Russian)
CLINICAL_LANGUAGE_MAP = {
    # Core UIP Pattern Features
    "honeycombing": "участки сотовой перестройки лёгочной ткани",
    "traction_bronchiectasis": "тракционные бронхоэктазы",
    "reticulation": "ретикулярные изменения",
    "architectural_distortion": "деформация архитектоники лёгочной ткани",
    "basal_predominance": "базальное преобладание изменений",
    "subpleural_distribution": "субплевральное распределение процесса",
    "bilateral_symmetric": "двусторонний симметричный характер поражения",

    # HP/Hypersensitivity Pneumonitis Features
    "air_trapping": "участки воздушной ловушки",
    "mosaic_attenuation": "мозаичная перестройка лёгочной ткани",
    "centrilobular_distribution": "центрилобулярное распределение",
    "centrilobular_nodules": "центрилобулярные узелки",
    "upper_mid_predominance": "преобладание в верхних и средних отделах",

    # NSIP Features
    "ground_glass_predominance": "участки матового стекла",
    "ground_glass": "участки матового стекла",  # FIX: Add ground_glass synonym
    "symmetric_distribution": "симметричное распределение",
    "subpleural_sparing": "сохранность субплевральной зоны",

    # Localized/Scar Features
    "unilateral": "односторонний характер поражения",
    "upper_lobe": "локализация в верхней доле",
    "scar_like_opacity": "рубцовоподобное затемнение",
    "focal_distribution": "фокальное распределение",

    # Organizing Pneumonia Features
    "consolidation": "консолидативные изменения",
    "lobar_segmental": "долевое/сегментарное распределение",
    "bronchocentric": "перибронхиальное распределение",
    "peribronchovascular": "перибронховаскулярное распределение",
    "air_bronchogram": "воздушная бронхограмма",  # FIX: Add air_bronchogram translation

    # Associated/Safety Features
    "pleural_effusion": "плевральный выпот",
    "pleural_thickening": "утолщение плевры",
    "mediastinal_lymphadenopathy": "медиастинальная лимфаденопатия",
    "hilar_lymphadenopathy": "корневая лимфаденопатия",

    # Negative Findings (Absence Features)
    "no_honeycombing": "отсутствие сотовой перестройки",
    "no_air_trapping": "отсутствие выраженной воздушной ловушки",
    "no_centrilobular_nodules": "отсутствие центрилобулярных узелков",
    "no_consolidation": "отсутствие консолидативных изменений",
    "no_reticulation": "отсутствие выраженной ретикуляции",
    "no_subpleural_sparing": "субплевральная зона не сохранена",
    "no_mosaic_attenuation": "отсутствие мозаичной перестройки",
    "no_pleural_effusion": "отсутствие плеврального выпота",
    "no_ground_glass": "минимальные участки матового стекла",

    # Distribution/Location Terms
    "lower_lobe": "нижние доли",
    "bilateral": "в обоих лёгких",
    "diffuse": "диффузный характер",
    "patchy": "очаговое распределение",

    # Severity/Extent Terms
    "prominent": "выраженные",
    "extensive": "обширные",
    "minimal": "минимальные",
    "mild": "умеренные",
    "severe": "значительные",
}

# Pattern → Clinical Description (for pattern-level descriptions)
PATTERN_DESCRIPTIONS = {
    # UIP Patterns
    "uip": {
        "name": "типичный UIP-паттерн",
        "full_name": "типичный паттерн обычной интерстициальной пневмонии",
    },
    "probable_uip": {
        "name": "типичный UIP-паттерн",
        "full_name": "типичный паттерн обычной интерстициальной пневмонии",
    },
    "probable_uip_pattern": {
        "name": "вероятный UIP-паттерн",
        "full_name": "вероятный паттерн обычной интерстициальной пневмонии",
    },
    "indeterminate_uip_pattern": {
        "name": "неопределённый UIP-паттерн",
        "full_name": "неопределённый паттерн обычной интерстициальной пневмонии",
    },
    "definite_uip": {
        "name": "типичный UIP-паттерн",
        "full_name": "типичный паттерн обычной интерстициальной пневмонии",
    },

    # Interstitial Lung Diseases (ILD)
    "fibrotic_hp": {
        "name": "фиброзный гиперсенситивный пневмонит",
        "full_name": "фиброзный гиперсенситивный пневмонит",
    },
    "fibrotic_nsip": {
        "name": "фиброзная неспецифическая интерстициальная пневмония",
        "full_name": "фиброзная неспецифическая интерстициальная пневмония",
    },

    # Inflammatory/Infectious
    "organizing_pneumonia": {
        "name": "организующаяся пневмония",
        "full_name": "организующаяся пневмония",
    },
    "acute_infection": {
        "name": "острое инфекционное поражение лёгких",
        "full_name": "острое инфекционное поражение лёгких",
    },
    "community_acquired_pneumonia": {
        "name": "внебольничная пневмония",
        "full_name": "внебольничная пневмония",
    },
    "viral_pneumonia": {
        "name": "вирусная пневмония",
        "full_name": "вирусная пневмония",
    },
    "viral_infection": {
        "name": "вирусная инфекция",
        "full_name": "вирусная инфекция",
    },
    "aspiration_pneumonia": {
        "name": "аспирационная пневмония",
        "full_name": "аспирационная пневмония",
    },
    "necrotizing_infection": {
        "name": "некротизирующая инфекция",
        "full_name": "некротизирующая инфекция лёгких",
    },

    # Post-inflammatory/Fibrosis
    "post_inflammatory_fibrosis": {
        "name": "поствоспалительный фиброз",
        "full_name": "поствоспалительный фиброз",
    },
    "residual_fibrotic_changes": {
        "name": "остаточные фиброзные изменения",
        "full_name": "остаточные фиброзные изменения",
    },
    "localized_fibrotic_scar_pattern": {
        "name": "локальный фиброзный рубец",
        "full_name": "локальные фиброзные изменения рубцового характера",
    },
    "localized_scarring": {
        "name": "локальный фиброзный рубец",
        "full_name": "локальные фиброзные изменения рубцового характера",
    },
    "scar_like_pattern": {
        "name": "рубцовоподобное затемнение",
        "full_name": "локальные рубцовоподобные фиброзные изменения",
    },

    # Generic/Fallback Patterns
    "localized_inflammatory_pattern": {
        "name": "локальный воспалительный процесс",
        "full_name": "локальный воспалительный процесс",
    },
    "nonspecific_finding": {
        "name": "неспецифичные изменения",
        "full_name": "неспецифичные изменения",
    },
}

# Impression Templates (for final clinical impression)
IMPRESSION_TEMPLATES = {
    # UIP Patterns
    "uip": "КТ-картина наиболее соответствует UIP-паттерну интерстициального заболевания лёгких.",
    "probable_uip": "КТ-картина наиболее соответствует типичному UIP-паттерну интерстициального заболевания лёгких.",
    "probable_uip_pattern": "КТ-картина наиболее соответствует вероятному UIP-паттерну интерстициального заболевания лёгких.",
    "indeterminate_uip": "Выявленные изменения не позволяют достоверно отнести процесс к типичному UIP-паттерну. Требуется клиническая корреляция.",
    "indeterminate_uip_pattern": "Выявленные изменения не позволяют достоверно отнести процесс к типичному UIP-паттерну. Требуется клиническая корреляция.",
    "definite_uip": "КТ-картина соответствует типичному UIP-паттерну интерстициального заболевания лёгких.",

    # Interstitial Lung Diseases
    "fibrotic_hp": "КТ-картина наиболее соответствует фиброзному гиперсенситивному пневмониту.",
    "fibrotic_nsip": "КТ-картина наиболее соответствует фиброзной неспецифической интерстициальной пневмонии.",

    # Inflammatory/Infectious
    "organizing_pneumonia": "КТ-картина соответствует организующейся пневмонии.",
    "acute_infection": "Выявленные изменения соответствуют острому инфекционному поражению лёгких. Требуется клинико-лабораторная корреляция.",
    "community_acquired_pneumonia": "КТ-картина соответствует внебольничной пневмонии.",
    "viral_pneumonia": "КТ-картина соответствует вирусной пневмонии.",
    "viral_infection": "Выявленные изменения соответствуют вирусной инфекции.",
    "aspiration_pneumonia": "КТ-картина соответствует аспирационной пневмонии.",
    "necrotizing_infection": "Выявленные изменения соответствуют некротизирующей инфекции лёгких. Требуется срочная клинико-лабораторная корреляция.",

    # Post-inflammatory/Fibrosis
    "post_inflammatory_fibrosis": "Поствоспалительный фиброз. Требуется клинико-лабораторная корреляция для исключения других форм интерстициального заболевания лёгких.",
    "residual_fibrotic_changes": "Остаточные фиброзные изменения.",
    "localized_fibrotic_scar_pattern": "Локальные фиброзные изменения рубцового характера, вероятнее поствоспалительного генеза.",
    "localized_scarring": "Локальные фиброзные изменения рубцового характера, вероятнее поствоспалительного генеза.",
    "scar_like_pattern": "Рубцовоподобное затемнение, вероятнее поствоспалительного или поствирусного генеза.",

    # Generic/Fallback
    "localized_inflammatory_pattern": "Локальные воспалительные или поствоспалительные изменения. Требуется клинико-лабораторная корреляция.",
    "nonspecific_finding": "Выявленные изменения неспецифичны. Требуется клинико-лабораторная корреляция для уточнения диагноза.",
}


def get_clinical_description(feature_id: str) -> str:
    """Get clinical description for a feature ID.

    Args:
        feature_id: Internal feature identifier

    Returns:
        Professional clinical description in Russian

    Example:
        get_clinical_description("honeycombing")
        → "участки сотовой перестройки лёгочной ткани"
    """
    return CLINICAL_LANGUAGE_MAP.get(feature_id, feature_id)


def get_pattern_name(diagnosis: str, full: bool = False) -> str:
    """Get clinical pattern name for diagnosis.

    Args:
        diagnosis: Diagnosis identifier
        full: If True, return full name; else short name

    Returns:
        Clinical pattern name

    Example:
        get_pattern_name("probable_uip")
        → "типичный UIP-паттерн"

        get_pattern_name("probable_uip", full=True)
        → "типичный паттерн обычной интерстициальной пневмонии"
    """
    if diagnosis not in PATTERN_DESCRIPTIONS:
        # Fallback: convert snake_case ID to Russian text
        # This prevents raw IDs from appearing in reports
        russian_name = diagnosis.replace("_", " ")
        return russian_name

    key = "full_name" if full else "name"
    return PATTERN_DESCRIPTIONS[diagnosis].get(key, diagnosis)


def get_impression(diagnosis: str) -> str:
    """Get clinical impression statement for diagnosis.

    Args:
        diagnosis: Diagnosis identifier

    Returns:
        Professional clinical impression

    Example:
        get_impression("probable_uip")
        → "КТ-картина наиболее соответствует типичному UIP-паттерну..."
    """
    return IMPRESSION_TEMPLATES.get(diagnosis, "")


def format_feature_list(features: list, as_text: bool = True) -> str:
    """Format list of features into clinical prose.

    Args:
        features: List of feature IDs
        as_text: If True, join into sentence; else return list

    Returns:
        Formatted feature description
    """
    descriptions = [get_clinical_description(f) for f in features if f]

    if not descriptions:
        return ""

    if as_text:
        if len(descriptions) == 1:
            return descriptions[0]
        elif len(descriptions) == 2:
            return f"{descriptions[0]} и {descriptions[1]}"
        else:
            # Join with commas and "и" before last item
            return ", ".join(descriptions[:-1]) + f" и {descriptions[-1]}"
    else:
        return descriptions


# Helper for building clinical descriptions
def build_clinical_description_with_location(
    location_context: dict,
    pattern: str,
    characteristics: list,
) -> str:
    """Build full clinical description from location, pattern, and characteristics.

    Args:
        location_context: Dict with location information (laterality, distribution, etc.)
        pattern: Primary pattern name
        characteristics: List of characteristic feature IDs

    Returns:
        Complete clinical description sentence

    Example:
        location = {
            "laterality": "bilateral",
            "distribution": "lower",
            "symmetry": "symmetric"
        }
        characteristics = ["honeycombing", "traction_bronchiectasis", "basal_predominance"]

        Returns:
        "В обоих лёгких преимущественно в субплевральных отделах нижних долей определяются
        участки сотовой перестройки лёгочной ткани, тракционные бронхоэктазы..."
    """
    # Build location clause
    location_parts = []

    # Handle both dict and Pydantic model
    def safe_get(obj, key, default=None):
        if obj is None:
            return default
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    if safe_get(location_context, "laterality") == "bilateral":
        location_parts.append("в обоих лёгких")
    elif safe_get(location_context, "laterality") == "unilateral":
        location_parts.append("в одном из лёгких")

    if safe_get(location_context, "distribution") == "lower":
        location_parts.append("преимущественно в нижних долях")
    elif safe_get(location_context, "distribution") == "upper":
        location_parts.append("преимущественно в верхних долях")
    elif safe_get(location_context, "distribution") == "upper_mid":
        location_parts.append("в верхних и средних отделах")

    if safe_get(location_context, "axial_distribution") == "subpleural":
        location_parts.append("в субплевральных отделах")
    elif safe_get(location_context, "axial_distribution") == "centrilobular":
        location_parts.append("в центрилобулярном распределении")

    location_clause = ", ".join(location_parts)

    # Build characteristics clause
    char_descriptions = format_feature_list(characteristics, as_text=True)

    if location_clause and char_descriptions:
        return f"{location_clause} определяются {char_descriptions}."
    elif char_descriptions:
        return f"Определяются {char_descriptions}."
    else:
        return ""
