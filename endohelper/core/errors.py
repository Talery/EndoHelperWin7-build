from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ErrorContext:
    operation: str
    target: Optional[str] = None


class EndoHelperError(Exception):
    """Base project error with optional operational context."""

    def __init__(self, message: str, *, context: Optional[ErrorContext] = None):
        super().__init__(message)
        self.context = context


class ValidationError(EndoHelperError, ValueError):
    """Invalid user input or payload."""


class PersistenceError(EndoHelperError, OSError):
    """Persistent storage I/O failure."""


class ExternalDependencyError(EndoHelperError, RuntimeError):
    """External dependency failure (Word COM, OS integration, etc.)."""


class RecoverableComError(ExternalDependencyError):
    """Transient COM error that may be retried."""

