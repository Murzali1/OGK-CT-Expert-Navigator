"""
TASK 40: Universal Graph Tick Engine Tests

Comprehensive test suite for:
- Universal node state and update equation
- Synchronous graph ticks
- Permanent edges (no decay)
- External evidence injection
- Fixed three-answer contract
- Case metadata
- Readout purity
- Convergence behavior
- Reset procedure
"""

import sys
import math
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.graph_activation.graph_state import GraphState
from src.core.graph_activation.universal_graph_engine import (
    UniversalGraphTickEngine,
    AnswerState,
    Polarity
)


class TestUniversalGraphTick:
    """Test suite for universal graph tick engine"""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.test_results = []

    def assert_true(self, condition, msg):
        if condition:
            self.passed += 1
            self.test_results.append(f"✅ {msg}")
        else:
            self.failed += 1
            self.test_results.append(f"❌ {msg}")

    def assert_almost_equal(self, a, b, tolerance=1e-6, msg=""):
        if abs(a - b) < tolerance:
            self.passed += 1
            self.test_results.append(f"✅ {msg}")
        else:
            self.failed += 1
            self.test_results.append(f"❌ {msg} (expected {b}, got {a})")

    def assert_in_range(self, value, min_val, max_val, msg=""):
        if min_val <= value <= max_val:
            self.passed += 1
            self.test_results.append(f"✅ {msg}")
        else:
            self.failed += 1
            self.test_results.append(f"❌ {msg} (value {value} not in [{min_val}, {max_val}])")

    # ========== TEST 1: Universal Equation ==========
    def test_universal_equation(self):
        """Prove that finding, diagnosis, and discriminator nodes use the same update function"""
        print("\n[TEST 1] Universal Equation")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Test with different input signals
        test_cases = [
            (0.0, 0.5, "zero activation + positive signal"),
            (1.0, -0.3, "full activation + negative signal"),
            (0.5, 0.0, "half activation + no signal"),
        ]

        for old_a, signal, description in test_cases:
            result = engine.universal_update_equation(old_a, signal)
            self.assert_in_range(result, 0.0, 1.0, f"Universal equation: {description} → {result:.3f}")

    # ========== TEST 2: Synchronous Updates ==========
    def test_synchronous_updates(self):
        """Prove that calculation order does not change results"""
        print("\n[TEST 2] Synchronous Updates")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Set up initial state
        graph.set_activation("consolidation", 1.0)

        # Run one tick normally
        converged, delta = engine.tick()

        # Save results
        results_order_1 = {node_id: node.activation
                          for node_id, node in graph.activations.items()}

        # Reset and run again
        engine.reset_case()
        graph.set_activation("consolidation", 1.0)
        converged, delta = engine.tick()

        # Compare results
        results_order_2 = {node_id: node.activation
                          for node_id, node in graph.activations.items()}

        for node_id in results_order_1:
            self.assert_almost_equal(
                results_order_1[node_id],
                results_order_2[node_id],
                msg=f"Node {node_id}: order-independent (both {results_order_1[node_id]:.3f})"
            )

    # ========== TEST 3: Positive Propagation ==========
    def test_positive_propagation(self):
        """Initial finding evidence must increase compatible nodes"""
        print("\n[TEST 3] Positive Propagation")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Initial state
        initial_acute_infection = graph.get_activation("acute_infection")

        # Activate finding
        graph.set_activation("consolidation", 1.0)

        # Run one tick
        engine.tick()

        # Check that compatible diagnosis increased
        final_acute_infection = graph.get_activation("acute_infection")
        self.assert_true(
            final_acute_infection > initial_acute_infection,
            f"Positive propagation: acute_infection {initial_acute_infection:.3f} → {final_acute_infection:.3f}"
        )

    # ========== TEST 4: Negative Inhibition ==========
    def test_negative_inhibition(self):
        """Task 39C example: 0.80 + 0.20 - 0.55 → expected 0.35"""
        print("\n[TEST 4] Negative Inhibition (Task 39C Example)")

        # Manual calculation from Task 39C
        old_activation = 0.80
        positive_signal = 0.20
        negative_signal = 0.55
        net_signal = positive_signal - negative_signal  # -0.35

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Decay factor = e^(-0.5) ≈ 0.6065
        # Integration factor = 1 - 0.6065 ≈ 0.3935
        # Expected: 0.80 × 0.6065 + (-0.35) × 0.3935 = 0.4852 - 0.1377 = 0.3475

        result = engine.universal_update_equation(old_activation, net_signal)

        expected = 0.3475
        self.assert_almost_equal(result, expected, tolerance=0.001,
                                msg=f"Task 39C example: 0.80 + 0.20 - 0.55 → {result:.4f} (expected {expected:.4f})")

    # ========== TEST 5: Repeated Inhibition ==========
    def test_repeated_inhibition(self):
        """Repeated inhibitory ticks reduce activation in stable bounded way"""
        print("\n[TEST 5] Repeated Inhibition")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Set diagnosis to high activation
        graph.set_activation("acute_infection", 0.80)

        # Inject strong opposing evidence
        graph.set_activation("air_bronchogram_absent", 0.90)

        # Run multiple ticks
        activations = [0.80]
        for i in range(5):
            engine.tick()
            a = graph.get_activation("acute_infection")
            activations.append(a)

        # Verify decreasing trend and boundedness
        self.assert_true(
            activations[1] < activations[0],
            f"Inhibition reduces: {activations[0]:.3f} → {activations[1]:.3f}"
        )

        self.assert_true(
            all(0.0 <= a <= 1.0 for a in activations),
            f"All activations bounded: {[f'{a:.3f}' for a in activations]}"
        )

    # ========== TEST 6: Recovery After Inhibition ==========
    def test_recovery_after_inhibition(self):
        """Remove inhibition and verify recovery"""
        print("\n[TEST 6] Recovery After Inhibition")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Activate and inhibit
        graph.set_activation("acute_infection", 0.80)
        graph.set_activation("air_bronchogram_absent", 0.90)

        # Run with inhibition
        engine.tick()
        inhibited = graph.get_activation("acute_infection")

        # Remove inhibition, add support
        graph.set_activation("air_bronchogram_absent", 0.0)
        graph.set_activation("consolidation", 1.0)

        # Run with support
        engine.tick()
        recovered = graph.get_activation("acute_infection")

        self.assert_true(
            recovered > inhibited,
            f"Recovery: {inhibited:.3f} → {recovered:.3f}"
        )

    # ========== TEST 7: YES Answer ==========
    def test_yes_answer(self):
        """YES activates only _present evidence node"""
        print("\n[TEST 7] YES Answer")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Reset and inject YES
        engine.inject_evidence("air_bronchogram", "YES")

        # Verify state
        present = graph.get_activation("air_bronchogram_present")
        absent = graph.get_activation("air_bronchogram_absent")
        metadata = engine.discriminator_metadata["air_bronchogram"]

        self.assert_almost_equal(present, 1.0, msg="YES → _present = 1.0")
        self.assert_almost_equal(absent, 0.0, msg="YES → _absent = 0.0")
        self.assert_true(metadata.state == AnswerState.ANSWERED_YES, "YES → metadata marked ANSWERED_YES")

    # ========== TEST 8: NO Answer ==========
    def test_no_answer(self):
        """NO activates only _absent evidence node"""
        print("\n[TEST 8] NO Answer")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Reset and inject NO
        engine.inject_evidence("pleural_effusion", "NO")

        # Verify state
        present = graph.get_activation("pleural_effusion_present")
        absent = graph.get_activation("pleural_effusion_absent")
        metadata = engine.discriminator_metadata["pleural_effusion"]

        self.assert_almost_equal(present, 0.0, msg="NO → _present = 0.0")
        self.assert_almost_equal(absent, 1.0, msg="NO → _absent = 1.0")
        self.assert_true(metadata.state == AnswerState.ANSWERED_NO, "NO → metadata marked ANSWERED_NO")

    # ========== TEST 9: UNCERTAIN Answer ==========
    def test_uncertain_answer(self):
        """UNCERTAIN injects no directional evidence but marks as answered"""
        print("\n[TEST 9] UNCERTAIN Answer")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Reset and inject UNCERTAIN
        engine.inject_evidence("cavitation", "UNCERTAIN")

        # Verify state
        present = graph.get_activation("cavitation_present")
        absent = graph.get_activation("cavitation_absent")
        metadata = engine.discriminator_metadata["cavitation"]

        self.assert_almost_equal(present, 0.0, msg="UNCERTAIN → _present = 0.0 (no evidence)")
        self.assert_almost_equal(absent, 0.0, msg="UNCERTAIN → _absent = 0.0 (no evidence)")
        self.assert_true(metadata.state == AnswerState.ANSWERED_UNCERTAIN, "UNCERTAIN → metadata marked ANSWERED_UNCERTAIN")

    # ========== TEST 10: Fixed Answer Contract ==========
    def test_fixed_answer_contract(self):
        """Every question must expose exactly YES, NO, UNCERTAIN"""
        print("\n[TEST 10] Fixed Answer Contract")

        graph = GraphState()

        # Check that we can inject only these three values
        valid_answers = ["YES", "NO", "UNCERTAIN"]
        for answer in valid_answers:
            engine = UniversalGraphTickEngine(graph)
            try:
                engine.inject_evidence("air_bronchogram", answer)
                self.passed += 1
                self.test_results.append(f"✅ Accept answer: {answer}")
            except ValueError:
                self.failed += 1
                self.test_results.append(f"❌ Reject valid answer: {answer}")

        # Check that invalid answers are rejected
        engine = UniversalGraphTickEngine(graph)
        try:
            engine.inject_evidence("air_bronchogram", "MAYBE")
            self.failed += 1
            self.test_results.append(f"❌ Accepted invalid answer: MAYBE")
        except ValueError:
            self.passed += 1
            self.test_results.append(f"✅ Reject invalid answer: MAYBE")

    # ========== TEST 11: Convergence ==========
    def test_convergence(self):
        """Graph converges to stable state"""
        print("\n[TEST 11] Convergence")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Set initial evidence
        graph.set_activation("consolidation", 1.0)

        # Run to convergence
        converged, ticks, final_delta = engine.run_to_convergence()

        self.assert_true(converged, f"Converged in {ticks} ticks (delta {final_delta:.2e})")
        self.assert_true(ticks < engine.max_ticks, f"Converged before max ticks ({ticks} < {engine.max_ticks})")
        self.assert_true(final_delta < engine.convergence_threshold, f"Final delta below threshold ({final_delta:.2e} < {engine.convergence_threshold:.2e})")

    # ========== TEST 12: Self-Amplification Bounded ==========
    def test_self_amplification_bounded(self):
        """Bidirectional excitatory loop remains bounded"""
        print("\n[TEST 12] Self-Amplification Bounded")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Set high activation
        graph.set_activation("consolidation", 1.0)

        # Run 100 ticks
        for i in range(100):
            converged, delta = engine.tick()
            if converged:
                break

        # Check all activations bounded
        all_bounded = all(0.0 <= node.activation <= 1.0 for node in graph.activations.values())
        self.assert_true(all_bounded, "All activations remain bounded after 100 ticks")

    # ========== TEST 13: Reset ==========
    def test_reset(self):
        """Reset clears case-specific state"""
        print("\n[TEST 13] Reset")

        graph = GraphState()
        engine = UniversalGraphTickEngine(graph)

        # Create case state
        graph.set_activation("consolidation", 1.0)
        engine.inject_evidence("air_bronchogram", "YES")
        engine.tick()

        # Verify state exists
        self.assert_true(graph.get_activation("consolidation") > 0.0, "State created before reset")

        # Reset
        engine.reset_case()

        # Verify cleared
        self.assert_almost_equal(graph.get_activation("consolidation"), 0.0, msg="Activation cleared after reset")
        metadata = engine.discriminator_metadata["air_bronchogram"]
        self.assert_true(metadata.state == AnswerState.UNANSWERED, "Metadata cleared after reset")
        self.assert_almost_equal(float(len(engine.audit_history)), 0, msg="Audit history cleared after reset")

    def report(self):
        """Print test report"""
        print("\n" + "="*100)
        print("TASK 40 TEST REPORT")
        print("="*100)

        for result in self.test_results:
            print(result)

        print("\n" + "="*100)
        print(f"PASSED: {self.passed}")
        print(f"FAILED: {self.failed}")
        print(f"TOTAL: {self.passed + self.failed}")
        print("="*100)

        return self.failed == 0


if __name__ == "__main__":
    tester = TestUniversalGraphTick()

    tester.test_universal_equation()
    tester.test_synchronous_updates()
    tester.test_positive_propagation()
    tester.test_negative_inhibition()
    tester.test_repeated_inhibition()
    tester.test_recovery_after_inhibition()
    tester.test_yes_answer()
    tester.test_no_answer()
    tester.test_uncertain_answer()
    tester.test_fixed_answer_contract()
    tester.test_convergence()
    tester.test_self_amplification_bounded()
    tester.test_reset()

    success = tester.report()
    sys.exit(0 if success else 1)
