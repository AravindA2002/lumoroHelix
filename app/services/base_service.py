from abc import ABC, abstractmethod
from typing import Any
from loguru import logger


class BaseService(ABC):
    """
    Abstract base class for all services.
    Provides common functionality and interface contract.
    """
    
    def __init__(self):
        self.logger = logger. bind(service=self.__class__.__name__)
        self._initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the service.  Must be implemented by subclasses."""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if service is healthy.  Must be implemented by subclasses."""
        pass
    
    async def cleanup(self) -> None:
        """Cleanup resources. Can be overridden by subclasses."""
        self.logger.info(f"Cleaning up {self.__class__.__name__}")
    
    @property
    def is_initialized(self) -> bool:
        """Check if service is initialized."""
        return self._initialized