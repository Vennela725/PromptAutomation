"""Validated task routing."""

from typing import Any

from config import Settings
from src.security.input_validator import validate_user_context
from src.tasks import ecommerce, medical, quantum
from src.validation.output_schemas import AnalysisResult

ROUTES = {"ecommerce": ecommerce.run, "medical": medical.run, "quantum": quantum.run}


def run_task(
    task_name: str,
    context: str,
    settings: Settings,
    model: Any | None = None,
) -> AnalysisResult:
    """Validate input and route to one task implementation."""
    try:
        handler = ROUTES[task_name]
    except KeyError as exc:
        raise ValueError("Choose ecommerce, medical, or quantum.") from exc
    return handler(validate_user_context(context), settings, model)
