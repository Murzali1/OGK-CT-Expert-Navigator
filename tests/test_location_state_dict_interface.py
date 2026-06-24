"""
LocationState Dict Interface Tests - BLOCKER #1 Fix Verification

Tests that LocationState supports dict-like access patterns:
- state.get("field") — dict.get() style with default
- state["field"] — bracket access
- Backward compatibility: state.location_context still works
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import unittest
from src.core.location_context import LocationState, LocationContext


class TestLocationStateDictInterface(unittest.TestCase):
    """Tests for LocationState dict-like access methods."""

    def setUp(self):
        """Create a LocationState for testing."""
        self.state = LocationState()
        self.state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="upper",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric"
        )
        self.state.answered_fields = {"laterality", "cranio_caudal"}

    def test_location_state_get_existing_attribute(self):
        """Test get() returns existing attribute value."""
        result = self.state.get("location_context")
        self.assertIsNotNone(result)
        self.assertIsInstance(result, LocationContext)
        self.assertEqual(result.laterality, "right")

    def test_location_state_get_nonexistent_with_default(self):
        """Test get() returns default for nonexistent attribute."""
        result = self.state.get("nonexistent_field", "default_value")
        self.assertEqual(result, "default_value")

    def test_location_state_get_nonexistent_without_default(self):
        """Test get() returns None when attribute doesn't exist and no default given."""
        result = self.state.get("nonexistent_field")
        self.assertIsNone(result)

    def test_location_state_dict_access_existing(self):
        """Test bracket access returns existing attribute."""
        result = self.state["answered_fields"]
        self.assertEqual(result, {"laterality", "cranio_caudal"})

    def test_location_state_dict_access_nonexistent_raises_key_error(self):
        """Test bracket access raises KeyError for nonexistent attribute."""
        with self.assertRaises(KeyError):
            _ = self.state["nonexistent_field"]

    def test_location_state_backward_compatibility_direct_access(self):
        """Test that direct attribute access still works (backward compatibility)."""
        # Old style: state.location_context
        result = self.state.location_context
        self.assertIsNotNone(result)
        self.assertEqual(result.laterality, "right")

    def test_location_state_get_extent_field(self):
        """Test accessing nested location_context.extent via location_context attribute."""
        location = self.state.get("location_context")
        self.assertEqual(location.extent, "focal")

    def test_location_state_dict_access_extent_field(self):
        """Test bracket access for nested location_context.extent."""
        location = self.state["location_context"]
        self.assertEqual(location.extent, "focal")

    def test_location_state_get_answered_fields(self):
        """Test get() works for answered_fields set."""
        result = self.state.get("answered_fields")
        self.assertIn("laterality", result)
        self.assertIn("cranio_caudal", result)

    def test_location_state_dict_key_error_message(self):
        """Test that KeyError message is informative."""
        try:
            _ = self.state["missing_attribute"]
            self.fail("Should have raised KeyError")
        except KeyError as e:
            error_msg = str(e)
            self.assertIn("LocationState", error_msg)
            self.assertIn("missing_attribute", error_msg)


class TestLocationStateDictInterfaceEdgeCases(unittest.TestCase):
    """Edge case tests for LocationState dict interface."""

    def test_empty_location_state_dict_access(self):
        """Test dict access on empty LocationState."""
        state = LocationState()
        # Should not raise, just return defaults
        result = state.get("location_context")
        self.assertIsNotNone(result)
        self.assertIsInstance(result, LocationContext)

    def test_location_state_get_with_empty_string_key(self):
        """Test get() with empty string key."""
        state = LocationState()
        result = state.get("", "default")
        self.assertEqual(result, "default")

    def test_location_state_dict_access_with_none_value(self):
        """Test dict access when attribute exists but is None."""
        state = LocationState()
        state.location_context = None
        result = state.get("location_context")
        self.assertIsNone(result)

    def test_location_state_multiple_get_calls(self):
        """Test multiple get() calls return consistent results."""
        state = LocationState()
        state.answered_fields = {"test_field"}

        result1 = state.get("answered_fields")
        result2 = state.get("answered_fields")

        self.assertEqual(result1, result2)
        self.assertIn("test_field", result1)


class TestLocationStateNestedAccess(unittest.TestCase):
    """Tests for accessing nested location_context attributes via LocationState dict interface."""

    def test_get_extent_from_nested_location_context(self):
        """Test accessing location_context.extent via state.get('extent')."""
        state = LocationState()
        state.location_context = LocationContext(
            laterality="right",
            cranio_caudal="upper",
            axial_distribution="subpleural",
            extent="focal",
            symmetry="asymmetric"
        )

        result = state.get("extent")
        self.assertEqual(result, "focal")

    def test_bracket_access_nested_extent(self):
        """Test accessing location_context.extent via state['extent']."""
        state = LocationState()
        state.location_context = LocationContext(
            laterality="left",
            cranio_caudal="lower",
            axial_distribution="central",
            extent="diffuse",
            symmetry="symmetric"
        )

        result = state["extent"]
        self.assertEqual(result, "diffuse")

    def test_get_nested_with_default(self):
        """Test get() with default for nested attribute."""
        state = LocationState()
        state.location_context = LocationContext()

        result = state.get("extent", "default_value")
        # extent is None in default LocationContext
        self.assertIsNone(result)

    def test_get_nonexistent_nested_with_default(self):
        """Test get() for non-existent nested attribute with default."""
        state = LocationState()
        state.location_context = LocationContext()

        result = state.get("nonexistent_nested", "my_default")
        self.assertEqual(result, "my_default")

    def test_direct_attribute_takes_precedence_over_nested(self):
        """Test that direct attributes take precedence over nested ones."""
        state = LocationState()
        state.location_context = LocationContext(
            laterality="right",
            extent="focal"
        )
        # If LocationState had a 'extent' attribute directly, it would be returned first
        # (It doesn't, so this tests that we correctly fall through to location_context)
        result = state.get("extent")
        self.assertEqual(result, "focal")

    def test_all_location_context_fields_accessible(self):
        """Test all location_context fields are accessible via dict interface."""
        state = LocationState()
        state.location_context = LocationContext(
            laterality="bilateral",
            cranio_caudal="diffuse",
            axial_distribution="peribronchovascular",
            extent="multifocal",
            symmetry="asymmetric",
            subpleural_sparing=True
        )

        self.assertEqual(state.get("laterality"), "bilateral")
        self.assertEqual(state["cranio_caudal"], "diffuse")
        self.assertEqual(state.get("axial_distribution"), "peribronchovascular")
        self.assertEqual(state["extent"], "multifocal")
        self.assertEqual(state.get("symmetry"), "asymmetric")
        self.assertEqual(state["subpleural_sparing"], True)


if __name__ == "__main__":
    unittest.main()
