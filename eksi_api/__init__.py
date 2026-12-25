"""Unofficial Python client for eksisozluk.com."""

from .client import EksiSozlukClient, Entry, Topic, UserProfile
from .exceptions import EksiError, LoginRequiredError, NotFoundError, RateLimitedError

__all__ = [
    "EksiSozlukClient",
    "Topic",
    "Entry",
    "UserProfile",
    "EksiError",
    "NotFoundError",
    "RateLimitedError",
    "LoginRequiredError",
]
__version__ = "0.1.0"
