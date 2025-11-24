# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Enterprise FastAPI application for YOLOv10.
Includes authentication, rate limiting, health checks, and observability.
"""

import time
import base64
from io import BytesIO
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, status, Request, Security
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from PIL import Image
import torch

from ultralytics.config.settings import get_settings
from ultralytics.utils.errors import (
    ModelInferenceError,
    AuthenticationError,
    RateLimitError
)
from ultralytics.utils.logging_config import setup_enterprise_logging


settings = get_settings()
logger = setup_enterprise_logging(
    log_level=settings.observability.log_level,
    log_format=settings.observability.log_format
)

# API Key security
api_key_header = APIKeyHeader(name=settings.security.api_key_header, auto_error=False)


# ========================================
# Request/Response Models
# ========================================

class Detection(BaseModel):
    """Detection result."""
    class_id: int = Field(..., description="Class ID")
    class_name: str = Field(..., description="Class name")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")
    bbox: List[float] = Field(..., description="Bounding box [x1, y1, x2, y2]")


class InferenceRequest(BaseModel):
    """Inference API request."""
    image_base64: str = Field(..., description="Base64 encoded image")
    conf_threshold: Optional[float] = Field(
        default=0.25, ge=0, le=1, description="Confidence threshold"
    )
    iou_threshold: Optional[float] = Field(
        default=0.45, ge=0, le=1, description="IOU threshold"
    )


class InferenceResponse(BaseModel):
    """Inference API response."""
    detections: List[Detection]
    inference_time_ms: float
    model_version: str
    request_id: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    model_loaded: bool
    gpu_available: bool


class ReadinessResponse(BaseModel):
    """Readiness check response."""
    ready: bool
    checks: dict


# ========================================
# Security & Middleware
# ========================================

async def verify_api_key(api_key: str = Security(api_key_header)):
    """Verify API key."""
    if not settings.security.enable_auth:
        return True

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing"
        )

    # In production, validate against secure storage
    # For now, simple check (replace with proper validation)
    valid_keys = ["demo-api-key-change-in-production"]
    if api_key not in valid_keys:
        logger.warning("Invalid API key attempt", extra={"api_key": api_key[:10]})
        raise AuthenticationError("Invalid API key")

    return api_key


#Rate limiting middleware
class RateLimitMiddleware:
    """Simple in-memory rate limiter."""
    def __init__(self):
        self.requests = {}
        self.limit = 100  # requests per minute

    def check_rate_limit(self, client_id: str):
        now = time.time()
        minute_ago = now - 60

        # Clean old entries
        self.requests[client_id] = [
            req_time for req_time in self.requests.get(client_id, [])
            if req_time > minute_ago
        ]

        # Check limit
        if len(self.requests.get(client_id, [])) >= self.limit:
            raise RateLimitError(f"{self.limit}/minute", retry_after=60)

        # Add current request
        self.requests.setdefault(client_id, []).append(now)


rate_limiter = RateLimitMiddleware()


# ========================================
# Application Factory
# ========================================

def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        Configured FastAPI app
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url=settings.api.docs_url if settings.api.enable_docs else None,
        redoc_url="/api/redoc" if settings.api.enable_docs else None,
        openapi_url="/api/openapi.json" if settings.api.enable_docs else None
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global request ID middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        import uuid
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ========================================
    # Health Endpoints
    # ========================================

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check():
        """Basic health check."""
        from ultralytics import __version__
        return HealthResponse(
            status="healthy",
            version=__version__,
            model_loaded=True,  # Check actual model status
            gpu_available=torch.cuda.is_available()
        )

    @app.get("/ready", response_model=ReadinessResponse, tags=["Health"])
    async def readiness_check():
        """Readiness check for Kubernetes."""
        checks = {
            "model_loaded": True,  # Verify model is loaded
            "gpu_available": torch.cuda.is_available(),
            "disk_space": True,  # Check disk space
        }
        ready = all(checks.values())
        return ReadinessResponse(ready=ready, checks=checks)

    # ========================================
    # Inference Endpoint
    # ========================================

    @app.post("/api/v1/detect", response_model=InferenceResponse, tags=["Inference"])
    async def detect_objects(
        request: Request,
        inference_request: InferenceRequest,
        api_key: str = Depends(verify_api_key)
    ):
        """
        Detect objects in an image.

        Args:
            inference_request: Inference request with base64 image
            api_key: API key for authentication

        Returns:
            Detection results with timing information
        """
        request_id = request.state.request_id

        # Rate limiting
        rate_limiter.check_rate_limit(api_key)

        logger.info(
            "Inference request received",
            extra={
                "request_id": request_id,
                "conf_threshold": inference_request.conf_threshold
            }
        )

        try:
            # Decode image
            image_data = base64.b64decode(inference_request.image_base64)
            image = Image.open(BytesIO(image_data))

            # Load model (in production, this should be cached/singleton)
            from ultralytics import YOLOv10
            model = YOLOv10(settings.model.model_path)

            # Inference
            start_time = time.time()
            results = model.predict(
                image,
                conf=inference_request.conf_threshold,
                iou=inference_request.iou_threshold
            )
            inference_time = (time.time() - start_time) * 1000

            # Format response
            detections = []
            for box in results[0].boxes:
                detections.append(Detection(
                    class_id=int(box.cls),
                    class_name=model.names[int(box.cls)],
                    confidence=float(box.conf),
                    bbox=box.xyxy[0].tolist()
                ))

            logger.info(
                "Inference completed",
                extra={
                    "request_id": request_id,
                    "inference_time_ms": inference_time,
                    "num_detections": len(detections)
                }
            )

            return InferenceResponse(
                detections=detections,
                inference_time_ms=inference_time,
                model_version=settings.app_version,
                request_id=request_id
            )

        except Exception as e:
            logger.exception(
                "Inference failed",
                extra={"request_id": request_id, "error": str(e)}
            )
            raise HTTPException(
                status_code=500,
                detail=f"Inference failed: {str(e)}"
            )

    return app


# For uvicorn
app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.api.host,
        port=settings.api.port,
        workers=settings.api.workers
    )
