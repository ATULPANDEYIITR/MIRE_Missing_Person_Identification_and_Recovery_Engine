"""Domain-specific exceptions for MIRE."""


class MireError(Exception):
    """Base exception for expected application errors."""


class ValidationError(MireError):
    """Raised when user-supplied data is invalid."""


class NotFoundError(MireError):
    """Raised when a requested record does not exist."""
