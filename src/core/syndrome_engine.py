"""Syndrome Engine - Detects clinical syndromes based on findings.

Core responsibility: Given current findings, detect which syndromes match
and provide supporting/missing/conflicting findings for diagnostic reasoning.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set


class SyndromeEngine:
    """Detects clinical syndromes based on diagnostic findings."""

    def __init__(self, rules_dir: Optional[str] = None):
        """Initialize Syndrome Engine with syndrome rules.

        Args:
            rules_dir: Path to directory containing rule JSON files.
                      Defaults to src/data/rules/
        """
        if rules_dir is None:
            # Derive from this file's location
            current_dir = Path(__file__).parent
            rules_dir = current_dir.parent / "data" / "rules"

        self.rules_dir = Path(rules_dir)
        self.rules: Dict[str, dict] = {}
        self._load_rules()

    def _load_rules(self) -> None:
        """Load all syndrome rule definitions from JSON files."""
        if not self.rules_dir.exists():
            raise FileNotFoundError(f"Rules directory not found: {self.rules_dir}")

        for json_file in self.rules_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    rule_data = json.load(f)
                    engine_name = rule_data.get('engine')
                    if engine_name:
                        self.rules[engine_name] = rule_data
            except (json.JSONDecodeError, IOError) as e:
                raise ValueError(f"Error loading rule {json_file}: {e}")

        if not self.rules:
            raise ValueError(f"No rules loaded from {self.rules_dir}")

    def detect_syndromes(self, current_findings: Set[str]) -> Dict[str, any]:
        """Detect which syndromes match the current findings.

        Algorithm:
        1. For each syndrome trigger in rules, check if criteria are met
        2. Track supporting, missing, and conflicting findings for each
        3. Return detected syndromes ranked by specificity

        Args:
            current_findings: Set of finding IDs that have been confirmed.
                             Example: {'reticulation', 'traction_bronchiectasis'}

        Returns:
            Dictionary with:
            - detected_syndromes: List of syndrome names that match
            - supporting_findings: Findings that support detected syndromes
            - missing_findings: Findings that would strengthen diagnosis
            - conflicting_findings: Findings that contradict detected syndromes
        """
        current_findings = set(current_findings) if current_findings else set()

        detected = []
        all_supporting = set()
        all_missing = set()
        all_conflicting = set()

        # Process each engine's rules
        for engine_name, rules in self.rules.items():
            triggers = rules.get('syndrome_triggers', [])

            # Check each syndrome trigger
            for trigger in triggers:
                syndrome_name = trigger.get('name')

                # Check required features
                required = set(trigger.get('required', []))
                has_required = required.issubset(current_findings)

                if not has_required:
                    # Missing required feature, add to missing_findings
                    all_missing.update(required - current_findings)
                    continue

                # Check one_of constraint (at least one must be present)
                one_of = trigger.get('one_of', [])
                if one_of:
                    has_one_of = any(f in current_findings for f in one_of)
                    if not has_one_of:
                        all_missing.update(one_of)
                        continue

                # Check forbidden features (must not be present)
                forbidden = set(trigger.get('forbidden', []))
                has_forbidden = forbidden & current_findings
                if has_forbidden:
                    all_conflicting.update(has_forbidden)
                    continue

                # Check missing features (should not be present)
                missing_spec = trigger.get('missing', [])
                missing_required = set(missing_spec)
                has_missing = missing_required & current_findings
                if has_missing:
                    all_conflicting.update(has_missing)
                    continue

                # Syndrome detected!
                detected.append(syndrome_name)

                # Collect supporting findings (those in current_findings that relate to this syndrome)
                required_features = set(trigger.get('required', []))
                all_supporting.update(required_features & current_findings)

                one_of_features = set(trigger.get('one_of', []))
                all_supporting.update(one_of_features & current_findings)

        return {
            "detected_syndromes": detected,
            "supporting_findings": sorted(list(all_supporting)),
            "missing_findings": sorted(list(all_missing)),
            "conflicting_findings": sorted(list(all_conflicting))
        }

    def get_syndrome_info(self, syndrome_name: str) -> Optional[Dict]:
        """Get syndrome trigger definition by name."""
        for engine_name, rules in self.rules.items():
            triggers = rules.get('syndrome_triggers', [])
            for trigger in triggers:
                if trigger.get('name') == syndrome_name:
                    return trigger
        return None

    def list_syndromes(self) -> List[str]:
        """List all available syndrome names."""
        syndromes = []
        for engine_name, rules in self.rules.items():
            triggers = rules.get('syndrome_triggers', [])
            for trigger in triggers:
                syndromes.append(trigger.get('name'))
        return sorted(syndromes)

    def get_rule_engine(self, engine_name: str) -> Optional[Dict]:
        """Get complete rule definition by engine name."""
        return self.rules.get(engine_name)
