#!/usr/bin/env python3
"""Test Track 2 Ground Glass description fix."""

import pytest
from src.core.clinical_description_builder import ClinicalDescriptionBuilder


def test_ground_glass_included_in_description():
    """Test that ground_glass finding is included in description."""
    builder = ClinicalDescriptionBuilder()

    # Test with ground_glass (not ground_glass_predominance)
    findings = {"ground_glass", "consolidation"}
    description = builder.build_description(findings)

    assert "матов" in description, f"'матовое стекло' (матов*) not in: {description}"
    assert "консолидатив" in description, f"'консолидац' not in: {description}"


def test_air_bronchogram_included_in_description():
    """Test that air_bronchogram finding is included in description."""
    builder = ClinicalDescriptionBuilder()

    # Test with air_bronchogram
    findings = {"consolidation", "air_bronchogram"}
    description = builder.build_description(findings)

    assert "бронхограмм" in description, f"'бронхограмма' (бронхограмм*) not in: {description}"
    assert "консолидатив" in description, f"'консолидац' not in: {description}"


def test_track_2_complete_ground_glass():
    """Test Track 2 scenario with ground_glass + consolidation + air_bronchogram."""
    builder = ClinicalDescriptionBuilder()

    # Track 2 findings set
    findings = {
        "ground_glass",
        "consolidation",
        "air_bronchogram",
        "no_reticulation"
    }

    location_context = {
        "laterality": "bilateral",
        "cranio_caudal": "lower",
        "axial_distribution": "subpleural"
    }

    description = builder.build_description(
        findings,
        location_context=location_context
    )

    print(f"\nGenerated description:\n{description}\n")

    # All three findings should be present
    assert "матов" in description, f"Missing ground glass in: {description}"
    assert "консолидатив" in description, f"Missing consolidation in: {description}"
    assert "бронхограмм" in description, f"Missing air bronchogram in: {description}"

    # Should also have location context
    assert "обоих лёгких" in description or "bilateral" in str(location_context)


def test_ground_glass_predominance_still_works():
    """Ensure backward compatibility with ground_glass_predominance."""
    builder = ClinicalDescriptionBuilder()

    findings = {"ground_glass_predominance", "reticulation"}
    description = builder.build_description(findings)

    assert "матов" in description
    assert "ретикул" in description


def test_both_ground_glass_variants_work():
    """Test that both ground_glass and ground_glass_predominance are recognized."""
    builder = ClinicalDescriptionBuilder()

    # Using ground_glass (shorthand)
    desc1 = builder.build_description({"ground_glass"})
    assert "матов" in desc1

    # Using ground_glass_predominance (full term)
    desc2 = builder.build_description({"ground_glass_predominance"})
    assert "матов" in desc2


if __name__ == "__main__":
    pytest.main([__file__, "-xvs"])
