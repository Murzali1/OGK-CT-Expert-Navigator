"""Location Context Layer - Mandatory spatial metadata for diagnostic findings.

Core responsibility: Capture WHERE findings are located (laterality, distribution, etc.)
This is the foundational layer that enables accurate clinical reasoning.

Architecture:
- LocationContext: Dataclass with required spatial metadata
- LocationQuestions: Templates for asking about location
- LocationState: Tracks which location questions have been answered
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Literal, Set


@dataclass
class LocationContext:
    """Complete spatial characterization of a finding (MANDATORY)."""

    # REQUIRED: Laterality
    laterality: Optional[Literal["right", "left", "bilateral"]] = None

    # REQUIRED: Cranio-caudal distribution
    cranio_caudal: Optional[Literal["upper", "middle", "lower", "diffuse"]] = None

    # REQUIRED: Axial distribution pattern
    axial_distribution: Optional[Literal["subpleural", "peribronchovascular", "central", "diffuse"]] = None

    # REQUIRED: Extent of involvement
    extent: Optional[Literal["focal", "multifocal", "diffuse"]] = None

    # REQUIRED: Symmetry
    symmetry: Optional[Literal["symmetric", "asymmetric", "unilateral"]] = None

    # OPTIONAL: Subpleural sparing (important for HP vs UIP)
    subpleural_sparing: Optional[bool] = None

    # METADATA
    source: Literal["user_input", "lung_map", "inferred"] = "user_input"
    confidence: float = 0.0  # 0.0-1.0 (1.0 = certain, <1.0 = from questions)

    def is_complete(self) -> bool:
        """Check if all required fields are filled."""
        return all([
            self.laterality is not None,
            self.cranio_caudal is not None,
            self.axial_distribution is not None,
            self.extent is not None,
            self.symmetry is not None
        ])

    def get_missing_fields(self) -> List[str]:
        """Get list of required fields that are still missing."""
        missing = []
        if self.laterality is None:
            missing.append("laterality")
        if self.cranio_caudal is None:
            missing.append("cranio_caudal")
        if self.axial_distribution is None:
            missing.append("axial_distribution")
        if self.extent is None:
            missing.append("extent")
        if self.symmetry is None:
            missing.append("symmetry")
        return missing

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "laterality": self.laterality,
            "cranio_caudal": self.cranio_caudal,
            "axial_distribution": self.axial_distribution,
            "extent": self.extent,
            "symmetry": self.symmetry,
            "subpleural_sparing": self.subpleural_sparing,
            "source": self.source,
            "confidence": self.confidence
        }


@dataclass
class LocationState:
    """Tracks which location context questions have been answered."""

    answered_fields: Set[str] = field(default_factory=set)
    location_context: LocationContext = field(default_factory=LocationContext)
    _is_complete_override: Optional[bool] = field(default=None, init=False)  # For testing override

    @property
    def is_complete(self) -> bool:
        """Return True only when all required location fields answered.

        Supports both:
        - Computed: Checks if all required fields are answered
        - Override: For testing, can be set directly
        """
        # If explicitly set (for testing), use that value
        if self._is_complete_override is not None:
            return self._is_complete_override

        # Otherwise compute from answered fields
        if not self.location_context:
            return False

        required = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}
        return required.issubset(self.answered_fields)

    @is_complete.setter
    def is_complete(self, value: bool) -> None:
        """Allow tests to set is_complete directly."""
        self._is_complete_override = value

    def __getitem__(self, key):
        """Support dict-like access: state['field'].

        Supports both direct attributes and nested location_context attributes:
        - state['answered_fields'] → self.answered_fields
        - state['extent'] → self.location_context.extent

        Args:
            key: Attribute name to access

        Returns:
            Attribute value

        Raises:
            KeyError if attribute doesn't exist
        """
        # Try direct attribute first
        if hasattr(self, key):
            return getattr(self, key)

        # Try location_context attributes
        if self.location_context and hasattr(self.location_context, key):
            return getattr(self.location_context, key)

        raise KeyError(f"LocationState has no attribute '{key}'")

    def get(self, key, default=None):
        """Support dict.get() style: state.get('field', default).

        Supports both direct attributes and nested location_context attributes:
        - state.get('answered_fields') → self.answered_fields
        - state.get('extent', 'diffuse') → self.location_context.extent or 'diffuse'

        Args:
            key: Attribute name to access
            default: Default value if attribute doesn't exist

        Returns:
            Attribute value or default if not found
        """
        # Try direct attribute first
        if hasattr(self, key):
            return getattr(self, key)

        # Try location_context attributes
        if self.location_context and hasattr(self.location_context, key):
            return getattr(self.location_context, key)

        return default

    def get_next_question_field(self) -> Optional[str]:
        """Get the next unanswered location field in priority order."""
        priority_order = [
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry",
            "subpleural_sparing"
        ]

        for field_name in priority_order:
            if field_name not in self.answered_fields:
                # Check if it's required (all except subpleural_sparing)
                if field_name == "subpleural_sparing":
                    # Only ask subpleural_sparing if HP is suspected
                    return None
                return field_name

        return None

    def is_location_complete(self) -> bool:
        """Check if all required location fields are answered."""
        required_fields = {"laterality", "cranio_caudal", "axial_distribution", "extent", "symmetry"}
        return required_fields.issubset(self.answered_fields)


class LocationQuestionLibrary:
    """Library of location context questions with multi-language support."""

    QUESTIONS = {
        "laterality": {
            "id": "laterality",
            "type": "location",
            "tier": 1,
            "priority": "critical",
            "question_en": "Which side is the finding located on?",
            "question_ru": "С какой стороны локализована находка?",
            "options": [
                {
                    "value": "right",
                    "label_en": "Right side only",
                    "label_ru": "Справа",
                    "short": "R"
                },
                {
                    "value": "left",
                    "label_en": "Left side only",
                    "label_ru": "Слева",
                    "short": "L"
                },
                {
                    "value": "bilateral",
                    "label_en": "Both sides",
                    "label_ru": "Двусторонне",
                    "short": "B"
                }
            ]
        },

        "cranio_caudal": {
            "id": "cranio_caudal",
            "type": "location",
            "tier": 1,
            "priority": "critical",
            "question_en": "What is the cranio-caudal distribution?",
            "question_ru": "Какой уровень локализации?",
            "reason_en": "Location in upper/lower lobes changes diagnosis (UIP prefers basal, HP prefers upper)",
            "reason_ru": "Локализация в верхних/нижних долях определяет диагноз",
            "options": [
                {
                    "value": "upper",
                    "label_en": "Upper lobes / apical segments",
                    "label_ru": "Верхние доли",
                    "short": "U"
                },
                {
                    "value": "middle",
                    "label_en": "Middle / mid zone",
                    "label_ru": "Средний уровень",
                    "short": "M"
                },
                {
                    "value": "lower",
                    "label_en": "Lower lobes / basal segments",
                    "label_ru": "Нижние доли",
                    "short": "L"
                },
                {
                    "value": "diffuse",
                    "label_en": "Diffuse / all levels",
                    "label_ru": "Диффузно",
                    "short": "D"
                }
            ]
        },

        "axial_distribution": {
            "id": "axial_distribution",
            "type": "location",
            "tier": 1,
            "priority": "critical",
            "question_en": "What is the axial distribution pattern?",
            "question_ru": "Какой паттерн распределения по сегментам?",
            "reason_en": "Subpleural distribution suggests UIP; peribronchovascular suggests sarcoidosis or HP",
            "reason_ru": "Субплевральное распределение указывает на UIP, перибронховаскулярное на саркоидоз",
            "options": [
                {
                    "value": "subpleural",
                    "label_en": "Subpleural / peripheral",
                    "label_ru": "Субплевральное",
                    "short": "SP"
                },
                {
                    "value": "peribronchovascular",
                    "label_en": "Peribronchovascular / central",
                    "label_ru": "Перибронховаскулярное",
                    "short": "PB"
                },
                {
                    "value": "central",
                    "label_en": "Central / mediastinal",
                    "label_ru": "Центральное",
                    "short": "C"
                },
                {
                    "value": "diffuse",
                    "label_en": "Diffuse / no pattern",
                    "label_ru": "Диффузное",
                    "short": "D"
                }
            ]
        },

        "extent": {
            "id": "extent",
            "type": "location",
            "tier": 1,
            "priority": "critical",
            "question_en": "How much of the lung is involved?",
            "question_ru": "Какой объём поражения?",
            "reason_en": "Focal changes suggest scarring; diffuse suggest fibrosis or infection",
            "reason_ru": "Очаговые изменения указывают на рубцевание, диффузные на фиброз",
            "options": [
                {
                    "value": "focal",
                    "label_en": "Focal / single region",
                    "label_ru": "Очаговое",
                    "short": "F"
                },
                {
                    "value": "multifocal",
                    "label_en": "Multifocal / multiple regions",
                    "label_ru": "Мультифокальное",
                    "short": "MF"
                },
                {
                    "value": "diffuse",
                    "label_en": "Diffuse / widespread",
                    "label_ru": "Диффузное",
                    "short": "D"
                }
            ]
        },

        "symmetry": {
            "id": "symmetry",
            "type": "location",
            "tier": 1,
            "priority": "critical",
            "question_en": "Is the involvement symmetric?",
            "question_ru": "Поражение симметричное?",
            "reason_en": "Symmetric basal findings = UIP; asymmetric = localized pathology",
            "reason_ru": "Симметричное базальное поражение = UIP; асимметричное = очаговая патология",
            "options": [
                {
                    "value": "symmetric",
                    "label_en": "Symmetric (equal both sides)",
                    "label_ru": "Симметричное",
                    "short": "SYM"
                },
                {
                    "value": "asymmetric",
                    "label_en": "Asymmetric (unequal sides)",
                    "label_ru": "Асимметричное",
                    "short": "ASYM"
                },
                {
                    "value": "unilateral",
                    "label_en": "Unilateral (one side only)",
                    "label_ru": "Одностороннее",
                    "short": "UNI"
                }
            ]
        },

        "subpleural_sparing": {
            "id": "subpleural_sparing",
            "type": "location",
            "tier": 1,
            "priority": "high",
            "conditional": True,
            "condition": "suspected_hp",
            "question_en": "Is there sparing at the lung periphery?",
            "question_ru": "Есть ли щадящее распределение по периферии?",
            "reason_en": "Subpleural sparing = HP; no sparing = UIP",
            "reason_ru": "Щадящее распределение = HP; без щадящего = UIP",
            "options": [
                {
                    "value": True,
                    "label_en": "Yes, sparing present",
                    "label_ru": "Да, есть щадящее",
                    "short": "YES"
                },
                {
                    "value": False,
                    "label_en": "No, no sparing",
                    "label_ru": "Нет",
                    "short": "NO"
                }
            ]
        }
    }

    @classmethod
    def get_question(cls, field_name: str, language: str = "en") -> Optional[Dict]:
        """Get a location question template by field name.

        Args:
            field_name: Field name (laterality, cranio_caudal, etc.)
            language: Language code (en, ru)

        Returns:
            Question dict or None if not found
        """
        if field_name not in cls.QUESTIONS:
            return None

        question_dict = cls.QUESTIONS[field_name].copy()

        # Get question in requested language
        question_key = f"question_{language}" if f"question_{language}" in question_dict else "question_en"
        question_dict["question"] = question_dict.get(question_key, question_dict.get("question_en", ""))

        # Format answer options
        question_dict["allowed_answers"] = [
            {
                "value": opt["value"],
                "label": opt.get(f"label_{language}", opt.get("label_en", opt.get("label_ru", "")))
            }
            for opt in question_dict.get("options", [])
        ]

        return question_dict

    @classmethod
    def get_all_location_fields(cls) -> List[str]:
        """Get all location field names in priority order."""
        return [
            "laterality",
            "cranio_caudal",
            "axial_distribution",
            "extent",
            "symmetry",
            "subpleural_sparing"
        ]
