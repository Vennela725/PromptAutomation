"""Interactive command line for the Prompt Automation Challenge."""

import argparse
from pathlib import Path

from config import Settings
from src.security.input_validator import validate_user_context
from src.tasks.mock_data import create_mock_result
from src.tasks.router import ROUTES, run_task
from src.utils.error_handler import AutomationError
from src.utils.logger import configure_logging
from src.utils.report_generator import write_reports


def main() -> int:
    """Run selected analysis and persist validated model output."""
    parser = argparse.ArgumentParser(description="ANITS Prompt Automation Challenge")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--task", choices=sorted(ROUTES), help="Task to analyze; prompts if omitted"
    )
    parser.add_argument("--context", help="Optional task context (max 2000 characters)")
    selection.add_argument(
        "--all", action="store_true", help="Run all three independent tasks"
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use static local fixtures; no Gemini request is made",
    )
    parser.add_argument(
        "--reports", type=Path, default=Path("reports"), help="Report output folder"
    )
    args = parser.parse_args()
    logger = configure_logging()
    try:
        selected = list(ROUTES) if args.all else [args.task or prompt_task()]
        context = (
            args.context
            if args.context is not None
            else input("Describe the task context: ")
        )
        if args.mock:
            validate_user_context(context)
            print("Mock mode: local fixtures only; this is not a Gemini response.")
            results = [create_mock_result(name) for name in selected]
            execution_mode = "mock"
        else:
            settings = Settings.from_env()
            results = [run_task(name, context, settings) for name in selected]
            execution_mode = "live"
        if any(item.task_name == "medical" for item in results):
            print(
                "Safety: medical analysis is informational. A qualified professional must supervise clinical decisions."
            )
        markdown_path, json_path = write_reports(
            results, args.reports, execution_mode=execution_mode
        )
        print(f"Reports written: {markdown_path} and {json_path}")
        return 0
    except (ValueError, TypeError, AutomationError) as exc:
        print(f"Error: {exc}")
        logger.info("Run stopped (%s).", type(exc).__name__)
        return 2
    except (EOFError, KeyboardInterrupt):
        print("Cancelled.")
        return 130


def prompt_task() -> str:
    """Prompt the user to select one supported task."""
    for task in ROUTES:
        print(f"- {task}")
    value = input("Select task: ").strip().lower()
    if value not in ROUTES:
        raise ValueError(
            "Invalid task selection. Choose ecommerce, medical, or quantum."
        )
    return value


if __name__ == "__main__":
    raise SystemExit(main())
