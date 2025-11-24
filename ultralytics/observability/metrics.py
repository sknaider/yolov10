# Ultralytics YOLO 🚀, AGPL-3.0 license
"""
Prometheus metrics for monitoring YOLOv10 in production.
"""

from prometheus_client import Counter, Histogram, Gauge, start_http_server
import torch


# Metrics
inference_counter = Counter(
    'yolo_inferences_total',
    'Total number of inferences',
    ['model_version', 'status', 'device']
)

inference_duration = Histogram(
    'yolo_inference_duration_seconds',
    'Time spent on inference',
    ['model_version', 'device'],
    buckets=[0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0]
)

model_load_time = Histogram(
    'yolo_model_load_duration_seconds',
    'Time to load model',
    ['model_path']
)

gpu_memory_used = Gauge(
    'yolo_gpu_memory_bytes',
    'GPU memory usage in bytes',
    ['gpu_id']
)

# System metrics
api_requests_total = Counter(
    'yolo_api_requests_total',
    'Total API requests',
    ['endpoint', 'method', 'status_code']
)

api_request_duration = Histogram(
    'yolo_api_request_duration_seconds',
    'API request duration',
    ['endpoint', 'method']
)

active_requests = Gauge(
    'yolo_active_requests',
    'Number of active requests'
)


def update_gpu_metrics():
    """Update GPU memory metrics."""
    if torch.cuda.is_available():
        for i in range(torch.cuda.device_count()):
            memory_allocated = torch.cuda.memory_allocated(i)
            gpu_memory_used.labels(gpu_id=str(i)).set(memory_allocated)


def start_metrics_server(port: int = 9090):
    """
    Start Prometheus metrics server.

    Args:
        port: Port to expose metrics on

    Example:
        >>> start_metrics_server(9090)
        # Metrics available at http://localhost:9090/metrics
    """
    start_http_server(port)
    print(f"✓ Prometheus metrics server started on port {port}")
