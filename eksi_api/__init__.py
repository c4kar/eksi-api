"""Unofficial Python client for eksisozluk.com."""

from .client import EksiSozlukClient, Entry, Topic, UserProfile

__all__ = ["EksiSozlukClient", "Topic", "Entry", "UserProfile"]
__version__ = "0.1.0"
