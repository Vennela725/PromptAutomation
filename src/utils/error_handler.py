"""Safe errors exposed to the CLI."""


class AutomationError(Exception):
    """Expected application-level failure with a safe user message."""


class ModelResponseError(AutomationError):
    """Model output was missing or invalid."""


class ModelCallError(AutomationError):
    """Model invocation failed after bounded retries."""


class ReportWriteError(AutomationError):
    """A report could not be safely written to disk."""
