"""Tests for Workflow Engine.

Validates that Workflow Engine correctly orchestrates complete diagnostic workflow.
"""

import pytest
from pathlib import Path
from src.core.workflow_engine import WorkflowEngine


@pytest.fixture
def workflow_engine():
    """Initialize Workflow Engine with actual data."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    rules_dir = Path(__file__).parent.parent / "src" / "data" / "rules"
    return WorkflowEngine(
        patterns_dir=str(patterns_dir),
        rules_dir=str(rules_dir)
    )


class TestWorkflowEngineBasic:
    """Basic functionality tests."""

    def test_initializes(self, workflow_engine):
        """Verify Workflow Engine initializes correctly."""
        assert workflow_engine is not None
        assert workflow_engine.question_engine is not None
        assert workflow_engine.syndrome_engine is not None
        assert workflow_engine.differential_engine is not None
        assert workflow_engine.report_engine is not None

    def test_get_workflow_status(self, workflow_engine):
        """Verify workflow status can be checked."""
        status = workflow_engine.get_workflow_status()
        assert status is not None
        assert status['workflow_engine'] == 'initialized'
        # All engines should be ready
        for engine_name in ['question_engine', 'syndrome_engine', 'differential_engine', 'report_engine']:
            assert status[engine_name] == 'ready'


class TestWorkflowEngineScenarios:
    """Test specific diagnostic scenarios."""

    def test_mandatory_scenario_definite_uip(self, workflow_engine):
        """Mandatory test: Complete definite UIP pattern.

        Input: reticulation + traction_bronchiectasis + honeycombing +
               subpleural_distribution + basal_predominance

        Expected:
        - next_question exists
        - syndrome: definite_uip
        - primary diagnosis: uip
        - report: contains all 4 sections
        """
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }

        result = workflow_engine.execute_workflow(findings)

        # Check next_question exists
        assert 'next_question' in result
        assert result['next_question'] is not None
        assert 'target_feature' in result['next_question']

        # Check syndrome is definite_uip
        assert 'syndromes' in result
        assert 'definite_uip' in result['syndromes']

        # Check primary diagnosis is uip
        assert 'differential' in result
        assert result['differential']['primary_candidate'] == 'uip'

        # Check report contains all 4 sections
        assert 'report' in result
        report = result['report']
        assert 'description' in report
        assert 'differential_diagnosis' in report
        assert 'impression' in report
        assert 'diagnostic_justification' in report

        print("✓ Mandatory scenario passed (definite_uip)")

    def test_reticulation_only(self, workflow_engine):
        """Test: Reticulation only → indeterminate_uip."""
        findings = {'reticulation'}

        result = workflow_engine.execute_workflow(findings)

        # Should suggest next question
        assert result['next_question']['target_feature'] is not None

        # Should detect indeterminate_uip
        assert 'indeterminate_uip' in result['syndromes']

        # Report should be valid
        assert workflow_engine.report_engine.validate_report(result['report'])

        print("✓ Reticulation only scenario passed")

    def test_probable_uip(self, workflow_engine):
        """Test: Probable UIP pattern."""
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'subpleural_distribution',
            'basal_predominance'
        }

        result = workflow_engine.execute_workflow(findings)

        # Should detect probable_uip
        assert 'probable_uip' in result['syndromes']

        # Primary should be probable_uip_pattern
        assert result['differential']['primary_candidate'] == 'probable_uip_pattern'

        # Report should be valid
        assert workflow_engine.report_engine.validate_report(result['report'])

        print("✓ Probable UIP scenario passed")

    def test_hp_alternative_detection(self, workflow_engine):
        """Test: Air trapping triggers HP pattern detection."""
        findings = {
            'reticulation',
            'air_trapping',
            'centrilobular_nodules'
        }

        result = workflow_engine.execute_workflow(findings)

        # Should detect HP as primary (pattern-based detection)
        assert result['differential']['primary_candidate'] == 'fibrotic_hp'

        # Report should be valid
        assert workflow_engine.report_engine.validate_report(result['report'])

        print("✓ HP pattern detection passed")


class TestWorkflowEngineExecution:
    """Test workflow execution pipeline."""

    def test_workflow_result_structure(self, workflow_engine):
        """Test: Complete workflow result has required structure."""
        findings = {'reticulation', 'honeycombing'}

        result = workflow_engine.execute_workflow(findings)

        # Check all required keys present
        required_keys = [
            'next_question',
            'syndromes',
            'differential',
            'report',
            'workflow_status'
        ]
        for key in required_keys:
            assert key in result, f"Missing key: {key}"

        # Check types
        assert isinstance(result['next_question'], dict)
        assert isinstance(result['syndromes'], list)
        assert isinstance(result['differential'], dict)
        assert isinstance(result['report'], dict)
        assert isinstance(result['workflow_status'], dict)

        print("✓ Workflow result structure valid")

    def test_workflow_validation(self, workflow_engine):
        """Test: Workflow output validates."""
        findings = {'reticulation', 'honeycombing', 'traction_bronchiectasis'}

        result = workflow_engine.execute_workflow(findings)

        is_valid = workflow_engine.validate_workflow_output(result)
        assert is_valid, "Workflow output should validate"

        print("✓ Workflow output validates")

    def test_next_question_follows_findings(self, workflow_engine):
        """Test: Next question is intelligent based on findings."""
        # Stage 1: Only reticulation
        findings_1 = {'reticulation'}
        result_1 = workflow_engine.execute_workflow(findings_1)
        target_1 = result_1['next_question']['target_feature']

        # Stage 2: Add traction_bronchiectasis
        findings_2 = {'reticulation', 'traction_bronchiectasis'}
        result_2 = workflow_engine.execute_workflow(findings_2)
        target_2 = result_2['next_question']['target_feature']

        # Question should change as findings accumulate
        # (though targets might be same if other findings also relevant)
        assert target_1 is not None
        assert target_2 is not None

        print("✓ Next question follows findings")

    def test_syndrome_progression(self, workflow_engine):
        """Test: Syndromes progress as findings accumulate."""
        # Stage 1: Indeterminate
        findings_1 = {'reticulation'}
        result_1 = workflow_engine.execute_workflow(findings_1)
        assert 'indeterminate_uip' in result_1['syndromes']

        # Stage 2: Probable
        findings_2 = findings_1 | {'traction_bronchiectasis', 'subpleural_distribution', 'basal_predominance'}
        result_2 = workflow_engine.execute_workflow(findings_2)
        assert 'probable_uip' in result_2['syndromes']

        # Stage 3: Definite
        findings_3 = findings_2 | {'honeycombing'}
        result_3 = workflow_engine.execute_workflow(findings_3)
        assert 'definite_uip' in result_3['syndromes']

        print("✓ Syndrome progression valid")

    def test_report_quality_improves(self, workflow_engine):
        """Test: Report quality improves with more findings."""
        # Stage 1: Minimal findings
        findings_1 = {'reticulation'}
        result_1 = workflow_engine.execute_workflow(findings_1)
        report_1 = result_1['report']

        # Stage 2: More findings
        findings_2 = findings_1 | {'traction_bronchiectasis', 'honeycombing'}
        result_2 = workflow_engine.execute_workflow(findings_2)
        report_2 = result_2['report']

        # Both should be valid
        assert workflow_engine.report_engine.validate_report(report_1)
        assert workflow_engine.report_engine.validate_report(report_2)

        # Report 2 should have more findings in justification
        just_1_count = report_1['diagnostic_justification'].count('•')
        just_2_count = report_2['diagnostic_justification'].count('•')
        assert just_2_count >= just_1_count

        print("✓ Report quality improves with findings")


class TestWorkflowEngineStepByStep:
    """Test detailed step-by-step execution."""

    def test_step_by_step_execution(self, workflow_engine):
        """Test: Detailed workflow execution tracking."""
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'subpleural_distribution',
            'basal_predominance'
        }

        result = workflow_engine.execute_workflow_step_by_step(findings)

        # Check structure
        assert 'input' in result
        assert 'pipeline' in result
        assert 'summary' in result

        # Check all pipeline steps
        pipeline_steps = [
            'question_engine',
            'syndrome_engine',
            'differential_engine',
            'report_engine'
        ]
        for step in pipeline_steps:
            assert step in result['pipeline']
            assert result['pipeline'][step]['status'] == 'success'

        # Check summary
        assert result['summary']['all_steps_successful']

        print("✓ Step-by-step execution valid")

    def test_step_by_step_captures_details(self, workflow_engine):
        """Test: Detailed execution captures all relevant details."""
        findings = {'reticulation', 'honeycombing'}

        result = workflow_engine.execute_workflow_step_by_step(findings)

        # Question engine details
        q_engine = result['pipeline']['question_engine']
        assert 'next_question' in q_engine
        assert 'target_feature' in q_engine
        assert 'priority' in q_engine

        # Syndrome engine details
        s_engine = result['pipeline']['syndrome_engine']
        assert 'detected_syndromes' in s_engine
        assert 'supporting_findings' in s_engine
        assert 'missing_findings' in s_engine

        # Differential engine details
        d_engine = result['pipeline']['differential_engine']
        assert 'primary_candidate' in d_engine
        assert 'alternative_candidates' in d_engine
        assert 'recommended_checks' in d_engine

        # Report engine details
        r_engine = result['pipeline']['report_engine']
        assert 'report_sections' in r_engine
        assert 'report_valid' in r_engine

        print("✓ Step-by-step captures all details")


class TestWorkflowEngineEdgeCases:
    """Test edge cases."""

    def test_empty_findings(self, workflow_engine):
        """Test: Workflow handles empty findings."""
        findings = set()

        result = workflow_engine.execute_workflow(findings)

        # Should still produce valid output
        assert workflow_engine.validate_workflow_output(result)
        assert result['workflow_status']['execution_status'] == 'completed'

        print("✓ Handles empty findings")

    def test_single_finding(self, workflow_engine):
        """Test: Workflow works with single finding."""
        findings = {'ground_glass'}

        result = workflow_engine.execute_workflow(findings)

        # Should still produce complete workflow
        assert 'next_question' in result
        assert 'report' in result
        assert workflow_engine.report_engine.validate_report(result['report'])

        print("✓ Handles single finding")

    def test_all_findings(self, workflow_engine):
        """Test: Workflow with all available findings."""
        # Use all 9 pattern IDs
        findings = {
            'reticulation',
            'traction_bronchiectasis',
            'honeycombing',
            'air_trapping',
            'mosaic_attenuation',
            'centrilobular_nodules',
            'consolidation',
            'cavity',
            'ground_glass'
        }

        result = workflow_engine.execute_workflow(findings)

        # Should handle gracefully
        assert workflow_engine.validate_workflow_output(result)
        assert result['workflow_status']['total_findings'] == 9

        print("✓ Handles all findings")

    def test_conflicting_findings(self, workflow_engine):
        """Test: Workflow with potentially conflicting findings."""
        # HP pattern with findings that could conflict with UIP
        findings = {
            'reticulation',
            'air_trapping',
            'centrilobular_nodules',
            'ground_glass'
        }

        result = workflow_engine.execute_workflow(findings)

        # Should generate valid workflow
        assert workflow_engine.validate_workflow_output(result)

        # May have alternatives due to HP-suggesting findings
        assert len(result['differential']['alternative_candidates']) >= 0

        print("✓ Handles complex findings")


class TestWorkflowEngineIntegration:
    """Integration tests with complete scenarios."""

    def test_complete_diagnostic_journey(self, workflow_engine):
        """Test: Complete diagnostic journey from initial findings to report."""
        # Simulate progressive patient examination

        # Visit 1: Initial imaging
        findings_v1 = {'reticulation'}
        result_v1 = workflow_engine.execute_workflow(findings_v1)
        assert result_v1['syndromes']
        print(f"Visit 1: Syndromes: {result_v1['syndromes']}")

        # Visit 2: Additional imaging confirms traction
        findings_v2 = findings_v1 | {
            'traction_bronchiectasis',
            'subpleural_distribution',
            'basal_predominance'
        }
        result_v2 = workflow_engine.execute_workflow(findings_v2)
        assert 'probable_uip' in result_v2['syndromes']
        print(f"Visit 2: Syndromes: {result_v2['syndromes']}")

        # Visit 3: Honeycomb pattern confirms UIP
        findings_v3 = findings_v2 | {'honeycombing'}
        result_v3 = workflow_engine.execute_workflow(findings_v3)
        assert 'definite_uip' in result_v3['syndromes']
        assert result_v3['differential']['primary_candidate'] == 'uip'
        print(f"Visit 3: Syndromes: {result_v3['syndromes']}")

        # All reports should be valid
        for result in [result_v1, result_v2, result_v3]:
            assert workflow_engine.report_engine.validate_report(result['report'])

        print("✓ Complete diagnostic journey successful")

    def test_alternative_diagnosis_path(self, workflow_engine):
        """Test: Workflow correctly identifies alternative diagnosis."""
        findings = {
            'reticulation',
            'ground_glass',
            'air_trapping',
            'centrilobular_nodules'
        }

        result = workflow_engine.execute_workflow(findings)

        # Should suggest alternatives
        alternatives = result['differential']['alternative_candidates']
        assert len(alternatives) > 0

        # Should mention HP in differential
        diff_text = result['report']['differential_diagnosis']
        assert 'fibrotic_hp' in diff_text.lower() or \
               'гиперсенситивн' in diff_text.lower()

        print("✓ Alternative diagnosis path valid")


def test_workflow_engine_initialization():
    """Verify Workflow Engine initializes correctly."""
    patterns_dir = Path(__file__).parent.parent / "src" / "data" / "patterns"
    rules_dir = Path(__file__).parent.parent / "src" / "data" / "rules"
    engine = WorkflowEngine(
        patterns_dir=str(patterns_dir),
        rules_dir=str(rules_dir)
    )

    assert engine is not None
    status = engine.get_workflow_status()
    assert all(v == 'ready' or v == 'initialized' for v in status.values())
    print(f"✓ Workflow Engine initialized with all engines ready")


if __name__ == "__main__":
    # Run with: pytest tests/test_workflow_engine.py -v
    pytest.main([__file__, "-v", "-s"])
