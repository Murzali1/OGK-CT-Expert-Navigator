"""Clinical Terminology - Maps technical findings to proper Russian clinical language.

Provides professional radiological terminology for reports instead of machine-generated text.
"""

# Clinical terminology mapping: technical_id → proper clinical description
CLINICAL_TERMINOLOGY = {
    # Positive findings (presence)
    'honeycombing': 'сотовое лёгкое (honeycombing)',
    'traction_bronchiectasis': 'тракционные бронхоэктазы',
    'reticulation': 'ретикуляция',
    'ground_glass': 'матовое стекло',
    'consolidation': 'консолидация',
    'air_bronchogram': 'воздушная бронхограмма',
    'air_trapping': 'воздушная ловушка (air trapping)',
    'centrilobular_nodules': 'центрилобулярные узелки',
    'architectural_distortion': 'деформация архитектоники лёгочной ткани',
    'cavitation': 'кавитация',
    'mosaic_attenuation': 'мозаичная картина ослабления',
    'subpleural_distribution': 'субплевральная локализация',
    'basal_predominance': 'преобладание в базальных отделах',
    'upper_lobe_predominance': 'преобладание в верхних долях',
    'pleural_effusion': 'плевральный выпот',
    'pleural_thickening': 'утолщение плевры',
    'mediastinal_lymphadenopathy': 'медиастинальная лимфаденопатия',
    'peribronchovascular_distribution': 'перибронховаскулярное распределение',

    # Negative findings (absence)
    'no_honeycombing': 'отсутствие сотового лёгкого',
    'no_traction_bronchiectasis': 'отсутствие тракционных бронхоэктазов',
    'no_reticulation': 'отсутствие выраженной ретикуляции',
    'no_ground_glass': 'отсутствие матового стекла или его минимальное присутствие',
    'no_consolidation': 'отсутствие консолидации',
    'no_air_bronchogram': 'отсутствие воздушной бронхограммы',
    'no_air_trapping': 'отсутствие воздушной ловушки',
    'no_centrilobular_nodules': 'отсутствие центрилобулярных узелков',
    'no_architectural_distortion': 'сохранение нормальной архитектоники',
    'no_cavitation': 'отсутствие кавитаций',
    'no_mosaic_attenuation': 'отсутствие мозаичной картины',
    'no_subpleural_sparing': 'субплевральная зона не сохранена',
    'subpleural_sparing': 'сохранение субплевральной зоны',
    'no_uniform_distribution': 'распределение изменений неравномерное',
    'uniform_distribution': 'равномерное распределение',
    'no_pleural_effusion': 'отсутствие плеврального выпота',
    'no_pleural_thickening': 'отсутствие утолщения плевры',
    'no_mediastinal_lymphadenopathy': 'отсутствие медиастинальной лимфаденопатии',
}

# Findings that support specific diagnoses (positive evidence)
SUPPORTING_FINDINGS = {
    'definite_uip': [
        'сотовое лёгкое (honeycombing)',
        'тракционные бронхоэктазы',
        'ретикуляция',
        'деформация архитектоники лёгочной ткани',
        'преобладание в базальных отделах',
        'субплевральная локализация'
    ],
    'probable_uip': [
        'тракционные бронхоэктазы',
        'ретикуляция',
        'преобладание в базальных отделах',
        'субплевральная локализация',
        'деформация архитектоники лёгочной ткани'
    ],
    'fibrotic_nsip': [
        'матовое стекло',
        'ретикуляция',
        'тракционные бронхоэктазы',
        'равномерное или нижнедолевое распределение',
        'сохранение субплевральной зоны'
    ],
    'fibrotic_hp': [
        'воздушная ловушка (air trapping)',
        'центрилобулярные узелки',
        'матовое стекло',
        'преобладание в верхних долях',
        'сохранение субплевральной зоны'
    ],
    'organizing_pneumonia': [
        'консолидация',
        'матовое стекло',
        'перибронховаскулярное распределение',
        'воздушная бронхограмма'
    ],
    'acute_infection': [
        'консолидация',
        'воздушная бронхограмма',
        'матовое стекло',
        'плевральный выпот'
    ],
    'necrotizing_infection': [
        'кавитация',
        'консолидация',
        'воздушная бронхограмма'
    ]
}

# Findings that argue against specific diagnoses (negative evidence)
EXCLUDING_FINDINGS = {
    'definite_uip': [
        'отсутствие сотового лёгкого',
        'отсутствие преобладания в базальных отделах',
        'мозаичная картина ослабления',
        'преобладание в верхних долях'
    ],
    'probable_uip': [
        'наличие сотового лёгкого без других признаков UIP',
        'воздушная ловушка (air trapping)',
        'центрилобулярные узелки'
    ],
    'fibrotic_hp': [
        'сотовое лёгкое (honeycombing)',
        'деформация архитектоники лёгочной ткани',
        'отсутствие центрилобулярных узельков'
    ],
    'organizing_pneumonia': [
        'сотовое лёгкое (honeycombing)',
        'деформация архитектоники лёгочной ткани',
        'тракционные бронхоэктазы'
    ]
}

def get_clinical_description(finding_id: str) -> str:
    """Get proper clinical terminology for a finding.

    Args:
        finding_id: Technical finding identifier

    Returns:
        Proper Russian clinical description
    """
    return CLINICAL_TERMINOLOGY.get(finding_id, finding_id)

def get_supporting_findings(diagnosis: str) -> list:
    """Get list of findings that support a diagnosis.

    Args:
        diagnosis: Diagnosis ID (e.g., 'definite_uip')

    Returns:
        List of clinical descriptions supporting the diagnosis
    """
    return SUPPORTING_FINDINGS.get(diagnosis, [])

def get_excluding_findings(diagnosis: str) -> list:
    """Get list of findings that argue against a diagnosis.

    Args:
        diagnosis: Diagnosis ID

    Returns:
        List of clinical descriptions arguing against the diagnosis
    """
    return EXCLUDING_FINDINGS.get(diagnosis, [])

def format_findings_for_report(findings: set, diagnosis: str = None) -> str:
    """Format a set of findings for a clinical report section.

    Args:
        findings: Set of finding IDs
        diagnosis: Optional diagnosis for filtering to only supporting findings

    Returns:
        Formatted bulleted list of findings
    """
    if not findings:
        return ""

    lines = []
    for finding in sorted(findings):
        clinical_desc = get_clinical_description(finding)
        lines.append(f"• {clinical_desc}")

    return "\n".join(lines)
