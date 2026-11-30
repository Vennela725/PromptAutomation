"""Strict structured output schema shared by all challenge tasks."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalysisResult(BaseModel):
    """Normalized analysis returned by Gemini and written to reports."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    task_name: Literal["ecommerce", "medical", "quantum"]
    criticality: Literal["low", "medium", "high"]
    analysis: str = Field(min_length=20, max_length=4000)
    feasibility: str = Field(min_length=10, max_length=2000)
    use_cases: list[str] = Field(min_length=1, max_length=8)
    risks: list[str] = Field(min_length=1, max_length=8)
    mitigations: list[str] = Field(min_length=1, max_length=8)
    recommendations: list[str] = Field(min_length=1, max_length=8)
    human_approval: str = Field(min_length=10, max_length=1200)
    advantages: list[str] = Field(default_factory=list, max_length=5)
    disadvantages: list[str] = Field(default_factory=list, max_length=5)
    administrative_vs_clinical: str = Field(default="", max_length=2000)
    comparison_points: list[str] = Field(default_factory=list, max_length=5)
    criticality_levels: list[str] = Field(default_factory=list, max_length=3)
    validation_status: Literal["validated"] = "validated"

    @field_validator("use_cases", "risks", "mitigations", "recommendations")
    @classmethod
    def reject_blank_items(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("List items must not be blank.")
        return values

    @field_validator(
        "advantages", "disadvantages", "comparison_points", "criticality_levels"
    )
    @classmethod
    def reject_blank_specialized_items(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("List items must not be blank.")
        return values

    def validate_task_requirements(self) -> "AnalysisResult":
        """Enforce exact challenge counts and task-specific criticality."""
        expected = {"ecommerce": "medium", "medical": "high", "quantum": "medium"}
        if self.criticality != expected[self.task_name]:
            raise ValueError(
                f"{self.task_name} must have {expected[self.task_name]} criticality."
            )
        if self.task_name == "medical" and (
            len(self.advantages) != 5 or len(self.disadvantages) != 5
        ):
            raise ValueError(
                "Medical analysis must contain exactly 5 advantages and 5 disadvantages."
            )
        if self.task_name == "medical" and not self.administrative_vs_clinical:
            raise ValueError(
                "Medical analysis must distinguish administrative and clinical automation."
            )
        if self.task_name == "quantum" and len(self.comparison_points) != 5:
            raise ValueError(
                "Quantum analysis must contain exactly 5 comparison points."
            )
        if self.task_name == "quantum" and {
            level.lower() for level in self.criticality_levels
        } != {"low", "medium", "high"}:
            raise ValueError(
                "Quantum analysis must address low, medium, and high criticality."
            )
        if self.task_name == "ecommerce" and not self.feasibility:
            raise ValueError("E-commerce feasibility analysis is required.")
        return self
