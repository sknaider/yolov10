# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Enterprise-grade exception handling system with error codes and context.
"""

from typing import Any, Dict, Optional
import traceback
import sys

from ultralytics.utils import emojis


# ===========================================
# Enterprise Exception System
# ===========================================

class YOLOBaseException(Exception):
    """
    Base exception for all YOLO enterprise exceptions.

    Attributes:
        message: Human-readable error message
        error_code: Unique error code for tracking
        context: Additional context information
        original_exception: Original exception if this wraps another
    """

    def __init__(
        self,
        message: str,
        error_code: str,
        context: Optional[Dict[str, Any]] = None,
        original_exception: Optional[Exception] = None
    ):
        self.message = message
        self.error_code = error_code
        self.context = context or {}
        self.original_exception = original_exception

        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for logging/API responses."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "type": self.__class__.__name__,
            "context": self.context,
            "traceback": traceback.format_exc() if sys.exc_info()[0] is not None else None
        }

    def __str__(self):
        context_str = f", context={self.context}" if self.context else ""
        return f"[{self.error_code}] {self.message}{context_str}"


# Model-related exceptions
class ModelError(YOLOBaseException):
    """Base class for model-related errors."""
    pass


class ModelLoadError(ModelError):
    """Raised when model loading fails."""

    def __init__(self, model_path: str, reason: str, original_exception: Optional[Exception] = None):
        super().__init__(
            message=f"Failed to load model from '{model_path}': {reason}",
            error_code="MODEL_LOAD_ERROR",
            context={"model_path": model_path, "reason": reason},
            original_exception=original_exception
        )


class ModelInferenceError(ModelError):
    """Raised when model inference fails."""

    def __init__(self, reason: str, context: Optional[Dict] = None, original_exception: Optional[Exception] = None):
        super().__init__(
            message=f"Model inference failed: {reason}",
            error_code="MODEL_INFERENCE_ERROR",
            context=context or {},
            original_exception=original_exception
        )


class ModelExportError(ModelError):
    """Raised when model export fails."""

    def __init__(self, format: str, reason: str, original_exception: Optional[Exception] = None):
        super().__init__(
            message=f"Failed to export model to {format}: {reason}",
            error_code="MODEL_EXPORT_ERROR",
            context={"format": format, "reason": reason},
            original_exception=original_exception
        )


# Data-related exceptions
class DataError(YOLOBaseException):
    """Base class for data-related errors."""
    pass


class DatasetNotFoundError(DataError):
    """Raised when dataset is not found."""

    def __init__(self, dataset_path: str):
        super().__init__(
            message=f"Dataset not found: {dataset_path}",
            error_code="DATASET_NOT_FOUND",
            context={"dataset_path": dataset_path}
        )


class DataValidationError(DataError):
    """Raised when data validation fails."""

    def __init__(self, reason: str, context: Optional[Dict] = None):
        super().__init__(
            message=f"Data validation failed: {reason}",
            error_code="DATA_VALIDATION_ERROR",
            context=context or {}
        )


class ImageProcessingError(DataError):
    """Raised when image processing fails."""

    def __init__(self, image_path: str, reason: str, original_exception: Optional[Exception] = None):
        super().__init__(
            message=f"Failed to process image '{image_path}': {reason}",
            error_code="IMAGE_PROCESSING_ERROR",
            context={"image_path": image_path, "reason": reason},
            original_exception=original_exception
        )


# Configuration exceptions
class ConfigurationError(YOLOBaseException):
    """Base class for configuration errors."""
    pass


class InvalidConfigError(ConfigurationError):
    """Raised when configuration is invalid."""

    def __init__(self, config_key: str, reason: str):
        super().__init__(
            message=f"Invalid configuration for '{config_key}': {reason}",
            error_code="INVALID_CONFIG",
            context={"config_key": config_key, "reason": reason}
        )


class MissingConfigError(ConfigurationError):
    """Raised when required configuration is missing."""

    def __init__(self, config_key: str):
        super().__init__(
            message=f"Required configuration missing: {config_key}",
            error_code="MISSING_CONFIG",
            context={"config_key": config_key}
        )


# API exceptions
class APIError(YOLOBaseException):
    """Base class for API errors."""
    pass


class AuthenticationError(APIError):
    """Raised when authentication fails."""

    def __init__(self, reason: str = "Invalid credentials"):
        super().__init__(
            message=f"Authentication failed: {reason}",
            error_code="AUTHENTICATION_ERROR",
            context={"reason": reason}
        )


class AuthorizationError(APIError):
    """Raised when authorization fails."""

    def __init__(self, resource: str, action: str):
        super().__init__(
            message=f"Not authorized to {action} {resource}",
            error_code="AUTHORIZATION_ERROR",
            context={"resource": resource, "action": action}
        )


class RateLimitError(APIError):
    """Raised when rate limit is exceeded."""

    def __init__(self, limit: str, retry_after: int):
        super().__init__(
            message=f"Rate limit exceeded: {limit}. Retry after {retry_after} seconds",
            error_code="RATE_LIMIT_ERROR",
            context={"limit": limit, "retry_after": retry_after}
        )


# Resource exceptions
class ResourceError(YOLOBaseException):
    """Base class for resource errors."""
    pass


class ResourceNotFoundError(ResourceError):
    """Raised when a resource is not found."""

    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} not found: {resource_id}",
            error_code="RESOURCE_NOT_FOUND",
            context={"resource_type": resource_type, "resource_id": resource_id}
        )


class ResourceExhaustedError(ResourceError):
    """Raised when system resources are exhausted."""

    def __init__(self, resource_type: str, reason: str):
        super().__init__(
            message=f"{resource_type} exhausted: {reason}",
            error_code="RESOURCE_EXHAUSTED",
            context={"resource_type": resource_type, "reason": reason}
        )


# Training exceptions
class TrainingError(YOLOBaseException):
    """Base class for training errors."""
    pass


class TrainingFailedError(TrainingError):
    """Raised when training fails."""

    def __init__(self, epoch: int, reason: str, original_exception: Optional[Exception] = None):
        super().__init__(
            message=f"Training failed at epoch {epoch}: {reason}",
            error_code="TRAINING_FAILED",
            context={"epoch": epoch, "reason": reason},
            original_exception=original_exception
        )


class CheckpointError(TrainingError):
    """Raised when checkpoint operations fail."""

    def __init__(self, operation: str, checkpoint_path: str, reason: str):
        super().__init__(
            message=f"Checkpoint {operation} failed for '{checkpoint_path}': {reason}",
            error_code="CHECKPOINT_ERROR",
            context={"operation": operation, "checkpoint_path": checkpoint_path, "reason": reason}
        )


# ===========================================
# Legacy Exception (Backward Compatibility)
# ===========================================

class HUBModelError(Exception):
    """
    Custom exception class for handling errors related to model fetching in Ultralytics YOLO.

    This exception is raised when a requested model is not found or cannot be retrieved.
    The message is also processed to include emojis for better user experience.

    Attributes:
        message (str): The error message displayed when the exception is raised.

    Note:
        The message is automatically processed through the 'emojis' function from the 'ultralytics.utils' package.
    """

    def __init__(self, message="Model not found. Please check model URL and try again."):
        """Create an exception for when a model is not found."""
        super().__init__(emojis(message))
