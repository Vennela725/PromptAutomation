"""Reusable test fixtures."""

import pytest

from config import Settings


@pytest.fixture
def settings():
    return Settings(
        api_key="test-key", model="gemini-3.8-flash", timeout_seconds=5, max_retries=0
    )


def result_payload(task="ecommerce"):
    criticality = {"ecommerce": "medium", "medical": "high", "quantum": "medium"}[task]
    return {
        "task_name": task,
        "criticality": criticality,
        "analysis": "A careful analysis of the task, its limits, and appropriate scope.",
        "feasibility": "Feasible with bounded deployment and ongoing review.",
        "use_cases": ["Drafting and triage"],
        "risks": ["Incorrect outputs"],
        "mitigations": ["Human review"],
        "recommendations": ["Pilot cautiously"],
        "human_approval": "Review impactful outcomes before they are acted upon.",
        "advantages": [f"advantage {i}" for i in range(5)] if task == "medical" else [],
        "disadvantages": [f"disadvantage {i}" for i in range(5)]
        if task == "medical"
        else [],
        "administrative_vs_clinical": "Admin support can be lower risk; clinical decisions require qualified oversight."
        if task == "medical"
        else "",
        "comparison_points": [f"point {i}" for i in range(5)]
        if task == "quantum"
        else [],
        "criticality_levels": ["low", "medium", "high"] if task == "quantum" else [],
    }
