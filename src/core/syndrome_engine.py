"""Syndrome Engine - Detects clinical syndromes based on findings.

Core responsibility: Given current findings, detect which syndromes match
and provide supporting/missing/conflicting findings for diagnostic reasoning.

Enhancement: Integrated with SyndromeLayer for pattern-based detection.
Instead of simple rule matching, first identifies syndrome pattern (UIP, scar, HP, etc.)
then uses pattern to guide syndrome selection. This prevents over-diagnosis of UIP
for findings that are clinically non-progressive scarring.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Set
from .syndrome_layer import SyndromeLayer


class SyndromeEngine:
    """Detects clinical syndromes based on diagnostic findings."""

    def __init__(self, rules_dir: Optional[str] = None):
        """Initialize Syndrome Engine with syndrome rules and pattern layer.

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
        self.normalization: Dict[str, str] = {}
        self.syndrome_layer = SyndromeLayer()
        self._load_normalization()
        self._load_rules()

    def _load_normalization(self) -> None:
        """Load finding normalization mappings."""
        normalization_file = self.rules_dir.parent / "finding_normalization.json"
        if not normalization_file.exists():
            return

        try:
            with open(normalization_file, 'r', encoding='utf-8') as f:
                norm_data = json.load(f)
                canonical = norm_data.get('canonical_findings', {})
                for finding_id, info in canonical.items():
                    canonical_name = info.get('canonical', finding_id)
                    for synonym in info.get('synonyms', []):
                        self.normalization[synonym] = canonical_name
        except (json.JSONDecodeError, IOError):
            pass

    def _normalize_finding(self, finding: str) -> str:
        """Normalize finding ID to canonical form."""
        return self.normalization.get(finding, finding)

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

    def detect_syndromes(
        self,
        current_findings: Set[str],
        location_context=None,
        structured_finding=None,
    ) -> Dict[str, any]:
        """Detect which syndromes match the current findings.

        Algorithm:
        1. Normalize all finding IDs to canonical form
        2. Use SyndromeLayer to identify primary pattern (UIP, scar, HP, etc.)
        3. Based on pattern, filter which syndrome rules to apply
        4. For matching rules, track supporting, missing, and conflicting findings
        5. Return detected syndromes with pattern-aware weighting

        Args:
            current_findings: Set of finding IDs that have been confirmed.
            location_context: Optional dict with location info (laterality, distribution)
            structured_finding: Optional StructuredFinding object with location data

        Returns:
            Dictionary with:
            - detected_syndromes: List of syndrome names that match
            - supporting_findings: Findings that support detected syndromes
            - missing_findings: Findings that would strengthen diagnosis
            - conflicting_findings: Findings that contradict detected syndromes
            - pattern_identified: Primary syndrome pattern detected by SyndromeLayer
        """
        current_findings = set(current_findings) if current_findings else set()

        # Store context for use in identify_syndrome
        self.location_context = location_context
        self.structured_finding = structured_finding

        # Normalize all findings to canonical form
        current_findings = {self._normalize_finding(f) for f in current_findings}

        # CRITICAL: IMMEDIATE detection for pathognomonic findings
        # These are high-value findings that MUST trigger syndrome detection
        detected = []
        early_detected = self._detect_from_pathognomonic_findings(current_findings)
        if early_detected:
            detected.extend(early_detected)

        # STEP 1: Use SyndromeLayer to identify primary pattern
        # This prevents over-diagnosis of UIP for localized scarring findings
        # Pass location_context for distribution-aware UIP gating
        pattern = self.syndrome_layer.identify_syndrome(
            current_findings,
            location_context=getattr(self, 'location_context', None),
            structured_finding=getattr(self, 'structured_finding', None),
        )
        all_supporting = set()
        all_missing = set()
        all_conflicting = set()

        # STEP 2: Filter syndromes based on pattern to avoid contradictions
        # Different patterns should not return conflicting UIP diagnoses
        exclude_syndromes = set()
        if pattern == 'localized_fibrotic_scar_pattern':
            # Localized patterns should not suggest UIP
            exclude_syndromes = {'indeterminate_uip', 'probable_uip', 'definite_uip'}
        elif pattern == 'fibrotic_hp':
            # HP pattern should not suggest UIP
            exclude_syndromes = {'indeterminate_uip', 'probable_uip', 'definite_uip'}
        elif pattern == 'fibrotic_nsip':
            # NSIP pattern should not suggest definite UIP
            exclude_syndromes = {'definite_uip'}
        elif pattern == 'definite_uip':
            # If definite UIP pattern, don't suggest probable/indeterminate
            exclude_syndromes = {'indeterminate_uip', 'probable_uip'}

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

                # Syndrome detected! (but exclude if pattern conflicts)
                if syndrome_name not in exclude_syndromes:
                    detected.append(syndrome_name)

                    # Collect supporting findings (those in current_findings that relate to this syndrome)
                    required_features = set(trigger.get('required', []))
                    all_supporting.update(required_features & current_findings)

                    one_of_features = set(trigger.get('one_of', []))
                    all_supporting.update(one_of_features & current_findings)

        # STEP 3: If pattern was identified but no matching syndrome rules found, add pattern as syndrome
        # This ensures that patterns like "localized_fibrotic_scar_pattern" are returned even without rules
        if pattern and pattern not in detected and pattern not in exclude_syndromes:
            # For certain patterns that have strong clinical meaning, add them as detected syndromes
            if pattern in ['localized_fibrotic_scar_pattern', 'fibrotic_hp', 'fibrotic_nsip']:
                detected.append(pattern)

        # STEP 4: Apply UIP distribution safety gate (post-processing)
        # Remove UIP diagnoses that don't meet distribution requirements
        if 'honeycombing' in current_findings:
            from .uip_distribution_safety_gate import uip_safety_gate
            allow_uip, block_reason = uip_safety_gate.should_allow_probable_uip(
                current_findings, self.location_context, self.structured_finding
            )
            if not allow_uip:
                # Remove all UIP variants
                detected = [s for s in detected if not any(uip_variant in s.lower() for uip_variant in ['uip', 'probable_uip', 'definite_uip', 'indeterminate_uip'])]

        return {
            "detected_syndromes": detected,
            "supporting_findings": sorted(list(all_supporting)),
            "missing_findings": sorted(list(all_missing)),
            "conflicting_findings": sorted(list(all_conflicting)),
            "pattern_identified": pattern,
            "pattern_description": self.syndrome_layer.get_syndrome_description(pattern) if pattern else None
        }

    def _detect_from_pathognomonic_findings(self, findings: Set[str]) -> List[str]:
        """Detect syndromes from single pathognomonic findings.

        CRITICAL: These findings alone must trigger syndrome detection.
        Must not return empty syndromes when these are present.

        Returns:
            List of syndromes detected from pathognomonic findings
        """
        detected = []

        # HONEYCOMBING: Pathognomonic for fibrosis
        if 'honeycombing' in findings:
            # Minimum: fibrotic ILD pattern
            detected.append('fibrotic_ild_pattern')

            # If also has characteristics of typical UIP
            if 'traction_bronchiectasis' in findings:
                detected.append('probable_uip')
            if {'honeycombing', 'traction_bronchiectasis', 'reticulation', 'basal_predominance'}.issubset(findings):
                detected = ['definite_uip']  # Replace with most specific

        # TRACTION BRONCHIECTASIS: Strong indicator of fibrosis
        elif 'traction_bronchiectasis' in findings and 'honeycombing' not in findings:
            detected.append('fibrotic_ild_pattern')
            if 'reticulation' in findings:
                detected.append('probable_uip')

        # CAVITATION: Pathognomonic for necrotizing infection
        if 'cavitation' in findings:
            detected.append('necrotizing_infection_pattern')

        # CONSOLIDATION + AIR_BRONCHOGRAM: Strong for organizing pneumonia
        if 'consolidation' in findings and 'air_bronchogram' in findings:
            detected.append('organizing_pneumonia_pattern')

        return list(set(detected))  # Remove duplicates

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
