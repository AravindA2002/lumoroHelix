from typing import Any, Dict, Optional


class HelixCortexException(Exception):
    """Base exception for HelixCortex system."""
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None
    ):
        self.message = message
        self. details = details or {}
        self.error_code = error_code
        super().__init__(self.message)


class StorageException(HelixCortexException):
    """Raised when storage operations fail."""
    pass


class GraphException(HelixCortexException):
    """Raised when graph operations fail."""
    pass


class EmbeddingException(HelixCortexException):
    """Raised when embedding generation fails."""
    pass


class MemoryNotFoundException(HelixCortexException):
    """Raised when a memory is not found."""
    pass


class ValidationException(HelixCortexException):
    """Raised for validation errors."""
    pass