"""Semantic Layer - Clinical medical language generation.

Transforms technical imaging features into natural medical Russian descriptions
that read like they were written by an experienced radiologist.

Core responsibility:
- Convert raw feature IDs to natural clinical Russian
- Generate cohesive medical descriptions
- Organize findings into clinically meaningful groups
- Avoid technical/literal language
"""

from typing import Dict, List, Set, Optional, Tuple


class SemanticLayer:
    """Generates clinical medical descriptions from imaging findings."""

    def __init__(self):
        """Initialize semantic mappings with medical Russian language."""

        # Feature to clinical description mappings
        # Organized by clinical significance, not technical naming
        self.clinical_descriptions = {
            # BASE FINDINGS
            'reticulation': 'ретикулярные изменения',
            'honeycombing': 'сотовое лёгкое',
            'traction_bronchiectasis': 'тракционные бронхоэктазы',
            'consolidation': 'консолидация',
            'ground_glass': 'матовые стекла',
            'air_trapping': 'воздушные ловушки',
            'architectural_distortion': 'нарушение архитектоники',

            # LOCATION & DISTRIBUTION
            'reticulation_subpleural': 'субплевральные',
            'reticulation_upper': 'в верхних отделах',
            'reticulation_lower': 'в нижних отделах',
            'reticulation_focal': 'локальные',
            'reticulation_localized': 'ограниченной локализации',
            'reticulation_unilateral': 'односторонние',
            'reticulation_bilateral': 'двусторонние',

            # SEVERITY & EXTENT
            'reticulation_mild': 'умеренной выраженности',
            'reticulation_moderate': 'средней выраженности',
            'reticulation_severe': 'выраженные',

            # PATTERN CHARACTERISTICS
            'reticulation_with_distortion': 'с элементами деформации архитектоники',
            'reticulation_architectural_distortion': 'с нарушением архитектоники лёгкого',
            'reticulation_with_traction': 'с тракционными бронхоэктазами',
            'reticulation_with_honeycombing': 'с появлением сотовых изменений',
            'reticulation_with_ground_glass': 'в сочетании с матовым стеклом',
            'reticulation_with_air_trapping': 'с признаками воздушных ловушек',

            # NEGATIVE FINDINGS (exclusions for certain diagnoses)
            'no_traction_bronchiectasis': 'тракционные бронхоэктазы не выявлены',
            'reticulation_no_traction': 'тракционные бронхоэктазы не выявлены',
            'no_honeycombing': 'сотовое лёгкое не выявлено',
            'reticulation_no_honeycombing': 'сотовое лёгкое не выявлено',
            'no_ground_glass': 'матовые стекла не определяются',
            'reticulation_no_ground_glass': 'матовые стекла не определяются',
            'no_air_trapping': 'воздушные ловушки не выявлены',
            'no_consolidation': 'консолидация не выявлена',
            'no_pleural_effusion': 'плевральный выпот не обнаружен',
        }

        # Syndrome-specific templates for clinical impressions
        self.syndrome_templates = {
            'localized_fibrotic_scar_pattern': {
                'impression_template': '{location} ретикулярно-фиброзные изменения рубцового характера{severity}, вероятнее {genesis}.',
                'differentials': [
                    'Остаточные поствоспалительные фиброзные изменения',
                    'Локальный пневмофиброз',
                    'Рубцовые изменения лёгочной ткани'
                ],
                'supporting': ['reticulation_focal', 'reticulation_unilateral', 'reticulation_subpleural', 'reticulation_mild', 'reticulation_with_distortion'],
                'excluding': ['honeycombing', 'traction_bronchiectasis', 'air_trapping']
            },
            'post_inflammatory_fibrosis': {
                'impression_template': '{location} фиброзные изменения постинфекционного генеза{severity}.',
                'differentials': [
                    'Остаточные изменения после пневмонии',
                    'Постинфекционный фиброз',
                    'Облитерирующий бронхиолит-организующаяся пневмония'
                ],
                'supporting': ['reticulation', 'ground_glass', 'no_honeycombing', 'no_traction_bronchiectasis'],
                'excluding': ['honeycombing', 'cavitation']
            },
            'residual_fibrotic_changes': {
                'impression_template': 'Остаточные фиброзные изменения{location}{severity}, вероятнее остаточного характера.',
                'differentials': [
                    'Остаточные фиброзные изменения',
                    'Рассасывающиеся гранулёмы',
                    'Организующаяся пневмония в стадии разрешения'
                ],
                'supporting': ['reticulation_localized', 'reticulation_mild', 'reticulation_with_distortion'],
                'excluding': ['honeycombing', 'cavitation', 'air_trapping']
            },
            'organizing_pneumonia': {
                'impression_template': 'КТ-картина участков матового стекла и консолидации без признаков выраженного фиброза наиболее соответствует организующейся пневмонии (OP/COP).',
                'differentials': [
                    'Организующаяся пневмония (COP/OP)',
                    'Внебольничная пневмония',
                    'Гиперчувствительный пневмонит'
                ],
                'supporting': ['consolidation', 'ground_glass', 'air_bronchogram'],
                'excluding': ['honeycombing', 'cavitation', 'architectural_distortion', 'traction_bronchiectasis']
            },
            'uip_pattern': {
                'impression_template': 'КТ-признаки типичного UIP паттерна: {location} ретикулярно-фиброзные изменения с признаками сотового лёгкого и тракционных бронхоэктазов. Высокая вероятность обычной интерстициальной пневмонии (UIP/IPF).',
                'differentials': [
                    'Идиопатический лёгочный фиброз (IPF)',
                    'Асбестоз',
                    'Коллагеновая болезнь с лёгочным фибр озом'
                ],
                'supporting': ['reticulation', 'honeycombing', 'traction_bronchiectasis', 'architectural_distortion'],
                'excluding': ['ground_glass', 'consolidation', 'air_trapping']
            },
            'probable_uip_pattern': {
                'impression_template': 'КТ-признаки вероятного UIP паттерна: {location} ретикулярно-фиброзные изменения с элементами деформации архитектоники{severity}. Исключить UIP возможно только при наличии отчётливых альтернативных признаков.',
                'differentials': [
                    'Вероятный UIP паттерн',
                    'Неспецифическая интерстициальная пневмония',
                    'Гиперчувствительный пневмонит с фиброзом'
                ],
                'supporting': ['reticulation', 'traction_bronchiectasis', 'no_honeycombing', 'architectural_distortion'],
                'excluding': ['honeycombing', 'consolidation', 'ground_glass']
            },
            'fibrotic_nsip_pattern': {
                'impression_template': '{location} ретикулярно-матовые изменения с элементами фиброза без признаков сотового лёгкого, наиболее соответствует неспецифической интерстициальной пневмонии (NSIP).',
                'differentials': [
                    'Неспецифическая интерстициальная пневмония (NSIP)',
                    'Гиперчувствительный пневмонит',
                    'Интерстициальная пневмония, связанная с коллагеновой болезнью'
                ],
                'supporting': ['reticulation', 'ground_glass', 'traction_bronchiectasis', 'no_honeycombing'],
                'excluding': ['honeycombing', 'cavitation', 'air_trapping']
            },
            'hypersensitivity_pneumonitis_pattern': {
                'impression_template': '{location} диффузные матовые стекла и центрилобулярные узелки{severity}, характерные для гиперчувствительного пневмонита.',
                'differentials': [
                    'Гиперчувствительный пневмонит',
                    'Саркоидоз',
                    'Экзогенный аллергический альвеолит'
                ],
                'supporting': ['ground_glass', 'centrilobular_nodules', 'air_trapping'],
                'excluding': ['cavitation', 'pleural_effusion']
            },
            'acute_infection_pattern': {
                'impression_template': '{location} участки консолидации и матового стекла{severity}, характерные для инфекционного процесса.',
                'differentials': [
                    'Бактериальная пневмония',
                    'Вирусная пневмония',
                    'Атипичная пневмония'
                ],
                'supporting': ['consolidation', 'ground_glass', 'air_bronchogram'],
                'excluding': ['honeycombing', 'cavitation', 'architectural_distortion']
            }
        }

    def generate_impression(self, findings: Set[str], diagnosis_id: str = None, syndrome_id: str = None) -> str:
        """Generate clinical impression with location, character, and genesis.

        Supports syndrome-specific templates for structured clinical reporting.
        Falls back to generic generation if no template available.

        Args:
            findings: Set of finding IDs
            diagnosis_id: Diagnosis identifier (for genesis phrase selection)
            syndrome_id: Syndrome identifier (for template selection)

        Returns:
            Clinical impression string
        """
        if not findings:
            return "Заключение: Патологических изменений в лёгких не выявлено."

        # Try syndrome-specific template first
        if syndrome_id and syndrome_id in self.syndrome_templates:
            template = self.syndrome_templates[syndrome_id]
            impression = self._generate_from_template(template, findings)
            if impression:
                return f"Заключение: {impression}"

        # Fallback to generic generation
        location = self._build_location_phrase(findings)
        pattern = self._build_pattern_phrase(findings)
        severity = self._build_severity_phrase(findings)
        genesis = self._build_genesis_phrase(findings, diagnosis_id)

        parts = []
        if location:
            parts.append(f"В {location}")

        parts.append("определяются")

        if pattern:
            parts.append(pattern)

        if severity:
            parts.append(severity)

        if genesis:
            parts.append(f", {genesis}")

        impression = " ".join(parts) + "."
        return f"Заключение: {impression}"

    def _generate_from_template(self, template: Dict, findings: Set[str]) -> Optional[str]:
        """Generate impression from syndrome template with location/severity placeholders."""
        impression_template = template.get('impression_template', '')

        # Build location descriptor (simplified for template placeholders)
        location_parts = []
        if any(f in findings for f in ['reticulation_focal', 'reticulation_localized']):
            location_parts.append('Локальные')
        elif any(f in findings for f in ['reticulation_subpleural']):
            location_parts.append('Субплевральные')
        else:
            location_parts.append('Локальные')

        if any(f in findings for f in ['reticulation_subpleural']):
            if location_parts[0].lower() != 'субплевральные':
                location_parts.append('субплевральные')
        if any(f in findings for f in ['reticulation_upper']):
            location_parts.append('в верхних отделах')
        if any(f in findings for f in ['reticulation_lower']):
            location_parts.append('в нижних отделах')

        location_phrase = ' '.join(location_parts) if location_parts else 'Лёгочная паренхима'

        # Ensure first word is capitalized
        if location_phrase:
            location_phrase = location_phrase[0].upper() + location_phrase[1:]

        # Build severity phrase for template (without leading space)
        severity = self._build_severity_phrase(findings)
        severity_phrase = f" {severity}" if severity else ""

        # Build genesis phrase (remove "вероятнее" prefix if present, as template has it)
        genesis = self._build_genesis_phrase(findings, None)
        # Remove "вероятнее " prefix if it exists to avoid duplication
        if genesis and genesis.startswith('вероятнее '):
            genesis_phrase = genesis[10:]  # Remove "вероятнее "
        else:
            genesis_phrase = genesis if genesis else "неясного генеза"

        try:
            impression = impression_template.format(
                location=location_phrase,
                severity=severity_phrase,
                genesis=genesis_phrase
            )
            return impression
        except KeyError:
            return None

    def get_syndrome_differentials(self, syndrome_id: str) -> List[str]:
        """Get differential diagnoses for a syndrome."""
        if syndrome_id in self.syndrome_templates:
            return self.syndrome_templates[syndrome_id].get('differentials', [])
        return []

    def get_syndrome_supporting_features(self, syndrome_id: str) -> List[str]:
        """Get supporting findings for a syndrome from template."""
        if syndrome_id in self.syndrome_templates:
            template_features = self.syndrome_templates[syndrome_id].get('supporting', [])
            # Convert to clinical descriptions
            return [
                self.clinical_descriptions.get(f, f)
                for f in template_features
                if f in self.clinical_descriptions
            ]
        return []

    def get_syndrome_excluding_features(self, syndrome_id: str) -> List[str]:
        """Get excluding findings for a syndrome from template."""
        if syndrome_id in self.syndrome_templates:
            template_features = self.syndrome_templates[syndrome_id].get('excluding', [])
            # Convert to clinical descriptions
            return [
                self.clinical_descriptions.get(f, f)
                for f in template_features
                if f in self.clinical_descriptions
            ]
        return []

    def _build_location_phrase(self, findings: Set[str]) -> str:
        """Build anatomic location phrase with laterality and lobe info."""
        parts = []

        # Laterality (left/right) - try to infer from context
        laterality = self._infer_laterality(findings)

        # Location descriptors
        if 'reticulation_subpleural' in findings:
            parts.append('субплевральных отделах')

        # Lobe
        if 'reticulation_upper' in findings:
            if laterality:
                parts.append(f'верхней доли {laterality} лёгкого')
            else:
                parts.append('верхних отделах лёгкого')
        elif 'reticulation_lower' in findings:
            if laterality:
                parts.append(f'нижней доли {laterality} лёгкого')
            else:
                parts.append('нижних отделах лёгкого')
        else:
            if laterality:
                parts.append(f'{laterality} лёгкого')
            else:
                parts.append('лёгочной паренхиме')

        return ' '.join(parts) if parts else 'лёгочной паренхиме'

    def _build_pattern_phrase(self, findings: Set[str]) -> str:
        """Build pattern description: type and characteristics."""
        parts = []

        # Pattern type
        if 'reticulation' in findings or any('reticulation_' in f for f in findings):
            # Check for combined patterns (positive, not negative)
            has_ground_glass = any(f in findings for f in ['ground_glass', 'reticulation_with_ground_glass'])
            has_consolidation = 'consolidation' in findings
            has_no_ground_glass = any(f in findings for f in ['no_ground_glass', 'reticulation_no_ground_glass'])

            if has_ground_glass and not has_no_ground_glass:
                parts.append('ретикулярно-матовые изменения')
            elif has_consolidation:
                parts.append('консолидативные изменения с ретикулярным компонентом')
            else:
                parts.append('ретикулярно-фиброзные изменения')

        # Distribution qualifier
        if 'reticulation_focal' in findings:
            parts.insert(0, 'локальные')
        elif 'reticulation_localized' in findings:
            parts.insert(0, 'ограниченные')

        return ' '.join(parts) if parts else 'фиброзные изменения'

    def _build_severity_phrase(self, findings: Set[str]) -> str:
        """Build severity descriptor."""
        if 'reticulation_severe' in findings:
            return 'выраженной выраженности'
        elif 'reticulation_moderate' in findings:
            return 'средней выраженности'
        elif 'reticulation_mild' in findings:
            return 'умеренной выраженности'
        return ''

    def _build_genesis_phrase(self, findings: Set[str], diagnosis_id: str = None) -> str:
        """Build etiologic assessment: likely diagnosis basis."""
        # Check for strong negative findings (exclusions)
        has_no_traction = any(f in findings for f in ['no_traction_bronchiectasis', 'reticulation_no_traction'])
        has_no_honeycombing = any(f in findings for f in ['no_honeycombing', 'reticulation_no_honeycombing'])
        has_no_ground_glass = any(f in findings for f in ['no_ground_glass', 'reticulation_no_ground_glass'])
        has_distortion = any('distortion' in f for f in findings)

        # Assess genesis based on pattern
        if has_no_traction and has_no_honeycombing and has_distortion:
            return 'вероятнее поствоспалительного генеза'
        elif diagnosis_id == 'localized_scarring':
            return 'вероятнее поствоспалительного генеза'
        elif diagnosis_id == 'post_inflammatory_fibrosis':
            return 'с признаками постинфекционного фиброза'
        elif diagnosis_id == 'residual_fibrotic_changes':
            return 'остаточного характера'

        return ''

    def _infer_laterality(self, findings: Set[str]) -> str:
        """Infer left/right side from findings. Default to 'левого'."""
        # In real system, this would come from patient/imaging metadata
        # For now, default to left side (common in initial descriptions)
        if 'reticulation_unilateral' in findings:
            return 'левого'  # Default; in production would use actual imaging data
        return ''

    def get_finding_description(self, finding_id: str) -> Optional[str]:
        """Get clinical description for a single finding."""
        return self.clinical_descriptions.get(finding_id)

    def group_findings_by_type(self, findings: Set[str]) -> Dict[str, List[str]]:
        """Group findings into clinical categories."""
        groups = {
            'location': [],
            'distribution': [],
            'severity': [],
            'pattern': [],
            'negative': []
        }

        for finding in findings:
            if 'location' in finding or 'subpleural' in finding:
                groups['location'].append(finding)
            elif 'distribution' in finding or 'bilateral' in finding or 'unilateral' in finding:
                groups['distribution'].append(finding)
            elif 'severity' in finding or 'mild' in finding or 'moderate' in finding or 'severe' in finding:
                groups['severity'].append(finding)
            elif finding.startswith('no_') or '_no_' in finding:
                groups['negative'].append(finding)
            else:
                groups['pattern'].append(finding)

        return groups

    def get_supporting_findings(self, diagnosis_id: str, findings: Set[str]) -> List[str]:
        """Get findings that support a specific diagnosis."""
        support_map = {
            'localized_scarring': [
                'reticulation_focal',
                'reticulation_unilateral',
                'reticulation_mild',
                'reticulation_subpleural',
                'reticulation_upper',
                'reticulation_with_distortion',
            ],
            'post_inflammatory_fibrosis': [
                'reticulation_focal',
                'reticulation_mild',
                'reticulation_with_distortion',
            ],
            'residual_fibrotic_changes': [
                'reticulation_localized',
                'reticulation_mild',
                'reticulation_with_distortion',
            ],
            'organizing_pneumonia': [
                'consolidation',
                'ground_glass',
                'no_reticulation',
                'no_honeycombing',
                'no_traction_bronchiectasis'
            ],
            'acute_infection': [
                'consolidation',
                'ground_glass'
            ],
            'necrotizing_infection': [
                'consolidation',
                'cavitation',
                'pleural_effusion'
            ]
        }

        if diagnosis_id not in support_map:
            return []

        # Return findings that match this diagnosis and are in current findings
        matching = [f for f in support_map[diagnosis_id] if f in findings]

        # Convert to clinical descriptions
        clinical = []
        for f in matching:
            desc = self.get_finding_description(f)
            if desc and desc.lower() not in [c.lower() for c in clinical]:  # Avoid duplicates
                clinical.append(desc)

        return clinical

    def get_excluding_findings(self, diagnosis_id: str, findings: Set[str]) -> List[str]:
        """Get findings that argue against a specific diagnosis."""
        exclusion_map = {
            'localized_scarring': [
                'no_traction_bronchiectasis',
                'reticulation_no_traction',
                'no_honeycombing',
                'reticulation_no_honeycombing',
                'no_ground_glass',
                'reticulation_no_ground_glass'
            ],
            'uip': [
                'no_traction_bronchiectasis',
                'reticulation_no_traction',
                'no_honeycombing',
                'reticulation_no_honeycombing',
                'no_ground_glass',
                'reticulation_no_ground_glass'
            ],
            'organizing_pneumonia': [
                'honeycombing',
                'cavitation',
                'architectural_distortion',
                'traction_bronchiectasis'
            ],
            'acute_infection': [
                'cavitation'
            ],
            'necrotizing_infection': [
                'no_cavitation'
            ]
        }

        if diagnosis_id not in exclusion_map:
            return []

        matching = [f for f in exclusion_map[diagnosis_id] if f in findings]
        clinical = []
        for f in matching:
            desc = self.get_finding_description(f)
            if desc:
                clinical.append(desc)

        return clinical

    def filter_clinical_findings(self, findings: Set[str]) -> Set[str]:
        """Filter out technical characteristics, keep only base findings for report."""
        # Remove intermediate characteristics, keep base findings
        clinical = set()

        for finding in findings:
            # Keep base findings and negative findings
            if finding in ['reticulation', 'consolidation', 'ground_glass', 'honeycombing', 'traction_bronchiectasis', 'air_trapping']:
                clinical.add(finding)
            elif finding.startswith('no_'):
                clinical.add(finding)
            elif not any(keyword in finding for keyword in ['_subpleural', '_mild', '_moderate', '_upper', '_lower', '_focal', '_localized', '_bilateral', '_unilateral']):
                clinical.add(finding)

        return clinical

    def translate_finding_to_clinical(self, finding_id: str) -> Optional[str]:
        """Translate single finding ID to clinical Russian."""
        return self.clinical_descriptions.get(finding_id)

    def generate_clinical_description(self, findings: Set[str]) -> str:
        """Generate complete clinical description of all findings."""
        if not findings:
            return "Патологических изменений не выявлено"

        # Group findings
        groups = self.group_findings_by_type(findings)

        # Build description from groups
        descriptions = []

        for category in ['location', 'distribution', 'severity', 'pattern', 'negative']:
            for finding in groups[category]:
                desc = self.get_finding_description(finding)
                if desc:
                    descriptions.append(desc)

        return ', '.join(descriptions) if descriptions else 'Выявлены интерстициальные изменения'
