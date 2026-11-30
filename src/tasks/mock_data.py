"""Static, clearly identified fixtures for offline CLI and report checks."""

from src.validation.output_schemas import AnalysisResult


def create_mock_result(task_name: str) -> AnalysisResult:
    """Return a validated fixture; this function never calls a model API."""
    common = {
        "use_cases": ["Illustrative workflow example"],
        "risks": ["A mock fixture is not evidence about a real deployment."],
        "mitigations": ["Replace this fixture with a reviewed, live analysis."],
        "recommendations": [
            "Use only to check local application and report formatting."
        ],
        "human_approval": "This fixture makes no operational recommendation and approves no action.",
    }
    task_data = {
        "ecommerce": {
            "criticality": "medium",
            "analysis": "Mock fixture: medium-criticality e-commerce automation can be assessed for feasibility and safeguards.",
            "feasibility": "Illustratively feasible for reversible, reviewed support tasks.",
            "risks": ["Incorrect order classification could inconvenience a customer."],
            "mitigations": ["Require human review before account or payment changes."],
        },
        "medical": {
            "criticality": "high",
            "analysis": "Mock fixture: administrative support and clinical decisions require different levels of oversight.",
            "feasibility": "Administrative support may assist staff; clinical decisions need qualified professional judgment.",
            "advantages": [f"Illustrative advantage {index}" for index in range(1, 6)],
            "disadvantages": [
                f"Illustrative disadvantage {index}" for index in range(1, 6)
            ],
            "administrative_vs_clinical": "This fixture separates administrative assistance from clinical decisions; AI does not replace qualified medical professionals.",
        },
        "quantum": {
            "criticality": "medium",
            "analysis": "Mock fixture: low-, medium-, and high-criticality quantum-computing use cases require separate feasibility and safety review.",
            "feasibility": "Theoretical potential and current practical capability must be assessed separately for each workload.",
            "comparison_points": [
                f"Illustrative comparison point {index}" for index in range(1, 6)
            ],
            "criticality_levels": ["low", "medium", "high"],
        },
    }
    if task_name not in task_data:
        raise ValueError("Choose ecommerce, medical, or quantum.")
    payload = {
        "task_name": task_name,
        **common,
        **task_data[task_name],
    }
    return AnalysisResult.model_validate(payload).validate_task_requirements()
