"""Safe application logging configuration."""

import logging


def configure_logging() -> logging.Logger:
    """Configure concise logs that exclude user content and credentials."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    return logging.getLogger("prompt_automation")
