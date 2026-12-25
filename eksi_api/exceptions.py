"""Exception hierarchy for eksi_api."""

from __future__ import annotations


class EksiError(Exception):
    """Base class for all eksi_api errors."""


class NotFoundError(EksiError):
    """The requested page, topic, entry or user does not exist (HTTP 404)."""


class RateLimitedError(EksiError):
    """The site throttled us (HTTP 429) and retries were exhausted."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class LoginRequiredError(EksiError, PermissionError):
    """The operation requires a logged-in session."""
